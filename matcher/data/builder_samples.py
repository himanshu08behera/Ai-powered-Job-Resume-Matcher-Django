"""Starter content for the Resume Builder (placeholders only)."""

SAMPLE_FRESHER = {
    'template': 'modern',
    'personal': {'full_name': 'Your Name', 'email': 'you@example.com', 'phone': '+91 90000 00000',
                 'location': 'Bengaluru, Karnataka', 'linkedin': 'linkedin.com/in/your-profile',
                 'portfolio': 'github.com/your-username'},
    'summary': 'Computer Science graduate with hands-on experience in Python and SQL, looking for a '
               'developer role where I can build reliable, well-tested applications and keep learning.',
    'experiences': [{'company': 'Company / Training Institute', 'position': 'Software Development Trainee',
                     'start_date': 'Jan 2026', 'end_date': 'Present',
                     'description': 'Training on full-stack Python development.',
                     'responsibilities': ['Built CRUD applications using Django and SQLite',
                                          'Wrote SQL queries for reports and data checks'],
                     'achievements': ['Completed a team project delivered in 2 weeks']}],
    'projects': [{'name': 'Project Name', 'technologies': 'Python, Django, SQLite',
                  'description': 'A web application that solves a real problem for its users.',
                  'link': 'github.com/your-username/project',
                  'responsibilities': ['Designed the database and REST endpoints'],
                  'achievements': ['Reduced manual work by automating a repeated task']}],
    'education': [{'school': 'Your College Name', 'degree': 'B.Tech', 'field': 'Computer Science',
                   'graduation_date': '2026', 'gpa': '8.5 CGPA', 'achievements': []}],
    'skills': {'technical': ['Python', 'SQL', 'Django', 'HTML', 'CSS'], 'soft': ['Communication', 'Teamwork'],
               'languages': ['English', 'Hindi'], 'tools': ['Git', 'VS Code']},
}

ATS_TEXT_TEMPLATES = {
    'fresher': ('ATS_Fresher_Resume.txt', """YOUR NAME
City, State | you@example.com | +91 90000 00000 | linkedin.com/in/your-profile | github.com/your-username

SUMMARY
2-3 lines: your degree, your main skills, and the role you want.

SKILLS
Technical: Python, SQL, Django, HTML, CSS
Tools: Git, VS Code

EDUCATION
Degree, Field - College Name (Start year - End year) - CGPA

PROJECTS
Project Name | Technologies used
- What you built and why (one line)
- Your contribution with a number or result

EXPERIENCE / TRAINING
Role - Company (Month Year - Month Year)
- Action verb + what you did + result

CERTIFICATIONS
- Certification name - Issuer - Year
"""),
    'experienced': ('ATS_Experienced_Resume.txt', """YOUR NAME
City, State | you@example.com | +91 90000 00000 | linkedin.com/in/your-profile

PROFESSIONAL SUMMARY
2-3 lines: years of experience, domain, top strengths.

SKILLS
Languages: ...
Frameworks: ...
Databases / Cloud / Tools: ...

EXPERIENCE
Job Title - Company, City (Month Year - Present)
- Led / Built / Improved ... resulting in X% or Y numbers
- ...

Job Title - Company, City (Month Year - Month Year)
- ...

PROJECTS
Project Name | Technologies
- Impact in one line

EDUCATION
Degree, Field - University (Year)

CERTIFICATIONS
- Name - Issuer - Year
"""),
}
