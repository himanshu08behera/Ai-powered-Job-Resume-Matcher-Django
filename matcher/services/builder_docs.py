"""Resume Builder: clean the form data, then create a PDF or DOCX in one of 4 styles."""
import io
import re
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

TEMPLATES = ('modern', 'professional', 'minimal', 'creative')

STYLES = {
    'modern':       dict(pdf_font='Helvetica',   pdf_bold='Helvetica-Bold', docx_font='Calibri',
                         accent='0083B0', align='left',   rule=True,  caps=True),
    'professional': dict(pdf_font='Times-Roman', pdf_bold='Times-Bold',     docx_font='Times New Roman',
                         accent='111111', align='center', rule=True,  caps=True),
    'minimal':      dict(pdf_font='Helvetica',   pdf_bold='Helvetica-Bold', docx_font='Arial',
                         accent='444444', align='left',   rule=False, caps=False),
    'creative':     dict(pdf_font='Helvetica',   pdf_bold='Helvetica-Bold', docx_font='Calibri',
                         accent='7C3AED', align='left',   rule=True,  caps=True),
}

MAX_TEXT, MAX_SUMMARY, MAX_ITEMS = 300, 1500, 12
PERSONAL_KEYS = ('full_name', 'email', 'phone', 'location', 'linkedin', 'portfolio')


# --------------------------------------------------------------- cleaning
def _s(v, limit=MAX_TEXT):
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(v or '')).strip()[:limit]


def _lines(v, limit=MAX_ITEMS):
    if isinstance(v, str):
        v = v.splitlines()
    if not isinstance(v, (list, tuple)):
        return []
    return [x for x in (_s(i, 400) for i in v) if x][:limit]


def _dicts(v, limit):
    return [d for d in v if isinstance(d, dict)][:limit] if isinstance(v, list) else []


def normalize(data):
    """Turn whatever the browser sent into a safe, predictable structure."""
    data = data if isinstance(data, dict) else {}
    personal = data.get('personal') if isinstance(data.get('personal'), dict) else {}
    skills = data.get('skills') if isinstance(data.get('skills'), dict) else {}
    template = data.get('template')
    return {
        'template': template if template in TEMPLATES else 'modern',
        'personal': {k: _s(personal.get(k)) for k in PERSONAL_KEYS},
        'summary': _s(data.get('summary'), MAX_SUMMARY),
        'experiences': [{
            'company': _s(e.get('company')), 'position': _s(e.get('position')),
            'start_date': _s(e.get('start_date'), 40), 'end_date': _s(e.get('end_date'), 40),
            'description': _s(e.get('description'), 600),
            'responsibilities': _lines(e.get('responsibilities')),
            'achievements': _lines(e.get('achievements')),
        } for e in _dicts(data.get('experiences'), 10)],
        'projects': [{
            'name': _s(p.get('name')), 'technologies': _s(p.get('technologies')),
            'description': _s(p.get('description'), 600), 'link': _s(p.get('link')),
            'responsibilities': _lines(p.get('responsibilities')),
            'achievements': _lines(p.get('achievements')),
        } for p in _dicts(data.get('projects'), 10)],
        'education': [{
            'school': _s(e.get('school')), 'degree': _s(e.get('degree')), 'field': _s(e.get('field')),
            'graduation_date': _s(e.get('graduation_date'), 40), 'gpa': _s(e.get('gpa'), 40),
            'achievements': _lines(e.get('achievements')),
        } for e in _dicts(data.get('education'), 6)],
        'skills': {k: _lines(skills.get(k), 40) for k in ('technical', 'soft', 'languages', 'tools')},
    }


def file_stem(data):
    name = re.sub(r'[^A-Za-z0-9]+', '_', data['personal']['full_name']).strip('_')
    return f'{name or "Resume"}_Resume'


# --------------------------------------------------------------- shared layout
def _contact_line(p):
    return '  |  '.join(x for x in (p['email'], p['phone'], p['location'], p['linkedin'], p['portfolio']) if x)


def _sections(d):
    """Yield (heading, blocks). A block is ('line', bold, normal, right) or ('text', t) or ('bullet', t)."""
    out = []
    if d['summary']:
        out.append(('Summary', [('text', d['summary'])]))

    sk = d['skills']
    labels = (('technical', 'Technical'), ('tools', 'Tools'), ('soft', 'Soft skills'), ('languages', 'Languages'))
    rows = [('line_text', f'{lab}: ', ', '.join(sk[k])) for k, lab in labels if sk[k]]
    if rows:
        out.append(('Skills', rows))

    if d['experiences']:
        blocks = []
        for e in d['experiences']:
            when = ' - '.join(x for x in (e['start_date'], e['end_date']) if x)
            blocks.append(('line', e['position'] or e['company'],
                           e['company'] if e['position'] and e['company'] else '', when))
            if e['description']:
                blocks.append(('text', e['description']))
            blocks += [('bullet', t) for t in e['responsibilities'] + e['achievements']]
        out.append(('Experience', blocks))

    if d['projects']:
        blocks = []
        for p in d['projects']:
            blocks.append(('line', p['name'], p['technologies'], p['link']))
            if p['description']:
                blocks.append(('text', p['description']))
            blocks += [('bullet', t) for t in p['responsibilities'] + p['achievements']]
        out.append(('Projects', blocks))

    if d['education']:
        blocks = []
        for e in d['education']:
            title = ', '.join(x for x in (e['degree'], e['field']) if x)
            extra = ' - '.join(x for x in (e['graduation_date'], e['gpa']) if x)
            blocks.append(('line', e['school'] or title, title if e['school'] else '', extra))
            blocks += [('bullet', t) for t in e['achievements']]
        out.append(('Education', blocks))
    return out


