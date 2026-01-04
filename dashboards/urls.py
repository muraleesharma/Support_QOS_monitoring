"""
Dashboard app URL configuration.
"""
from django.urls import path
from dashboards.views import (
    ManagerOverviewView,
    QOSMetricsView,
    TeamHealthView,
    EngineerSnapshotView,
    AlertsSummaryView
)

app_name = 'dashboards'

urlpatterns = [
    path('manager/overview/', ManagerOverviewView.as_view(), name='manager_overview'),
    path('manager/qos/', QOSMetricsView.as_view(), name='manager_qos'),
    path('manager/team-health/', TeamHealthView.as_view(), name='manager_team_health'),
    path('manager/engineers/', EngineerSnapshotView.as_view(), name='manager_engineers'),
    path('manager/alerts/', AlertsSummaryView.as_view(), name='manager_alerts'),
]
