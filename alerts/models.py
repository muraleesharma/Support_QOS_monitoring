"""
Alerts models for SLA breach tracking.
"""
from django.db import models
from zoho.models import Ticket, Engineer, Department


class SLAAlert(models.Model):
    """
    SLA breach and warning alerts.
    """
    ALERT_TYPE_CHOICES = [
        ('first_response', 'First Response SLA'),
        ('resolution', 'Resolution SLA'),
    ]
    
    SEVERITY_CHOICES = [
        ('warning', 'Warning'),
        ('breach', 'Breach'),
    ]
    
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='sla_alerts'
    )
    
    alert_type = models.CharField(max_length=50, choices=ALERT_TYPE_CHOICES)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    
    sla_due_time = models.DateTimeField()
    time_remaining_minutes = models.IntegerField(help_text='Negative if breached')
    percent_elapsed = models.FloatField(help_text='Percentage of SLA time elapsed')
    
    # Context
    engineer = models.ForeignKey(
        Engineer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Alert management
    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    notification_sent = models.BooleanField(default=False)
    notification_sent_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sla_alerts'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['ticket', 'alert_type']),
            models.Index(fields=['severity', 'is_resolved']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.get_severity_display()} - {self.ticket.ticket_number} - {self.get_alert_type_display()}"
