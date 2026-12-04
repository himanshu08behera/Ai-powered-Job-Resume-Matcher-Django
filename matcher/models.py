from django.conf import settings
from django.db import models


class ResumeAnalysis(models.Model):
    """One saved analysis (replaces resume_data + resume_analysis + ai_analysis tables)."""
    ANALYSIS_TYPES = [('standard', 'Standard'), ('ai', 'AI (Gemini)')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='analyses')
    analysis_type = models.CharField(max_length=10, choices=ANALYSIS_TYPES)
    filename = models.CharField(max_length=255, blank=True)
    candidate_name = models.CharField(max_length=200, blank=True)
    email = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    target_category = models.CharField(max_length=200, blank=True)
    target_role = models.CharField(max_length=200, blank=True)
    ats_score = models.IntegerField(default=0)
    resume_score = models.IntegerField(default=0)
    keyword_score = models.IntegerField(default=0)
    skills_found = models.JSONField(default=list, blank=True)
    skills_missing = models.JSONField(default=list, blank=True)
    suggestions = models.JSONField(default=list, blank=True)
    result = models.JSONField(default=dict, blank=True)   # full result for the detail page
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Resume analyses'

    def __str__(self):
        return f'{self.get_analysis_type_display()} - {self.target_role} ({self.ats_score})'


class Feedback(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             null=True, blank=True)
    rating = models.PositiveSmallIntegerField(default=5)
    usability_score = models.PositiveSmallIntegerField(default=5)
    feature_satisfaction = models.PositiveSmallIntegerField(default=5)
    missing_features = models.TextField(blank=True)
    improvement_suggestions = models.TextField(blank=True)
    user_experience = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Feedback {self.rating}/5 on {self.created_at:%d %b %Y}'


class SavedResume(models.Model):
    """A resume made in the Resume Builder."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_resumes')
    title = models.CharField(max_length=120, default='My resume')
    template = models.CharField(max_length=20, default='modern')
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.title} ({self.user})'
