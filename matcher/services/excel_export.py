"""Excel export for the admin analytics page."""
import io

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from ..models import Feedback, ResumeAnalysis


def safe(v):
    """Stop spreadsheet formula injection: a cell that starts with = + - @ would run as a formula."""
    if isinstance(v, str) and v[:1] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + v
    return v


def _sheet(ws, headers, rows):
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='0083B0')
    for row in rows:
        ws.append([safe(x) for x in row])
    for i, h in enumerate(headers, 1):
        width = max([len(str(h))] + [len(str(r[i - 1])) for r in rows[:200]] or [10])
        ws.column_dimensions[get_column_letter(i)].width = min(width + 2, 45)
    ws.freeze_panes = 'A2'


def build_workbook():
    wb = Workbook()
    ws = wb.active
    ws.title = 'Analyses'
    qs = ResumeAnalysis.objects.select_related('user')
    _sheet(ws, ['Date', 'User', 'Type', 'Category', 'Role', 'File', 'ATS score', 'Resume score', 'Keyword match'],
           [[timezone.localtime(a.created_at).strftime('%Y-%m-%d %H:%M'), a.user.username,
             a.get_analysis_type_display(), a.target_category, a.target_role, a.filename,
             a.ats_score, a.resume_score, a.keyword_score] for a in qs])
    fs = wb.create_sheet('Feedback')
    _sheet(fs, ['Date', 'User', 'Rating', 'Usability', 'Features', 'Missing features', 'Suggestions', 'Experience'],
           [[timezone.localtime(f.created_at).strftime('%Y-%m-%d %H:%M'), f.user.username if f.user else '',
             f.rating, f.usability_score, f.feature_satisfaction, f.missing_features,
             f.improvement_suggestions, f.user_experience] for f in Feedback.objects.select_related('user')])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
