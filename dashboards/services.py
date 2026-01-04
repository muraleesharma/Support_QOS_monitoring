"""
Manager Dashboard service for aggregating QOS and team health metrics.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from django.db.models import Count, Avg, Q, Sum, F
from django.utils import timezone
from django.core.cache import cache

from zoho.models import Ticket, Engineer, Department
from analytics.models import EngineerMetrics, WeeklyScorecard, BurnoutRiskAssessment
from alerts.models import SLAAlert

logger = logging.getLogger(__name__)


class ManagerDashboardService:
    """
    Service for generating manager dashboard data.
    """
    
    def __init__(self):
        self.cache_timeout = 300  # 5 minutes
    
    def get_overview(self) -> Dict[str, Any]:
        """
        Get high-level overview metrics.
        
        Returns:
            Dictionary with overview metrics
        """
        cache_key = 'dashboard_overview'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        logger.info("Generating manager dashboard overview")
        
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=today_start.weekday())
        
        # Total tickets
        total_open = Ticket.objects.filter(
            status__in=['Open', 'On Hold', 'Escalated']
        ).count()
        
        total_closed_today = Ticket.objects.filter(
            status='Closed',
            closed_time__gte=today_start
        ).count()
        
        total_closed_week = Ticket.objects.filter(
            status='Closed',
            closed_time__gte=week_start
        ).count()
        
        # SLA metrics
        sla_stats = self._get_sla_stats()
        
        # Active engineers
        active_engineers = Engineer.objects.filter(is_active=True).count()
        
        # Recent alerts
        active_alerts = SLAAlert.objects.filter(
            is_resolved=False,
            created_at__gte=today_start
        ).count()
        
        overview = {
            'timestamp': now.isoformat(),
            'tickets': {
                'open': total_open,
                'closed_today': total_closed_today,
                'closed_this_week': total_closed_week,
            },
            'sla': sla_stats,
            'team': {
                'active_engineers': active_engineers,
            },
            'alerts': {
                'active_count': active_alerts,
            }
        }
        
        cache.set(cache_key, overview, self.cache_timeout)
        return overview
    
    def get_qos_metrics(self) -> Dict[str, Any]:
        """
        Get detailed QOS (Quality of Service) metrics.
        
        Returns:
            Dictionary with QOS metrics
        """
        cache_key = 'dashboard_qos'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        logger.info("Generating QOS metrics")
        
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=today_start.weekday())
        
        # SLA compliance
        sla_stats = self._get_sla_stats()
        
        # Response and resolution times
        recent_tickets = Ticket.objects.filter(
            created_time__gte=week_start
        )
        
        response_times = []
        resolution_times = []
        
        for ticket in recent_tickets:
            if ticket.first_response_time:
                delta = ticket.first_response_time - ticket.created_time
                response_times.append(delta.total_seconds() / 3600)
            
            if ticket.resolution_time_hours:
                resolution_times.append(ticket.resolution_time_hours)
        
        avg_response_time = sum(response_times) / len(response_times) if response_times else None
        avg_resolution_time = sum(resolution_times) / len(resolution_times) if resolution_times else None
        
        # Ticket aging
        aging_tickets = Ticket.objects.filter(
            status__in=['Open', 'On Hold', 'Escalated']
        ).order_by('created_time')[:10]
        
        aging_list = [
            {
                'ticket_number': t.ticket_number,
                'subject': t.subject[:50],
                'age_hours': t.age_hours,
                'priority': t.priority,
                'assignee': t.assignee.full_name if t.assignee else 'Unassigned'
            }
            for t in aging_tickets
        ]
        
        qos = {
            'sla_compliance': sla_stats,
            'response_time': {
                'average_hours': round(avg_response_time, 2) if avg_response_time else None,
                'sample_size': len(response_times)
            },
            'resolution_time': {
                'average_hours': round(avg_resolution_time, 2) if avg_resolution_time else None,
                'sample_size': len(resolution_times)
            },
            'aging_tickets': aging_list
        }
        
        cache.set(cache_key, qos, self.cache_timeout)
        return qos
    
    def get_team_health(self) -> Dict[str, Any]:
        """
        Get team health and capacity metrics.
        
        Returns:
            Dictionary with team health metrics
        """
        cache_key = 'dashboard_team_health'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        logger.info("Generating team health metrics")
        
        # Workload distribution
        engineers = Engineer.objects.filter(is_active=True)
        
        workload_distribution = []
        for engineer in engineers:
            open_tickets = Ticket.objects.filter(
                assignee=engineer,
                status__in=['Open', 'On Hold', 'Escalated']
            ).count()
            
            high_priority = Ticket.objects.filter(
                assignee=engineer,
                status__in=['Open', 'On Hold', 'Escalated'],
                priority__in=['High', 'Urgent']
            ).count()
            
            workload_distribution.append({
                'engineer': engineer.full_name,
                'open_tickets': open_tickets,
                'high_priority': high_priority
            })
        
        # Sort by workload
        workload_distribution.sort(key=lambda x: x['open_tickets'], reverse=True)
        
        # Burnout risk
        today = timezone.now().date()
        burnout_assessments = BurnoutRiskAssessment.objects.filter(
            assessment_date=today,
            engineer__is_active=True
        )
        
        burnout_summary = {
            'high': burnout_assessments.filter(risk_level='high').count(),
            'medium': burnout_assessments.filter(risk_level='medium').count(),
            'low': burnout_assessments.filter(risk_level='low').count(),
        }
        
        at_risk_engineers = [
            {
                'engineer': ba.engineer.full_name,
                'risk_level': ba.risk_level,
                'workload': ba.current_workload,
                'recommendations': ba.recommendations
            }
            for ba in burnout_assessments.filter(risk_level__in=['high', 'medium'])
        ]
        
        # Backlog concentration
        total_backlog = Ticket.objects.filter(
            status__in=['Open', 'On Hold']
        ).count()
        
        team_health = {
            'workload_distribution': workload_distribution[:10],  # Top 10
            'burnout_risk': {
                'summary': burnout_summary,
                'at_risk_engineers': at_risk_engineers
            },
            'total_backlog': total_backlog,
            'team_size': engineers.count()
        }
        
        cache.set(cache_key, team_health, self.cache_timeout)
        return team_health
    
    def get_engineer_snapshot(self) -> Dict[str, Any]:
        """
        Get snapshot of engineer performance.
        
        Returns:
            Dictionary with engineer snapshots
        """
        cache_key = 'dashboard_engineer_snapshot'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        logger.info("Generating engineer snapshot")
        
        # Get recent metrics (last 7 days)
        week_ago = timezone.now() - timedelta(days=7)
        
        engineers = Engineer.objects.filter(is_active=True)
        snapshots = []
        
        for engineer in engineers:
            recent_metrics = EngineerMetrics.objects.filter(
                engineer=engineer,
                period_start__gte=week_ago,
                period_type='daily'
            )
            
            if not recent_metrics.exists():
                continue
            
            total_handled = sum(m.tickets_assigned for m in recent_metrics)
            total_resolved = sum(m.tickets_resolved for m in recent_metrics)
            avg_sla_compliance = sum(m.sla_compliance_percent for m in recent_metrics) / recent_metrics.count()
            
            # Get latest scorecard
            latest_scorecard = WeeklyScorecard.objects.filter(
                engineer=engineer
            ).order_by('-week_start').first()
            
            snapshots.append({
                'engineer': engineer.full_name,
                'email': engineer.email,
                'department': engineer.department.name if engineer.department else None,
                'last_7_days': {
                    'tickets_handled': total_handled,
                    'tickets_resolved': total_resolved,
                    'sla_compliance': round(avg_sla_compliance, 1)
                },
                'latest_scorecard': {
                    'week': str(latest_scorecard.week_start) if latest_scorecard else None,
                    'performance_vs_team': latest_scorecard.performance_vs_team if latest_scorecard else None,
                    'burnout_risk': latest_scorecard.burnout_risk_level if latest_scorecard else 'low'
                }
            })
        
        # Sort by tickets handled
        snapshots.sort(key=lambda x: x['last_7_days']['tickets_handled'], reverse=True)
        
        snapshot_data = {
            'engineers': snapshots,
            'total_engineers': len(snapshots)
        }
        
        cache.set(cache_key, snapshot_data, self.cache_timeout)
        return snapshot_data
    
    def get_alerts_summary(self) -> Dict[str, Any]:
        """
        Get summary of active alerts and risks.
        
        Returns:
            Dictionary with alerts summary
        """
        cache_key = 'dashboard_alerts'
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        logger.info("Generating alerts summary")
        
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Active SLA alerts
        active_alerts = SLAAlert.objects.filter(
            is_resolved=False
        ).order_by('-created_at')
        
        breach_alerts = active_alerts.filter(severity='breach')
        warning_alerts = active_alerts.filter(severity='warning')
        
        # Format alerts
        formatted_breaches = [
            {
                'ticket_number': alert.ticket.ticket_number,
                'subject': alert.ticket.subject[:50],
                'alert_type': alert.get_alert_type_display(),
                'time_overdue_minutes': abs(alert.time_remaining_minutes),
                'engineer': alert.engineer.full_name if alert.engineer else 'Unassigned',
                'department': alert.department.name if alert.department else None,
                'priority': alert.ticket.priority
            }
            for alert in breach_alerts[:20]
        ]
        
        formatted_warnings = [
            {
                'ticket_number': alert.ticket.ticket_number,
                'subject': alert.ticket.subject[:50],
                'alert_type': alert.get_alert_type_display(),
                'time_remaining_minutes': alert.time_remaining_minutes,
                'percent_elapsed': round(alert.percent_elapsed, 1),
                'engineer': alert.engineer.full_name if alert.engineer else 'Unassigned',
                'priority': alert.ticket.priority
            }
            for alert in warning_alerts[:20]
        ]
        
        # Escalation hotspots
        escalated_tickets = Ticket.objects.filter(
            status='Escalated'
        ).order_by('-modified_time')[:10]
        
        escalations = [
            {
                'ticket_number': t.ticket_number,
                'subject': t.subject[:50],
                'assignee': t.assignee.full_name if t.assignee else 'Unassigned',
                'escalation_count': t.escalation_count,
                'age_hours': t.age_hours
            }
            for t in escalated_tickets
        ]
        
        # Critical aging tickets
        critical_aging = Ticket.objects.filter(
            status__in=['Open', 'On Hold', 'Escalated'],
            priority__in=['High', 'Urgent']
        ).order_by('created_time')[:10]
        
        aging_critical = [
            {
                'ticket_number': t.ticket_number,
                'subject': t.subject[:50],
                'priority': t.priority,
                'age_hours': round(t.age_hours, 1),
                'assignee': t.assignee.full_name if t.assignee else 'Unassigned'
            }
            for t in critical_aging
        ]
        
        alerts_summary = {
            'sla_breaches': {
                'count': breach_alerts.count(),
                'alerts': formatted_breaches
            },
            'sla_warnings': {
                'count': warning_alerts.count(),
                'alerts': formatted_warnings
            },
            'escalations': {
                'count': len(escalations),
                'tickets': escalations
            },
            'aging_critical_tickets': {
                'count': len(aging_critical),
                'tickets': aging_critical
            }
        }
        
        cache.set(cache_key, alerts_summary, self.cache_timeout)
        return alerts_summary
    
    def _get_sla_stats(self) -> Dict[str, Any]:
        """Get SLA compliance statistics."""
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=today_start.weekday())
        
        # Today's SLA
        today_tickets = Ticket.objects.filter(
            created_time__gte=today_start
        )
        
        today_with_sla = today_tickets.filter(
            Q(first_response_sla_due__isnull=False) | Q(resolution_sla_due__isnull=False)
        ).count()
        
        today_breaches = today_tickets.filter(
            Q(first_response_sla_breach=True) | Q(resolution_sla_breach=True)
        ).count()
        
        today_compliance = 0.0
        if today_with_sla > 0:
            today_compliance = ((today_with_sla - today_breaches) / today_with_sla) * 100
        
        # Week's SLA
        week_tickets = Ticket.objects.filter(
            created_time__gte=week_start
        )
        
        week_with_sla = week_tickets.filter(
            Q(first_response_sla_due__isnull=False) | Q(resolution_sla_due__isnull=False)
        ).count()
        
        week_breaches = week_tickets.filter(
            Q(first_response_sla_breach=True) | Q(resolution_sla_breach=True)
        ).count()
        
        week_compliance = 0.0
        if week_with_sla > 0:
            week_compliance = ((week_with_sla - week_breaches) / week_with_sla) * 100
        
        return {
            'today': {
                'compliance_percent': round(today_compliance, 1),
                'breaches': today_breaches,
                'total': today_with_sla
            },
            'this_week': {
                'compliance_percent': round(week_compliance, 1),
                'breaches': week_breaches,
                'total': week_with_sla
            }
        }
