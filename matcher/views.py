import json
from datetime import timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.http import Http404, HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .data.companies import FEATURED_COMPANIES, JOB_MARKET_INSIGHTS
from .data.courses import COURSES_BY_CATEGORY
from .data.job_suggestions import JOB_SUGGESTIONS, LOCATION_SUGGESTIONS
from .data.job_roles import JOB_ROLES
from .forms import AnalyzeForm, FeedbackForm, SignUpForm
from .models import Feedback, ResumeAnalysis, SavedResume
from .data.builder_samples import ATS_TEXT_TEMPLATES, SAMPLE_FRESHER
from .services.builder_docs import TEMPLATES as RESUME_TEMPLATES, build_docx, build_pdf, file_stem, normalize
from .services.excel_export import build_workbook
from .services.gemini_service import analyze_with_gemini
from .services.report_pdf import build_report
from .services.job_portals import EXPERIENCE_OPTIONS, build_links, clean_inputs
from .services.resume_analyzer import ResumeAnalyzer
from .services.text_extract import ExtractionError, extract_text


# ------------------------------------------------------------------ public pages
def signup(request):
    if request.user.is_authenticated:
        if request.method == 'POST':           # stale tab / double submit: just show the notice
            return redirect('signup')
        return render(request, 'registration/signup.html', {'form': None})
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Account created. Welcome!')
        return redirect('dashboard')
    return render(request, 'registration/signup.html', {'form': form})


def about(request):
    return render(request, 'matcher/about.html', {'active': 'about'})


# ------------------------------------------------------------------ app pages
def home(request):
    """Public landing page."""
    return render(request, 'matcher/home.html', {
        'roles_count': sum(len(v) for v in JOB_ROLES.values()),
        'categories_count': len(JOB_ROLES),
    })


@login_required
def analyzer(request):
    form = AnalyzeForm()
    active_tab = request.GET.get('tab', 'standard')

    if request.method == 'POST':
        mode = request.POST.get('mode', 'standard')
        active_tab = mode
        form = AnalyzeForm(request.POST, request.FILES)
        if form.is_valid():
            cd = form.cleaned_data
            role_info = JOB_ROLES[cd['category']][cd['role']]
            try:
                text = extract_text(cd['resume'])
            except ExtractionError as e:
                messages.error(request, str(e))
                return _analyzer_page(request, form, active_tab)

            if mode == 'ai':
                return _run_ai(request, cd, role_info, text)
            return _run_standard(request, cd, role_info, text)
        messages.error(request, 'Please fix the errors below.')

    return _analyzer_page(request, form, active_tab)


def _analyzer_page(request, form, active_tab):
    return render(request, 'matcher/analyzer.html', {
        'active': 'analyzer',
        'form': form,
        'active_tab': active_tab,
        'sel_category': request.POST.get('category', ''),
        'sel_role': request.POST.get('role', ''),
        'job_roles_json': {c: {r: i['description'] + ' | Skills: ' + ', '.join(i['required_skills'])
                               for r, i in roles.items()} for c, roles in JOB_ROLES.items()},
        'categories': list(JOB_ROLES.keys()),
    })


def _run_standard(request, cd, role_info, text):
    result = ResumeAnalyzer().analyze_resume({'raw_text': text}, role_info)
    if 'error' in result:
        messages.error(request, result['error'])
        return _analyzer_page(request, AnalyzeForm(request.POST), 'standard')
    if result.get('document_type') != 'resume':
        messages.warning(request, result['suggestions'][0])
        return _analyzer_page(request, AnalyzeForm(request.POST), 'standard')

    km = result['keyword_match']
    obj = ResumeAnalysis.objects.create(
        user=request.user, analysis_type='standard', filename=cd['resume'].name,
        candidate_name=result.get('name', '') or '', email=result.get('email', '') or '',
        phone=result.get('phone', '') or '',
        target_category=cd['category'], target_role=cd['role'],
        ats_score=result['ats_score'], keyword_score=int(km['score']),
        skills_found=km['found_skills'], skills_missing=km['missing_skills'],
        suggestions=result['suggestions'], result=result)
    return redirect('analysis_detail', pk=obj.pk)


def _run_ai(request, cd, role_info, text):
    jd = (cd.get('job_description') or '').strip()
    if not jd:
        jd = (f"Role: {cd['role']}\nDescription: {role_info['description']}\n"
              f"Required Skills: {', '.join(role_info['required_skills'])}")
    result = analyze_with_gemini(text, job_role=cd['role'], job_description=jd)
    if 'error' in result:
        messages.error(request, result['error'])
        return _analyzer_page(request, AnalyzeForm(request.POST), 'ai')

    obj = ResumeAnalysis.objects.create(
        user=request.user, analysis_type='ai', filename=cd['resume'].name,
        target_category=cd['category'], target_role=cd['role'],
        ats_score=result['ats_score'], resume_score=result['score'],
        suggestions=result['suggestions'], result=result)
    return redirect('analysis_detail', pk=obj.pk)


