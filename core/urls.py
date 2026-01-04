"""
URL Configuration for Zoho QOS Platform.
"""
from django.contrib import admin
from django.urls import path, include

from core.views import APIRootView, DashboardHomeView

urlpatterns = [
    path('', DashboardHomeView.as_view(), name='dashboard-home'),
    path('api/', APIRootView.as_view(), name='api-root'),
    path('admin/', admin.site.urls),
    path('api/zoho/', include('zoho.urls')),
    path('api/analytics/', include('analytics.urls')),
    path('api/dashboard/', include('dashboards.urls')),
    path('api/alerts/', include('alerts.urls')),
]
