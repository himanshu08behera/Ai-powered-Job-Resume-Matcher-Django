import markdown
from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def render_md(text):
    """Markdown -> HTML. Input is HTML-escaped first, so AI/resume text can't inject HTML."""
    if not text:
        return ''
    html = markdown.markdown(escape(text), extensions=['extra', 'sane_lists'])
    return mark_safe(html)


@register.filter
def score_class(value):
    try:
        v = int(value)
    except (TypeError, ValueError):
        return 'score-low'
    return 'score-high' if v >= 75 else 'score-mid' if v >= 50 else 'score-low'


@register.filter
def get_item(d, key):
    return d.get(key) if isinstance(d, dict) else None
