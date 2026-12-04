from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('analyzer/', views.analyzer, name='analyzer'),
    path('analysis/<int:pk>/', views.analysis_detail, name='analysis_detail'),
    path('analysis/<int:pk>/report.pdf', views.analysis_report, name='analysis_report'),
    path('analysis/<int:pk>/delete/', views.history_delete, name='history_delete'),
    path('builder/', views.builder, name='builder'),
    path('builder/<int:pk>/', views.builder, name='builder_edit'),
    path('builder/save/', views.builder_save, name='builder_save'),
    path('builder/download/<str:fmt>/', views.builder_download, name='builder_download'),
    path('builder/<int:pk>/delete/', views.builder_delete, name='builder_delete'),
    path('jobs/', views.job_search, name='job_search'),
    path('ats-templates/', views.ats_templates, name='ats_templates'),
    path('ats-templates/<slug:slug>/download/', views.ats_download, name='ats_download'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('analytics/', views.analytics, name='analytics'),
    path('analytics/export.xlsx', views.analytics_export, name='analytics_export'),
    path('feedback/', views.feedback, name='feedback'),
    path('about/', views.about, name='about'),
    path('accounts/signup/', views.signup, name='signup'),
]