# --------------------------------------------------------------- PDF
def build_pdf(data):
    d = normalize(data)
    st = STYLES[d['template']]
    accent = colors.HexColor('#' + st['accent'])
    base, bold = st['pdf_font'], st['pdf_bold']
    align = TA_CENTER if st['align'] == 'center' else TA_LEFT

    name_s = ParagraphStyle('n', fontName=bold, fontSize=22, leading=26, alignment=align,
                            textColor=accent if d['template'] in ('creative', 'modern') else colors.black)
    contact_s = ParagraphStyle('c', fontName=base, fontSize=9, leading=12, alignment=align,
                               textColor=colors.HexColor('#444444'))
    head_s = ParagraphStyle('h', fontName=bold, fontSize=11, leading=14, spaceBefore=10, spaceAfter=2,
                            textColor=accent, alignment=TA_LEFT)
    body_s = ParagraphStyle('b', fontName=base, fontSize=9.5, leading=13)
    line_s = ParagraphStyle('l', fontName=base, fontSize=9.5, leading=13, spaceBefore=4)
    bullet_s = ParagraphStyle('bl', parent=body_s, leftIndent=12, bulletIndent=2)

    story = []
    story.append(Paragraph(escape(d['personal']['full_name'] or 'Your Name'), name_s))
    if _contact_line(d['personal']):
        story.append(Paragraph(escape(_contact_line(d['personal'])), contact_s))
    if d['template'] == 'creative':
        story.append(Spacer(1, 4))
        story.append(HRFlowable(width='100%', thickness=3, color=accent, spaceAfter=2))

    for heading, blocks in _sections(d):
        title = heading.upper() if st['caps'] else heading
        story.append(Paragraph(escape(title), head_s))
        if st['rule']:
            story.append(HRFlowable(width='100%', thickness=0.6, color=accent, spaceAfter=3))
        for b in blocks:
            if b[0] == 'line':
                _, left, mid, right = b
                txt = f'<b>{escape(left)}</b>' if left else ''
                if mid:
                    txt += f' - <i>{escape(mid)}</i>'
                if right:
                    txt += f'  <font color="#666666">({escape(right)})</font>'
                story.append(Paragraph(txt, line_s))
            elif b[0] == 'line_text':
                story.append(Paragraph(f'<b>{escape(b[1])}</b>{escape(b[2])}', body_s))
            elif b[0] == 'text':
                story.append(Paragraph(escape(b[1]), body_s))
            else:
                story.append(Paragraph(escape(b[1]), bullet_s, bulletText='\u2022'))

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                      topMargin=15 * mm, bottomMargin=15 * mm,
                      title=f"{d['personal']['full_name'] or 'Resume'} - Resume",
                      author=d['personal']['full_name'] or '').build(story)
    return buf.getvalue()


# --------------------------------------------------------------- DOCX
def _border_bottom(paragraph, color):
    pPr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    for k, v in (('w:val', 'single'), ('w:sz', '6'), ('w:space', '1'), ('w:color', color)):
        bottom.set(qn(k), v)
    borders.append(bottom)
    pPr.append(borders)


def build_docx(data):
    d = normalize(data)
    st = STYLES[d['template']]
    accent = RGBColor.from_string(st['accent'])
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Pt(50)
    sec.top_margin = sec.bottom_margin = Pt(42)

    normal = doc.styles['Normal']
    normal.font.name = st['docx_font']
    normal.element.rPr.rFonts.set(qn('w:eastAsia'), st['docx_font'])
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(2)

    center = WD_ALIGN_PARAGRAPH.CENTER if st['align'] == 'center' else WD_ALIGN_PARAGRAPH.LEFT

    p = doc.add_paragraph()
    p.alignment = center
    r = p.add_run(d['personal']['full_name'] or 'Your Name')
    r.bold, r.font.size = True, Pt(22)
    if d['template'] in ('modern', 'creative'):
        r.font.color.rgb = accent
    if _contact_line(d['personal']):
        c = doc.add_paragraph()
        c.alignment = center
        cr = c.add_run(_contact_line(d['personal']))
        cr.font.size = Pt(9)
        cr.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
    if d['template'] == 'creative':
        _border_bottom(c if _contact_line(d['personal']) else p, st['accent'])

    for heading, blocks in _sections(d):
        h = doc.add_paragraph()
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(10), Pt(2)
        hr = h.add_run(heading.upper() if st['caps'] else heading)
        hr.bold, hr.font.size, hr.font.color.rgb = True, Pt(11), accent
        if st['rule']:
            _border_bottom(h, st['accent'])
        for b in blocks:
            if b[0] == 'line':
                _, left, mid, right = b
                para = doc.add_paragraph()
                para.paragraph_format.space_before = Pt(4)
                para.add_run(left).bold = True
                if mid:
                    para.add_run(' - ')
                    para.add_run(mid).italic = True
                if right:
                    rr = para.add_run(f'  ({right})')
                    rr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            elif b[0] == 'line_text':
                para = doc.add_paragraph()
                para.add_run(b[1]).bold = True
                para.add_run(b[2])
            elif b[0] == 'text':
                doc.add_paragraph(b[1])
            else:
                doc.add_paragraph(b[1], style='List Bullet')

    doc.core_properties.author = d['personal']['full_name'] or ''
    doc.core_properties.title = f"{d['personal']['full_name'] or 'Resume'} - Resume"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
