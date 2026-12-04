# Smart Resume AI - Django version

Converted from the Streamlit app. Django 5/6 + SQLite + Google Gemini.

## Run it locally (about 5 minutes)

    python -m venv venv
    venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (Mac/Linux)
    pip install -r requirements.txt

    copy .env.example .env         (Windows)   |   cp .env.example .env
    # open .env and paste your GOOGLE_API_KEY

    python manage.py migrate
    python manage.py createsuperuser      # this is your admin login
    python manage.py runserver

Open http://127.0.0.1:8000/  - sign up, then use the Resume Analyzer.
Admin panel: http://127.0.0.1:8000/admin/

## Project map (old Streamlit file -> new Django place)

| Old                                   | New                                         |
|---------------------------------------|---------------------------------------------|
| app.py (ResumeApp pages)              | matcher/views.py + matcher/urls.py          |
| UI built with st.* + CSS              | templates/ + matcher/templates/ + static css|
| utils/resume_analyzer.py              | matcher/services/resume_analyzer.py (same logic) |
| utils/ai_resume_analyzer.py (Gemini)  | matcher/services/gemini_service.py          |
| config/job_roles.py, courses.py       | matcher/data/                               |
| users.db + config/auth_db.py          | Django auth (hashed passwords)              |
| admin table + Admin Panel             | Django admin (/admin/)                      |
| resume_data.db tables, feedback.db    | matcher/models.py -> db.sqlite3             |

## Pages
- Landing page (public) and Login / Sign up
- Dashboard: quick actions, stats, charts, history, PDF report per analysis
- Resume Analyzer: Standard + AI (Gemini)
- Resume Builder: 4 templates, live preview, save, PDF and DOCX download
- Job Search: links to 7 portals (no scraping), market insights, companies
- ATS Templates: tips and downloadable text templates
- Analytics + Excel export (staff users only), Django admin at /admin/

## Updating an older copy
    pip install -r requirements.txt
    python manage.py migrate

## Run the tests
    python manage.py test

## Not included
Google sign-in (needs your own Google Cloud OAuth client).
