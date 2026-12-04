from urllib.parse import parse_qs, urlparse

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import ResumeAnalysis
from .services.job_portals import build_links


def by_name(links):
    return {l['name']: l['url'] for l in links}


class JobLinkTests(TestCase):
    def test_seven_portals(self):
        links = build_links('Python Developer', 'Bangalore', 'fresher')
        self.assertEqual(len(links), 7)
        self.assertTrue(all(l['url'].startswith('https://') for l in links))

    def test_empty_title_gives_nothing(self):
        self.assertEqual(build_links('   ', 'Pune'), [])

    def test_special_characters_are_escaped(self):
        u = by_name(build_links('c++ & python=1', 'Delhi'))
        q = parse_qs(urlparse(u['LinkedIn']).query)
        self.assertEqual(q['keywords'], ['c++ & python=1'])   # one param, not split
        self.assertNotIn('&python', u['LinkedIn'])
        self.assertNotIn(' ', u['Indeed'])

    def test_state_becomes_city_on_slug_sites(self):
        u = by_name(build_links('Python Developer', 'Karnataka'))
        self.assertIn('jobs-in-bangalore', u['Naukri'])

    def test_remote_goes_to_keywords_not_location(self):
        u = by_name(build_links('Python Developer', 'Remote'))
        self.assertNotIn('jobs-in-remote', u['Naukri'])
        self.assertIn('python-developer-remote-jobs-in-india', u['Naukri'])

    def test_bad_experience_falls_back_to_all(self):
        u = by_name(build_links('Java Developer', 'Pune', 'hacker'))
        self.assertNotIn('f_E', u['LinkedIn'])
        self.assertNotIn('explvl', u['Indeed'])

    def test_experience_values(self):
        u = by_name(build_links('Java Developer', 'Pune', 'fresher'))
        self.assertIn('f_E=2', u['LinkedIn'])          # 2 = Entry level on LinkedIn
        self.assertIn('explvl=entry_level', u['Indeed'])
        self.assertIn('experience=0', u['Naukri'])

    def test_long_title_is_capped(self):
        links = build_links('a' * 500, 'Pune')
        self.assertLessEqual(len(links[0]['title']), 100 + len(' jobs in Pune'))


class JobSearchViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('u1', password='Str0ng!Pass#9')

    def test_requires_login(self):
        r = self.client.get(reverse('job_search'))
        self.assertEqual(r.status_code, 302)

    def test_page_and_results(self):
        self.client.login(username='u1', password='Str0ng!Pass#9')
        r = self.client.get(reverse('job_search'))
        self.assertContains(r, 'Trending Skills')
        self.assertNotContains(r, 'Open <i')
        r = self.client.get(reverse('job_search'), {'title': 'Django Developer', 'location': 'Pune'})
        self.assertContains(r, 'Open <i', count=7)
        self.assertContains(r, 'rel="noopener noreferrer"')

    def test_xss_in_query_is_escaped(self):
        self.client.login(username='u1', password='Str0ng!Pass#9')
        r = self.client.get(reverse('job_search'), {'title': '"><script>alert(1)</script>'})
        self.assertNotContains(r, '<script>alert(1)</script>')

    def test_find_jobs_button_on_result_page(self):
        self.client.login(username='u1', password='Str0ng!Pass#9')
        a = ResumeAnalysis.objects.create(user=self.user, analysis_type='standard',
                                          target_category='Software Development and Engineering',
                                          target_role='Backend Developer', ats_score=70,
                                          result={'section_scores': {}})
        r = self.client.get(reverse('analysis_detail', args=[a.pk]))
        self.assertContains(r, 'jobs/?title=Backend%20Developer')


# ====================================================================== new features
import io
import json
import zipfile

from openpyxl import load_workbook

from .data.builder_samples import SAMPLE_FRESHER
from .models import Feedback, SavedResume
from .services.builder_docs import build_docx, build_pdf, normalize
from .services.excel_export import build_workbook, safe


