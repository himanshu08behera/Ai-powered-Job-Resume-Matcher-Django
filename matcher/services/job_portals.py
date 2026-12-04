"""Builds job-search links for each portal (ported from jobs/job_portals.py).

No scraping: we only create search URLs that open on the portal's own site.
"""
import re
from urllib.parse import quote

from ..data.job_suggestions import LOCATION_SUGGESTIONS

EXPERIENCE_OPTIONS = [
    {'id': 'all', 'text': 'All Levels'},
    {'id': 'fresher', 'text': 'Fresher'},
    {'id': '1-3', 'text': '1-3 years'},
    {'id': '3-5', 'text': '3-5 years'},
    {'id': '5-7', 'text': '5-7 years'},
    {'id': '7+', 'text': '7+ years'},
]
EXPERIENCE_IDS = {e['id'] for e in EXPERIENCE_OPTIONS}

# per-portal experience values (blank = no filter)
LINKEDIN_LEVEL = {'fresher': '2', '1-3': '3', '3-5': '3', '5-7': '4', '7+': '4'}
INDEED_LEVEL = {'fresher': 'entry_level', '1-3': 'mid_level', '3-5': 'mid_level',
                '5-7': 'senior_level', '7+': 'senior_level'}
NAUKRI_YEARS = {'fresher': '0', '1-3': '1', '3-5': '3', '5-7': '5', '7+': '7'}
FOUNDIT_RANGE = {'fresher': '0~0', '1-3': '1~3', '3-5': '3~5', '5-7': '5~7', '7+': '7~50'}

PORTALS = [
    {'name': 'LinkedIn', 'icon': 'fab fa-linkedin', 'color': '#0A66C2'},
    {'name': 'Naukri', 'icon': 'fas fa-building', 'color': '#FF7555'},
    {'name': 'Foundit (Monster)', 'icon': 'fas fa-globe', 'color': '#5D3FD3'},
    {'name': 'FreshersWorld', 'icon': 'fas fa-graduation-cap', 'color': '#003A9B'},
    {'name': 'TimesJobs', 'icon': 'fas fa-briefcase', 'color': '#E4572E'},
    {'name': 'Instahyre', 'icon': 'fas fa-user-tie', 'color': '#2E8B57'},
    {'name': 'Indeed', 'icon': 'fas fa-search-dollar', 'color': '#2164f3'},
]

_WORK_MODES = {l['text'].lower() for l in LOCATION_SUGGESTIONS if l.get('type') == 'work_mode'}
_STATES = {l['text'].lower(): l['text'] for l in LOCATION_SUGGESTIONS if l.get('type') == 'state'}


def _slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def _first_city(state):
    for loc in LOCATION_SUGGESTIONS:
        if loc.get('type') == 'city' and loc.get('state') == state:
            return loc['text']
    return state


def clean_inputs(title, location, experience):
    """Trim / validate user input."""
    title = re.sub(r'\s+', ' ', (title or '')).strip()[:100]
    location = re.sub(r'\s+', ' ', (location or '')).strip()[:60]
    experience = experience if experience in EXPERIENCE_IDS else 'all'
    return title, location, experience


def build_links(title, location='', experience='all'):
    title, location, experience = clean_inputs(title, location, experience)
    if not title:
        return []

    keywords = title
    place = location
    if location.lower() in _WORK_MODES:          # "Remote" is not a city: add it to the keywords
        keywords = f'{title} {location}'
        place = ''
    slug_place = place
    if place.lower() in _STATES:                 # slug sites need a city, not a state
        slug_place = _first_city(_STATES[place.lower()])

    q = quote(keywords)
    loc = quote(place) if place else quote('India')
    t_slug = _slug(keywords)
    l_slug = _slug(slug_place) if slug_place else 'india'
    exp = experience

    urls = {
        'LinkedIn': f'https://www.linkedin.com/jobs/search/?keywords={q}&location={loc}'
                    + (f'&f_E={LINKEDIN_LEVEL[exp]}' if exp in LINKEDIN_LEVEL else ''),
        'Naukri': f'https://www.naukri.com/{t_slug}-jobs-in-{l_slug}'
                  + (f'?experience={NAUKRI_YEARS[exp]}' if exp in NAUKRI_YEARS else ''),
        'Foundit (Monster)': f'https://www.foundit.in/srp/results?query={q}&locations={loc}'
                             + (f'&experienceRanges={quote(FOUNDIT_RANGE[exp])}' if exp in FOUNDIT_RANGE else ''),
        'FreshersWorld': f'https://www.freshersworld.com/jobs/jobsearch/{t_slug}-jobs-in-{l_slug}',
        'TimesJobs': 'https://www.timesjobs.com/candidate/job-search.html?searchType=personalizedSearch'
                     f'&from=submit&txtKeywords={q}&txtLocation={loc}',
        'Instahyre': f'https://www.instahyre.com/{t_slug}-jobs-in-{l_slug}',
        'Indeed': f'https://in.indeed.com/jobs?q={q}&l={loc}'
                  + (f'&explvl={INDEED_LEVEL[exp]}' if exp in INDEED_LEVEL else ''),
    }
    label = f"{title} jobs in {location or 'India'}"
    return [dict(p, title=label, url=urls[p['name']]) for p in PORTALS]
