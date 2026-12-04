from django.contrib import admin
from .models import ResumeAnalysis, Feedback


@admin.register(ResumeAnalysis)
class ResumeAnalysisAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'analysis_type', 'target_role', 'ats_score', 'resume_score')
    list_filter = ('analysis_type', 'target_category')
    search_fields = ('user__username', 'candidate_name', 'target_role', 'filename')


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'rating', 'usability_score', 'feature_satisfaction')


from .models import SavedResume  # noqa: E402


@admin.register(SavedResume)
class SavedResumeAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'template', 'updated_at')
    search_fields = ('title', 'user__username')
