"""
SLA monitoring and alerting service.
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail

from zoho.models import Ticket
from alerts.models import SLAAlert

logger = logging.getLogger(__name__)


class SLAMonitor:
    """
    Monitor SLA compliance and generate alerts.
    """
    
    def __init__(self):
        self.warning_threshold = settings.SLA_WARNING_THRESHOLD_PERCENT
        self.critical_threshold = settings.SLA_CRITICAL_THRESHOLD_PERCENT
    
    def monitor_sla_breaches(self) -> Dict[str, int]:
        """
        Monitor all open tickets for SLA breaches and warnings.
        
        Returns:
            Dictionary with alert counts
        """
        logger.info("Starting SLA breach monitoring")
        
        # Get all open tickets with SLA
        open_tickets = Ticket.objects.filter(
            status__in=['Open', 'On Hold', 'Escalated']
        ).filter(
            models.Q(first_response_sla_due__isnull=False) |
            models.Q(resolution_sla_due__isnull=False)
        )
        
        warnings_created = 0
        breaches_created = 0
        
        for ticket in open_tickets:
            # Check first response SLA
            if ticket.first_response_sla_due and not ticket.first_response_time:
                alert = self._check_sla(
                    ticket=ticket,
                    sla_due=ticket.first_response_sla_due,
                    alert_type='first_response',
                    is_breached=ticket.first_response_sla_breach
                )
                
                if alert:
                    if alert.severity == 'breach':
                        breaches_created += 1
                    else:
                        warnings_created += 1
            
            # Check resolution SLA
            if ticket.resolution_sla_due and ticket.status != 'Closed':
                alert = self._check_sla(
                    ticket=ticket,
                    sla_due=ticket.resolution_sla_due,
                    alert_type='resolution',
                    is_breached=ticket.resolution_sla_breach
                )
                
                if alert:
                    if alert.severity == 'breach':
                        breaches_created += 1
                    else:
                        warnings_created += 1
        
        logger.info(
            f"SLA monitoring completed: {warnings_created} warnings, "
            f"{breaches_created} breaches"
        )
        
        return {
            'warnings': warnings_created,
            'breaches': breaches_created
        }
    
    def _check_sla(
        self,
        ticket: Ticket,
        sla_due: datetime,
        alert_type: str,
        is_breached: bool
    ) -> SLAAlert:
        """
        Check SLA status and create alert if needed.
        
        Args:
            ticket: Ticket instance
            sla_due: SLA due datetime
            alert_type: Type of SLA (first_response or resolution)
            is_breached: Whether SLA is already breached
            
        Returns:
            SLAAlert instance if created, None otherwise
        """
        now = timezone.now()
        
        # Calculate time remaining
        time_remaining = sla_due - now
        time_remaining_minutes = int(time_remaining.total_seconds() / 60)
        
        # Calculate percent elapsed
        # Estimate SLA window (e.g., 24 hours for first response)
        if alert_type == 'first_response':
            sla_window_hours = 24  # Default
        else:
            sla_window_hours = 48  # Default
        
        sla_start = sla_due - timedelta(hours=sla_window_hours)
        total_minutes = (sla_due - sla_start).total_seconds() / 60
        elapsed_minutes = (now - sla_start).total_seconds() / 60
        percent_elapsed = (elapsed_minutes / total_minutes) * 100
        
        # Determine severity
        severity = None
        
        if is_breached or time_remaining_minutes < 0:
            severity = 'breach'
        elif percent_elapsed >= self.critical_threshold:
            severity = 'breach'  # Imminent breach
        elif percent_elapsed >= self.warning_threshold:
            severity = 'warning'
        
        if not severity:
            return None
        
        # Check if alert already exists (avoid duplicates)
        existing_alert = SLAAlert.objects.filter(
            ticket=ticket,
            alert_type=alert_type,
            severity=severity,
            is_resolved=False
        ).first()
        
        if existing_alert:
            # Update existing alert
            existing_alert.time_remaining_minutes = time_remaining_minutes
            existing_alert.percent_elapsed = percent_elapsed
            existing_alert.save()
            return None
        
        # Create new alert
        alert = SLAAlert.objects.create(
            ticket=ticket,
            alert_type=alert_type,
            severity=severity,
            sla_due_time=sla_due,
            time_remaining_minutes=time_remaining_minutes,
            percent_elapsed=percent_elapsed,
            engineer=ticket.assignee,
            department=ticket.department,
        )
        
        # Send notification
        self._send_alert_notification(alert)
        
        logger.info(
            f"SLA alert created: {ticket.ticket_number} - "
            f"{alert_type} - {severity}"
        )
        
        return alert
    
    def _send_alert_notification(self, alert: SLAAlert):
        """
        Send email notification for SLA alert.
        
        Args:
            alert: SLAAlert instance
        """
        try:
            subject = f"🚨 SLA {alert.get_severity_display()}: {alert.ticket.ticket_number}"
            
            message = f"""
SLA Alert Details:
==================

Ticket: {alert.ticket.ticket_number}
Subject: {alert.ticket.subject}
Priority: {alert.ticket.priority}
Status: {alert.ticket.status}

SLA Type: {alert.get_alert_type_display()}
Severity: {alert.get_severity_display()}
Due Time: {alert.sla_due_time.strftime('%Y-%m-%d %H:%M:%S')}
Time Remaining: {alert.time_remaining_minutes} minutes
Percent Elapsed: {alert.percent_elapsed:.1f}%

Assigned To: {alert.engineer.full_name if alert.engineer else 'Unassigned'}
Department: {alert.department.name if alert.department else 'N/A'}

Action Required:
- Review ticket immediately
- Respond/resolve before SLA breach
- Escalate if needed

Ticket Link: [Add your Zoho Desk URL here]
"""
            
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.ALERT_EMAIL_FROM,
                recipient_list=[settings.ALERT_EMAIL_TO],
                fail_silently=False,
            )
            
            alert.notification_sent = True
            alert.notification_sent_at = timezone.now()
            alert.save()
            
            logger.info(f"Alert notification sent for {alert.ticket.ticket_number}")
            
        except Exception as e:
            logger.error(f"Failed to send alert notification: {e}")
    
    def resolve_alerts_for_ticket(self, ticket: Ticket):
        """
        Mark alerts as resolved when ticket is updated.
        
        Args:
            ticket: Ticket instance
        """
        # Resolve first response alerts if first response is recorded
        if ticket.first_response_time:
            SLAAlert.objects.filter(
                ticket=ticket,
                alert_type='first_response',
                is_resolved=False
            ).update(
                is_resolved=True,
                resolved_at=timezone.now()
            )
        
        # Resolve resolution alerts if ticket is closed
        if ticket.status == 'Closed':
            SLAAlert.objects.filter(
                ticket=ticket,
                alert_type='resolution',
                is_resolved=False
            ).update(
                is_resolved=True,
                resolved_at=timezone.now()
            )


# Import models at the end to avoid circular imports
from django.db import models
