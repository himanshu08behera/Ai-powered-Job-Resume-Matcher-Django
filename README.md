# AI-Powered Job & Resume Matcher (Django + Gemini API)

A full-stack Django web application that evaluates resumes against job descriptions using both rule-based ATS analysis and the **Google Gemini API (`gemini-2.5-flash`)**, complete with an interactive **Resume Builder (PDF/DOCX export)**, analysis history dashboard, and staff analytics.

---

## Key Features
- **Dual Resume Analyzer (Standard + AI):** Extracts text from uploaded PDFs (`pypdf`), computes ATS keyword match scores, detects skill gaps, and generates structured improvement feedback via `google-genai`.
- **Dashboard & History:** Tracks past resume evaluations, scores, charts, and generates downloadable **PDF reports** (`reportlab`) for each analysis.
- **4-Template Resume Builder:** Live resume preview with saved database state and one-click **PDF** and **DOCX** (`python-docx`) export.
- **ATS Templates & Job Search Hub:** Downloadable ATS-ready text templates alongside curated job portal links and role insights.
- **Role-Based Auth & Analytics:** Secure Django authentication (hashed passwords), Django Admin (`/admin/`), and staff-only analytics with **Excel export** (`openpyxl`).

---

## Tech Stack
- **Backend:** Python, Django (`>=5.2`), Django ORM, SQLite
- **AI & Parsing:** Google Gemini API (`google-genai`), `pypdf`, `markdown`
- **Document Export:** `reportlab` (PDF), `python-docx` (DOCX), `openpyxl` (Excel)
- **Frontend:** Django Templates, HTML, CSS, JavaScript

---

## Architecture Overview
```text
Ai-powered-Job-Resume-Matcher-Django/
├── resume_matcher/                 # Django project settings & root routing
├── matcher/
│   ├── models.py                   # Analysis history, resume & feedback models
│   ├── views.py & urls.py          # Auth, analyzer, builder & dashboard endpoints
│   ├── forms.py                    # Input & file upload validation
│   ├── services/
│   │   ├── resume_analyzer.py      # Rule-based ATS keyword & scoring engine
│   │   └── gemini_service.py       # Gemini API client & structured prompt pipeline
│   ├── data/                       # Job roles & course recommendation datasets
│   ├── templates/ & static/        # UI templates & stylesheets
│   └── tests.py                    # Automated Django unit tests
├── templates/                      # Shared base layout templates
├── .env.example                    # Environment variable template
└── requirements.txt


Run Locally
1. Clone the repository and create a virtual environment
    Bash
    git clone https://github.com/himanshu08behera/Ai-powered-Job-Resume-Matcher-Django.git
    cd Ai-powered-Job-Resume-Matcher-Django
    python -m venv venv
Activate the virtual environment:
    Windows: venv\Scripts\activate
    Mac / Linux: source venv/bin/activate
2. Install dependencies
    Bash
    pip install -r requirements.txt
3. Configure environment variables
    Copy .env.example to .env:
    Windows: copy .env.example .env
    Mac / Linux: cp .env.example .env
    Open .env and fill in your GOOGLE_API_KEY and a DJANGO_SECRET_KEY.
4. Run migrations, create an admin user, and start the server
    Bash
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver
Open http://127.0.0.1:8000/ in your browser (Admin panel: http://127.0.0.1:8000/admin/).
5. Running Tests
    Bash
    python manage.py test
Code
I also updated the `[GitHub]` link on **AI-Powered Resume–Job Matcher** in your resume PDF builder directly to `https://github.com/himanshu08behera/Ai-powered-Job-Resume-Matcher-Django` so clicking **Download ATS PDF** already includes your exact repository link.
