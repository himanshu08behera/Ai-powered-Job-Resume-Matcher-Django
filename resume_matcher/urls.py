from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),                       # replaces your custom Admin Panel
    path('accounts/', include('django.contrib.auth.urls')),  # login / logout / password change
    path('', include('matcher.urls')),
]