@login_required
def analysis_detail(request, pk):
    obj = get_object_or_404(ResumeAnalysis, pk=pk, user=request.user)
    courses = COURSES_BY_CATEGORY.get(obj.target_category, {}).get(obj.target_role, [])
    return render(request, 'matcher/analysis_detail.html', {
        'active': 'analyzer', 'a': obj, 'r': obj.result, 'courses': courses})


@login_required
def history_delete(request, pk):
    if request.method == 'POST':
        get_object_or_404(ResumeAnalysis, pk=pk, user=request.user).delete()
        messages.success(request, 'Analysis deleted.')
    return redirect('dashboard')


@login_required
def dashboard(request):
    qs = ResumeAnalysis.objects.filter(user=request.user)
    agg = qs.aggregate(avg_ats=Avg('ats_score'), total=Count('id'))
    ai_avg = qs.filter(analysis_type='ai').aggregate(a=Avg('resume_score'))['a']
    recent = list(qs[:10])
    by_role = list(qs.values('target_role').annotate(n=Count('id')).order_by('-n')[:6])
    trend = [{'label': a.created_at.strftime('%d %b'), 'ats': a.ats_score} for a in reversed(recent)]
    buckets = {'0-49': 0, '50-74': 0, '75-100': 0}
    for s in qs.values_list('ats_score', flat=True):
        buckets['75-100' if s >= 75 else '50-74' if s >= 50 else '0-49'] += 1
    return render(request, 'matcher/dashboard.html', {
        'active': 'dashboard',
        'saved_count': SavedResume.objects.filter(user=request.user).count(),
        'total': agg['total'], 'avg_ats': round(agg['avg_ats'] or 0, 1),
        'ai_avg': round(ai_avg or 0, 1),
        'recent': recent,
        'chart': json.dumps({'trend': trend, 'roles': by_role, 'buckets': buckets}),
    })


@login_required
def feedback(request):
    form = FeedbackForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        Feedback.objects.create(user=request.user, **form.cleaned_data)
        messages.success(request, 'Thank you for your feedback!')
        return redirect('feedback')
    agg = Feedback.objects.aggregate(r=Avg('rating'), u=Avg('usability_score'),
                                     f=Avg('feature_satisfaction'), n=Count('id'))
    return render(request, 'matcher/feedback.html', {
        'active': 'feedback', 'form': form, 'stats': agg,
        'latest': Feedback.objects.exclude(user_experience='')[:5]})


@login_required
def job_search(request):
    title, location, experience = clean_inputs(
        request.GET.get('title'), request.GET.get('location'), request.GET.get('experience'))
    return render(request, 'matcher/job_search.html', {
        'active': 'jobs',
        'title_q': title, 'location_q': location, 'experience_q': experience,
        'searched': bool(title),
        'results': build_links(title, location, experience),
        'job_titles': [j['text'] for j in JOB_SUGGESTIONS],
        'locations': [l['text'] for l in LOCATION_SUGGESTIONS],
        'experience_options': EXPERIENCE_OPTIONS,
        'insights': JOB_MARKET_INSIGHTS,
        'company_tabs': [
            ('All Companies', [c for group in FEATURED_COMPANIES.values() for c in group]),
            ('Tech Giants', FEATURED_COMPANIES.get('tech', [])),
            ('Indian Tech', FEATURED_COMPANIES.get('indian_tech', [])),
            ('Global Corps', FEATURED_COMPANIES.get('global_corps', [])),
        ],
    })