class PublicPageTests(TestCase):
    def test_landing_is_public(self):
        r = self.client.get(reverse('home'))
        self.assertContains(r, 'Get started')
        self.assertContains(r, 'into the interview')

    def test_about_public_and_app_pages_need_login(self):
        self.assertEqual(self.client.get(reverse('about')).status_code, 200)
        for name in ('dashboard', 'analyzer', 'builder', 'job_search', 'ats_templates', 'feedback'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302, name)

    def test_login_goes_to_dashboard(self):
        User.objects.create_user('a', password='Str0ng!Pass#9')
        r = self.client.post(reverse('login'), {'username': 'a', 'password': 'Str0ng!Pass#9'})
        self.assertRedirects(r, reverse('dashboard'))

    def test_logged_in_pages_render(self):
        User.objects.create_user('a', password='Str0ng!Pass#9')
        self.client.login(username='a', password='Str0ng!Pass#9')
        for name in ('dashboard', 'analyzer', 'builder', 'job_search', 'ats_templates', 'feedback', 'about', 'home'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertContains(self.client.get(reverse('builder')), 'Resume Builder')


class BuilderDocTests(TestCase):
    def test_all_templates_make_valid_files(self):
        for t in ('modern', 'professional', 'minimal', 'creative'):
            d = dict(SAMPLE_FRESHER, template=t)
            self.assertTrue(build_pdf(d).startswith(b'%PDF'))
            self.assertTrue(zipfile.is_zipfile(io.BytesIO(build_docx(d))))

    def test_markup_in_text_cannot_break_pdf(self):
        evil = '</para><font color="red"><b>x & <img src="http://evil/x.png"/> <'
        d = {'personal': {'full_name': evil, 'email': evil}, 'summary': evil,
             'experiences': [{'company': evil, 'position': evil, 'responsibilities': [evil]}]}
        self.assertTrue(build_pdf(d).startswith(b'%PDF'))
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(build_docx(d))))

    def test_normalize_handles_garbage(self):
        for junk in (None, 5, 'x', [], {'personal': 'x', 'experiences': 'y', 'skills': 3, 'template': 'hack'}):
            n = normalize(junk)
            self.assertEqual(n['template'], 'modern')
            self.assertEqual(n['experiences'], [])
        n = normalize({'experiences': [{'responsibilities': 'a\n\nb\n' + 'x\n' * 100}] * 50})
        self.assertEqual(len(n['experiences']), 10)
        self.assertLessEqual(len(n['experiences'][0]['responsibilities']), 12)

    def test_empty_resume_still_builds(self):
        self.assertTrue(build_pdf({}).startswith(b'%PDF'))


class BuilderViewTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user('u1', password='Str0ng!Pass#9')
        self.o = User.objects.create_user('u2', password='Str0ng!Pass#9')
        self.client.login(username='u1', password='Str0ng!Pass#9')

    def save(self, **extra):
        return self.client.post(reverse('builder_save'), json.dumps(dict({'title': 'T1', 'data': SAMPLE_FRESHER}, **extra)),
                                content_type='application/json')

    def test_save_then_update_then_load(self):
        r = self.save(); self.assertEqual(r.status_code, 200)
        rid = r.json()['id']
        r = self.save(id=rid, title='Renamed')
        self.assertEqual(SavedResume.objects.count(), 1)
        self.assertEqual(SavedResume.objects.get(pk=rid).title, 'Renamed')
        self.assertContains(self.client.get(reverse('builder_edit', args=[rid])), 'Renamed')

    def test_cannot_touch_other_users_resume(self):
        other = SavedResume.objects.create(user=self.o, title='secret', data={})
        self.assertEqual(self.client.get(reverse('builder_edit', args=[other.pk])).status_code, 404)
        self.assertEqual(self.save(id=other.pk).status_code, 404)
        self.assertEqual(self.client.post(reverse('builder_delete', args=[other.pk])).status_code, 404)
        self.assertTrue(SavedResume.objects.filter(pk=other.pk).exists())

    def test_bad_input_and_limits(self):
        r = self.client.post(reverse('builder_save'), 'not json', content_type='application/json')
        self.assertEqual(r.status_code, 400)
        r = self.client.post(reverse('builder_save'), '{"data": {"summary": "' + 'a' * 250_000 + '"}}', content_type='application/json')
        self.assertEqual(r.status_code, 413)
        self.assertEqual(self.save(id='abc').status_code, 400)
        for _ in range(20):
            self.assertEqual(self.save().status_code, 200)
        self.assertEqual(self.save().status_code, 400)

    def test_save_requires_post_and_login(self):
        self.assertEqual(self.client.get(reverse('builder_save')).status_code, 405)
        self.client.logout()
        self.assertEqual(self.save().status_code, 302)

    def test_downloads(self):
        for fmt, magic in (('pdf', b'%PDF'), ('docx', b'PK')):
            r = self.client.post(reverse('builder_download', args=[fmt]), {'data': json.dumps(SAMPLE_FRESHER)})
            self.assertEqual(r.status_code, 200)
            self.assertTrue(r.content.startswith(magic))
            self.assertIn('Your_Name_Resume.' + fmt, r['Content-Disposition'])
        self.assertEqual(self.client.post(reverse('builder_download', args=['exe']), {'data': '{}'}).status_code, 404)
        self.assertEqual(self.client.post(reverse('builder_download', args=['pdf']), {'data': '{bad'}).status_code, 400)
        self.assertEqual(self.client.get(reverse('builder_download', args=['pdf'])).status_code, 405)

    def test_filename_cannot_inject_headers(self):
        d = dict(SAMPLE_FRESHER, personal=dict(SAMPLE_FRESHER['personal'], full_name='a"\r\nX-Evil: 1/../b'))
        r = self.client.post(reverse('builder_download', args=['pdf']), {'data': json.dumps(d)})
        self.assertNotIn('X-Evil', r)
        self.assertRegex(r['Content-Disposition'], r'^attachment; filename="[A-Za-z0-9_]+\.pdf"$')


class ReportAtsAnalyticsTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user('u1', password='Str0ng!Pass#9')
        self.staff = User.objects.create_user('boss', password='Str0ng!Pass#9', is_staff=True)
        self.std = ResumeAnalysis.objects.create(
            user=self.u, analysis_type='standard', target_role='Backend Developer', ats_score=70, keyword_score=60,
            skills_found=['Python'], skills_missing=['Docker'], suggestions=['Add <b>metrics</b>'],
            result={'section_scores': {'skills': 80}, 'format_score': 90})
        self.ai = ResumeAnalysis.objects.create(
            user=self.u, analysis_type='ai', target_role='Backend Developer', ats_score=78, resume_score=81,
            result={'full_response': '## Overall\n**Good** <script>x</script> & more\n- point', 'strengths': ['a'], 'weaknesses': ['b']})

    def test_report_pdf_owner_only(self):
        self.client.login(username='u1', password='Str0ng!Pass#9')
        for a in (self.std, self.ai):
            r = self.client.get(reverse('analysis_report', args=[a.pk]))
            self.assertEqual(r.status_code, 200); self.assertTrue(r.content.startswith(b'%PDF'))
        self.client.login(username='boss', password='Str0ng!Pass#9')
        self.assertEqual(self.client.get(reverse('analysis_report', args=[self.std.pk])).status_code, 404)

    def test_ats_downloads(self):
        self.client.login(username='u1', password='Str0ng!Pass#9')
        r = self.client.get(reverse('ats_download', args=['fresher']))
        self.assertIn('ATS_Fresher_Resume.txt', r['Content-Disposition']); self.assertContains(r, 'SKILLS')
        self.assertEqual(self.client.get('/ats-templates/nope/download/').status_code, 404)

    def test_analytics_staff_only(self):
        self.assertEqual(self.client.get(reverse('analytics')).status_code, 302)
        self.client.login(username='u1', password='Str0ng!Pass#9')
        self.assertEqual(self.client.get(reverse('analytics')).status_code, 403)
        self.assertEqual(self.client.get(reverse('analytics_export')).status_code, 403)
        self.client.login(username='boss', password='Str0ng!Pass#9')
        r = self.client.get(reverse('analytics')); self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Export to Excel')
        r = self.client.get(reverse('analytics_export'))
        self.assertEqual(r.status_code, 200)
        ws = load_workbook(io.BytesIO(r.content))['Analyses']
        self.assertEqual(ws.max_row, 3)

    def test_excel_blocks_formula_injection(self):
        self.assertEqual(safe('=HYPERLINK("http://x")'), "'=HYPERLINK(\"http://x\")")
        self.assertEqual(safe('+1'), "'+1"); self.assertEqual(safe('ok'), 'ok'); self.assertEqual(safe(5), 5)
        ResumeAnalysis.objects.create(user=self.u, analysis_type='standard', target_role='=cmd|calc', filename='@x.pdf')
        ws = load_workbook(io.BytesIO(build_workbook()))['Analyses']
        cells = [c.value for row in ws.iter_rows(min_row=2) for c in row if isinstance(c.value, str)]
        self.assertFalse([c for c in cells if c[:1] in '=+-@'])

    def test_feedback_still_works(self):
        self.client.login(username='u1', password='Str0ng!Pass#9')
        r = self.client.post(reverse('feedback'), {'rating': 4, 'usability_score': 5, 'feature_satisfaction': 3, 'user_experience': 'nice'})
        self.assertEqual(r.status_code, 302); self.assertEqual(Feedback.objects.count(), 1)


class SwitchAccountTests(TestCase):
    """A logged-in user must still be able to reach login / sign up and log out."""
    def setUp(self):
        User.objects.create_user('a', password='Str0ng!Pass#9')
        self.client.login(username='a', password='Str0ng!Pass#9')

    def test_signup_page_shows_notice_not_redirect(self):
        r = self.client.get(reverse('signup'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'already signed in')
        self.assertContains(r, 'Log out and create new account')

    def test_login_page_reachable_with_banner(self):
        r = self.client.get(reverse('login'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'switch account')

    def test_landing_nav_has_logout(self):
        self.assertContains(self.client.get(reverse('home')), 'Log out')

    def test_logout_then_land_on_signup(self):
        r = self.client.post(reverse('logout'), {'next': reverse('signup')})
        self.assertRedirects(r, reverse('signup'), fetch_redirect_response=False)
        r = self.client.get(reverse('signup'))
        self.assertContains(r, 'Create your account')      # now shows the real form

    def test_logout_next_cannot_redirect_off_site(self):
        r = self.client.post(reverse('logout'), {'next': 'https://evil.example/'})
        self.assertNotIn('evil.example', r['Location'])

    def test_switch_account_via_login_form(self):
        User.objects.create_user('b', password='Str0ng!Pass#9')
        r = self.client.post(reverse('login'), {'username': 'b', 'password': 'Str0ng!Pass#9'})
        self.assertRedirects(r, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse('dashboard')).context['user'].username, 'b')

    def test_new_user_can_sign_up_after_logout(self):
        self.client.post(reverse('logout'))
        r = self.client.post(reverse('signup'), {'first_name': 'N', 'username': 'newbie', 'email': 'n@x.com',
                                                 'password1': 'Str0ng!Pass#9', 'password2': 'Str0ng!Pass#9'})
        self.assertRedirects(r, reverse('dashboard'), fetch_redirect_response=False)
        self.assertTrue(User.objects.filter(username='newbie').exists())
