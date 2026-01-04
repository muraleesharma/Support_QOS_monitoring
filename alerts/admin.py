"""
Alerts app admin configuration.
"""
from django.contrib import admin
from alerts.models import SLAAlert


@admin.register(SLAAlert)
class SLAAlertAdmin(admin.ModelAdmin):
    list_display = [
        'ticket', 'alert_type', 'severity',
        'time_remaining_minutes', 'percent_elapsed',
        'engineer', 'is_resolved', 'notification_sent',
        'created_at'
    ]
    list_filter = [
        'alert_type', 'severity', 'is_resolved',
        'notification_sent', 'created_at'
    ]
    search_fields = [
        'ticket__ticket_number', 'ticket__subject',
        'engineer__first_name', 'engineer__last_name'
    ]
    readonly_fields = ['created_at', 'updated_at', 'notification_sent_at', 'resolved_at']