# ------------------------------------------------------------------ PDF report
@login_required
def analysis_report(request, pk):
    a = get_object_or_404(ResumeAnalysis, pk=pk, user=request.user)
    resp = HttpResponse(build_report(a), content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="Resume_Report_{a.pk}.pdf"'
    return resp


# ------------------------------------------------------------------ Resume Builder
MAX_BODY = 200_000
MAX_SAVED = 20


@login_required
def builder(request, pk=None):
    saved = get_object_or_404(SavedResume, pk=pk, user=request.user) if pk else None
    if saved:
        initial = dict(saved.data, template=saved.template)
    elif request.GET.get('sample') == 'fresher':
        initial = SAMPLE_FRESHER
    else:
        initial = {'personal': {'full_name': request.user.get_full_name() or request.user.first_name,
                                'email': request.user.email}}
    return render(request, 'matcher/builder.html', {
        'active': 'builder',
        'saved': saved,
        'initial': normalize(initial),
        'my_resumes': SavedResume.objects.filter(user=request.user)[:MAX_SAVED],
        'templates_list': RESUME_TEMPLATES,
    })


@login_required
@require_POST
def builder_save(request):
    if len(request.body) > MAX_BODY:
        return JsonResponse({'error': 'Resume data is too large.'}, status=413)
    try:
        payload = json.loads(request.body)
        data = normalize(payload.get('data'))
    except (ValueError, AttributeError):
        return JsonResponse({'error': 'Invalid data.'}, status=400)

    title = str(payload.get('title') or '').strip()[:120] or data['personal']['full_name'] or 'My resume'
    rid = payload.get('id')
    if rid:
        try:
            obj = get_object_or_404(SavedResume, pk=int(rid), user=request.user)
        except (TypeError, ValueError):
            return JsonResponse({'error': 'Invalid resume id.'}, status=400)
        obj.title, obj.template, obj.data = title, data['template'], data
        obj.save()
    else:
        if SavedResume.objects.filter(user=request.user).count() >= MAX_SAVED:
            return JsonResponse({'error': f'You can save up to {MAX_SAVED} resumes. Delete one first.'}, status=400)
        obj = SavedResume.objects.create(user=request.user, title=title, template=data['template'], data=data)
    return JsonResponse({'id': obj.pk, 'title': obj.title, 'url': reverse('builder_edit', args=[obj.pk])})


@login_required
@require_POST
def builder_download(request, fmt):
    if fmt not in ('pdf', 'docx'):
        raise Http404
    raw = request.POST.get('data', '')
    if len(raw) > MAX_BODY:
        return HttpResponse('Resume data is too large.', status=413)
    try:
        data = normalize(json.loads(raw))
    except ValueError:
        return HttpResponse('Invalid resume data.', status=400)
    if fmt == 'pdf':
        content, ctype = build_pdf(data), 'application/pdf'
    else:
        content = build_docx(data)
        ctype = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    resp = HttpResponse(content, content_type=ctype)
    resp['Content-Disposition'] = f'attachment; filename="{file_stem(data)}.{fmt}"'
    return resp


@login_required
@require_POST
def builder_delete(request, pk):
    get_object_or_404(SavedResume, pk=pk, user=request.user).delete()
    messages.success(request, 'Resume deleted.')
    return redirect('builder')


# ------------------------------------------------------------------ ATS templates
@login_required
def ats_templates(request):
    return render(request, 'matcher/ats_templates.html', {'active': 'ats'})


@login_required
def ats_download(request, slug):
    item = ATS_TEXT_TEMPLATES.get(slug)
    if not item:
        raise Http404
    resp = HttpResponse(item[1], content_type='text/plain; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="{item[0]}"'
    return resp


# ------------------------------------------------------------------ Admin analytics (staff only)
def staff_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


@staff_required
def analytics(request):
    qs = ResumeAnalysis.objects.all()
    agg = qs.aggregate(avg=Avg('ats_score'), n=Count('id'))
    fb = Feedback.objects.aggregate(avg=Avg('rating'), n=Count('id'))

    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    per_day = {r['d']: r['n'] for r in qs.filter(created_at__date__gte=days[0])
               .annotate(d=TruncDate('created_at')).values('d').annotate(n=Count('id'))}
    buckets = {'0-49': 0, '50-74': 0, '75-100': 0}
    for v in qs.values_list('ats_score', flat=True):
        buckets['75-100' if v >= 75 else '50-74' if v >= 50 else '0-49'] += 1
    chart = {
        'days': [{'label': d.strftime('%d %b'), 'n': per_day.get(d, 0)} for d in days],
        'roles': list(qs.values('target_role').annotate(n=Count('id')).order_by('-n')[:8]),
        'buckets': buckets,
        'types': list(qs.values('analysis_type').annotate(n=Count('id'))),
    }
    return render(request, 'matcher/analytics.html', {
        'active': 'analytics',
        'users': User.objects.count(), 'total': agg['n'], 'avg_ats': round(agg['avg'] or 0, 1),
        'fb_avg': round(fb['avg'] or 0, 1), 'fb_n': fb['n'],
        'resumes_built': SavedResume.objects.count(),
        'recent': qs.select_related('user')[:15],
        'chart': json.dumps(chart),
    })


@staff_required
def analytics_export(request):
    resp = HttpResponse(build_workbook(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition'] = f'attachment; filename="resume_ai_export_{timezone.localdate():%Y%m%d}.xlsx"'
    return resp
