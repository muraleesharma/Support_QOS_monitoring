"""
Analytics app admin configuration.
"""
from django.contrib import admin
from analytics.models import (
    EngineerMetrics,
    TeamBenchmark,
    WeeklyScorecard,
    BurnoutRiskAssessment
)


@admin.register(EngineerMetrics)
class EngineerMetricsAdmin(admin.ModelAdmin):
    list_display = [
        'engineer', 'period_type', 'period_start',
        'tickets_assigned', 'tickets_resolved', 'sla_compliance_percent',
        'avg_resolution_time'
    ]
    list_filter = ['period_type', 'period_start', 'engineer']
    search_fields = ['engineer__first_name', 'engineer__last_name']
    readonly_fields = ['calculated_at', 'updated_at']


@admin.register(TeamBenchmark)
class TeamBenchmarkAdmin(admin.ModelAdmin):
    list_display = [
        'period_type', 'period_start', 'total_engineers',
        'total_tickets_handled', 'avg_sla_compliance'
    ]
    list_filter = ['period_type', 'period_start']
    readonly_fields = ['calculated_at']


@admin.register(WeeklyScorecard)
class WeeklyScorecardAdmin(admin.ModelAdmin):
    list_display = [
        'engineer', 'week_start', 'tickets_handled',
        'sla_compliance_percent', 'burnout_risk_level',
        'performance_vs_team'
    ]
    list_filter = ['week_start', 'burnout_risk_level', 'backlog_trend']
    search_fields = ['engineer__first_name', 'engineer__last_name']
    readonly_fields = ['generated_at']


@admin.register(BurnoutRiskAssessment)
class BurnoutRiskAssessmentAdmin(admin.ModelAdmin):
    list_display = [
        'engineer', 'assessment_date', 'risk_level',
        'current_workload', 'sustained_high_workload',
        'rising_mttr', 'increasing_backlog'
    ]
    list_filter = ['risk_level', 'assessment_date', 'sustained_high_workload']
    search_fields = ['engineer__first_name', 'engineer__last_name']
    readonly_fields = ['created_at']
