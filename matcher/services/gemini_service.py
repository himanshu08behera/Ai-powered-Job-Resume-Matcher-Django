"""Gemini AI resume analysis (ported from utils/ai_resume_analyzer.py, no Streamlit)."""
import re

from django.conf import settings

try:
    from google import genai
except ImportError:          # lets the rest of the site run even if the package is missing
    genai = None


def _clean_markdown(text):
    if not text:
        return ''
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'__(.*?)__', r'\1', text)
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    return text.strip()


def _bullets(analysis, heading):
    """Pull the '- point' lines under a '## heading' section."""
    if heading not in analysis:
        return []
    section = analysis.split(heading)[1].split('##')[0]
    out = []
    for line in section.split('\n'):
        line = line.strip()
        if line.startswith(('-', '*', '•')):
            out.append(_clean_markdown(line.lstrip('-*• ').strip()))
    return [o for o in out if o]


def _score(pattern, text):
    m = re.search(pattern, text)
    return max(0, min(int(m.group(1)), 100)) if m else 0


def build_prompt(resume_text, job_role=None, job_description=None):
    prompt = f"""
You are an expert resume analyst with deep knowledge of industry standards, job requirements, and hiring practices. Provide a comprehensive, detailed analysis of the resume below.

Structure your response EXACTLY in this format:

## Overall Assessment
[Detailed assessment of overall quality, formatting, organisation and impression.]

## Professional Profile Analysis
[Career narrative, trajectory and how well the story comes across.]

## Skills Analysis
- **Current Skills**: [All skills shown, grouped by type.]
- **Skill Proficiency**: [Apparent level in key skills.]
- **Missing Skills**: [Important missing skills for the target role and why they matter.]

## Experience Analysis
[Action verbs, quantified achievements, relevance. Suggest specific improvements.]

## Education Analysis
[Relevance of degrees/certifications and what is missing.]

## Key Strengths
[List 5-7 strengths, each as a line starting with "- ".]

## Areas for Improvement
[List 5-7 actionable improvements, each as a line starting with "- ".]

## ATS Optimization Assessment
[How well the resume suits Applicant Tracking Systems. Give the score exactly as "ATS Score: XX/100", then suggest keywords and formatting changes.]

## Recommended Courses/Certifications
[5-7 courses/certifications, each as a line starting with "- ", with a short reason.]

## Resume Score
[Exactly "Resume Score: XX/100". Significant issues <60, average 60-75, good 75-85, excellent 85-100.]

Resume:
{resume_text}
"""
    if job_role:
        prompt += f"""

The candidate is targeting the role: {job_role}

## Role Alignment Analysis
[How well the resume aligns with {job_role} and how to align it better.]
"""
    if job_description:
        prompt += f"""

Also compare the resume to this job description:

{job_description}

## Job Match Analysis
[Detailed match analysis with a match percentage and areas of alignment / misalignment.]

## Key Job Requirements Not Met
[Requirements missing from the resume and how to address each gap.]
"""
    return prompt


def analyze_with_gemini(resume_text, job_role=None, job_description=None):
    """Returns a dict. On failure returns {'error': '...'}."""
    if not resume_text:
        return {'error': 'Resume text is required for analysis.'}
    if genai is None:
        return {'error': 'The google-genai package is not installed. '
                         'Run: pip install -r requirements.txt'}
    if not settings.GOOGLE_API_KEY:
        return {'error': 'GOOGLE_API_KEY is not set. Add it to your .env file and restart the server.'}

    try:
        client = genai.Client(api_key=settings.GOOGLE_API_KEY)
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=build_prompt(resume_text, job_role, job_description))
        analysis = (response.text or '').strip()
        if not analysis:
            return {'error': 'Gemini returned an empty response. Try again.'}
    except Exception as e:
        return {'error': f'Gemini request failed: {e}'}

    return {
        'full_response': analysis,
        'score': _score(r'Resume Score:\s*(\d{1,3})\s*/\s*100', analysis),
        'ats_score': _score(r'ATS Score:\s*(\d{1,3})\s*/\s*100', analysis),
        'strengths': _bullets(analysis, '## Key Strengths'),
        'weaknesses': _bullets(analysis, '## Areas for Improvement'),
        'suggestions': _bullets(analysis, '## Recommended Courses'),
        'model_used': settings.GEMINI_MODEL,
    }
