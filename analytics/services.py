"""
Analytics service for calculating engineer metrics and scorecards.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from django.db.models import Avg, Count, Q, F, FloatField, ExpressionWrapper
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.conf import settings

from zoho.models import Engineer, Ticket
from analytics.models import (
    EngineerMetrics,
    TeamBenchmark,
    WeeklyScorecard,
    BurnoutRiskAssessment
)

logger = logging.getLogger(__name__)


class MetricsCalculator:
    """
    Calculate engineer performance metrics.
    """
    
    def calculate_engineer_metrics(
        self,
        engineer: Engineer,
        period_start: datetime,
        period_end: datetime,
        period_type: str = 'daily'
    ) -> EngineerMetrics:
        """
        Calculate metrics for an engineer for a specific period.
        
        Args:
            engineer: Engineer instance
            period_start: Period start datetime
            period_end: Period end datetime
            period_type: Type of period (hourly, daily, weekly)
            
        Returns:
            EngineerMetrics instance
        """
        logger.info(
            f"Calculating metrics for {engineer.full_name} "
            f"({period_start.date()} to {period_end.date()})"
        )
        
        # Get tickets in period
        tickets_in_period = Ticket.objects.filter(
            assignee=engineer,
            created_time__gte=period_start,
            created_time__lt=period_end
        )
        
        # Load metrics
        tickets_assigned = tickets_in_period.count()
        tickets_resolved = tickets_in_period.filter(status='Closed').count()
        tickets_open = Ticket.objects.filter(
            assignee=engineer,
            status__in=['Open', 'On Hold', 'Escalated']
        ).count()
        
        backlog_size = Ticket.objects.filter(
            assignee=engineer,
            status__in=['Open', 'On Hold'],
            created_time__lt=period_end
        ).count()
        
        high_priority_count = tickets_in_period.filter(
            priority__in=['High', 'Urgent']
        ).count()
        
        # Time metrics
        response_times = []
        resolution_times = []
        
        for ticket in tickets_in_period:
            # First response time
            if ticket.first_response_time:
                delta = ticket.first_response_time - ticket.created_time
                response_times.append(delta.total_seconds() / 3600)
            
            # Resolution time
            if ticket.resolution_time_hours:
                resolution_times.append(ticket.resolution_time_hours)
        
        avg_first_response = self._calculate_avg(response_times)
        median_first_response = self._calculate_median(response_times)
        avg_resolution = self._calculate_avg(resolution_times)
        median_resolution = self._calculate_median(resolution_times)
        
        # Quality metrics
        total_with_sla = tickets_in_period.filter(
            Q(first_response_sla_due__isnull=False) | Q(resolution_sla_due__isnull=False)
        ).count()
        
        sla_breaches = tickets_in_period.filter(
            Q(first_response_sla_breach=True) | Q(resolution_sla_breach=True)
        ).count()
        
        sla_compliance = 0.0
        if total_with_sla > 0:
            sla_compliance = ((total_with_sla - sla_breaches) / total_with_sla) * 100
        
        first_response_breaches = tickets_in_period.filter(
            first_response_sla_breach=True
        ).count()
        
        resolution_breaches = tickets_in_period.filter(
            resolution_sla_breach=True
        ).count()
        
        # Reopen rate
        reopened_tickets = tickets_in_period.filter(reopen_count__gt=0).count()
        reopen_rate = 0.0
        if tickets_resolved > 0:
            reopen_rate = (reopened_tickets / tickets_resolved) * 100
        
        escalation_count = tickets_in_period.filter(escalation_count__gt=0).count()
        
        # Create or update metrics
        metrics, created = EngineerMetrics.objects.update_or_create(
            engineer=engineer,
            period_start=period_start,
            period_type=period_type,
            defaults={
                'period_end': period_end,
                'tickets_assigned': tickets_assigned,
                'tickets_resolved': tickets_resolved,
                'tickets_open': tickets_open,
                'backlog_size': backlog_size,
                'high_priority_count': high_priority_count,
                'avg_first_response_time': avg_first_response,
                'median_first_response_time': median_first_response,
                'avg_resolution_time': avg_resolution,
                'median_resolution_time': median_resolution,
                'sla_compliance_percent': sla_compliance,
                'first_response_sla_breaches': first_response_breaches,
                'resolution_sla_breaches': resolution_breaches,
                'reopen_rate': reopen_rate,
                'escalation_count': escalation_count,
            }
        )
        
        logger.info(f"Metrics calculated for {engineer.full_name}: {metrics.id}")
        return metrics
    
    def calculate_team_benchmark(
        self,
        period_start: datetime,
        period_end: datetime,
        period_type: str = 'daily'
    ) -> TeamBenchmark:
        """
        Calculate team-wide benchmarks.
        
        Args:
            period_start: Period start datetime
            period_end: Period end datetime
            period_type: Type of period
            
        Returns:
            TeamBenchmark instance
        """
        logger.info(f"Calculating team benchmark for {period_start.date()} to {period_end.date()}")
        
        # Get all engineer metrics for this period
        engineer_metrics = EngineerMetrics.objects.filter(
            period_start=period_start,
            period_type=period_type
        )
        
        if not engineer_metrics.exists():
            logger.warning("No engineer metrics found for team benchmark")
            return None
        
        # Aggregate metrics
        aggregates = engineer_metrics.aggregate(
            avg_first_response=Avg('avg_first_response_time'),
            avg_resolution=Avg('avg_resolution_time'),
            avg_sla_compliance=Avg('sla_compliance_percent'),
            avg_reopen_rate=Avg('reopen_rate'),
            total_tickets=Count('tickets_assigned'),
            total_engineers=Count('engineer', distinct=True)
        )
        
        # Calculate medians
        response_times = list(
            engineer_metrics.filter(median_first_response_time__isnull=False)
            .values_list('median_first_response_time', flat=True)
        )
        resolution_times = list(
            engineer_metrics.filter(median_resolution_time__isnull=False)
            .values_list('median_resolution_time', flat=True)
        )
        
        benchmark, created = TeamBenchmark.objects.update_or_create(
            period_start=period_start,
            period_type=period_type,
            defaults={
                'period_end': period_end,
                'avg_first_response_time': aggregates['avg_first_response'],
                'median_first_response_time': self._calculate_median(response_times),
                'avg_resolution_time': aggregates['avg_resolution'],
                'median_resolution_time': self._calculate_median(resolution_times),
                'avg_sla_compliance': aggregates['avg_sla_compliance'] or 0.0,
                'avg_reopen_rate': aggregates['avg_reopen_rate'] or 0.0,
                'total_tickets_handled': aggregates['total_tickets'] or 0,
                'total_engineers': aggregates['total_engineers'] or 0,
            }
        )
        
        logger.info(f"Team benchmark calculated: {benchmark.id}")
        return benchmark
    
    def _calculate_avg(self, values: List[float]) -> Optional[float]:
        """Calculate average, returning None if no values."""
        if not values:
            return None
        return sum(values) / len(values)
    
    def _calculate_median(self, values: List[float]) -> Optional[float]:
        """Calculate median, returning None if no values."""
        if not values:
            return None
        sorted_values = sorted(values)
        n = len(sorted_values)
        if n % 2 == 0:
            return (sorted_values[n//2 - 1] + sorted_values[n//2]) / 2
        else:
            return sorted_values[n//2]


class ScorecardGenerator:
    """
    Generate weekly engineer scorecards.
    """
    
    def __init__(self):
        self.calculator = MetricsCalculator()
    
    def generate_weekly_scorecard(
        self,
        engineer: Engineer,
        week_start: datetime.date
    ) -> WeeklyScorecard:
        """
        Generate weekly scorecard for an engineer.
        
        Args:
            engineer: Engineer instance
            week_start: Start of week (Monday)
            
        Returns:
            WeeklyScorecard instance
        """
        week_end = week_start + timedelta(days=6)
        
        logger.info(f"Generating weekly scorecard for {engineer.full_name} - Week of {week_start}")
        
        # Get weekly metrics
        period_start = timezone.make_aware(datetime.combine(week_start, datetime.min.time()))
        period_end = timezone.make_aware(datetime.combine(week_end, datetime.max.time()))
        
        weekly_metrics = EngineerMetrics.objects.filter(
            engineer=engineer,
            period_start__gte=period_start,
            period_start__lt=period_end,
            period_type='daily'
        )
        
        # Aggregate weekly data
        tickets_handled = sum(m.tickets_assigned for m in weekly_metrics)
        tickets_resolved = sum(m.tickets_resolved for m in weekly_metrics)
        
        avg_sla_compliance = self.calculator._calculate_avg([
            m.sla_compliance_percent for m in weekly_metrics if m.sla_compliance_percent
        ]) or 0.0
        
        avg_response_time = self.calculator._calculate_avg([
            m.avg_first_response_time for m in weekly_metrics if m.avg_first_response_time
        ])
        
        avg_resolution_time = self.calculator._calculate_avg([
            m.avg_resolution_time for m in weekly_metrics if m.avg_resolution_time
        ])
        
        avg_reopen_rate = self.calculator._calculate_avg([
            m.reopen_rate for m in weekly_metrics if m.reopen_rate is not None
        ]) or 0.0
        
        escalation_count = sum(m.escalation_count for m in weekly_metrics)
        
        # Determine backlog trend
        backlog_sizes = [m.backlog_size for m in weekly_metrics.order_by('period_start')]
        backlog_trend = self._determine_trend(backlog_sizes)
        
        # Get team benchmark
        team_benchmark = TeamBenchmark.objects.filter(
            period_start__gte=period_start,
            period_start__lt=period_end,
            period_type='daily'
        ).first()
        
        performance_vs_team = self._compare_to_team(
            avg_sla_compliance,
            team_benchmark.avg_sla_compliance if team_benchmark else None
        )
        
        # Get burnout risk
        burnout_assessment = BurnoutRiskAssessment.objects.filter(
            engineer=engineer,
            assessment_date__gte=week_start,
            assessment_date__lte=week_end
        ).order_by('-assessment_date').first()
        
        burnout_risk = burnout_assessment.risk_level if burnout_assessment else 'low'
        
        # Create scorecard
        scorecard, created = WeeklyScorecard.objects.update_or_create(
            engineer=engineer,
            week_start=week_start,
            defaults={
                'week_end': week_end,
                'tickets_handled': tickets_handled,
                'tickets_resolved': tickets_resolved,
                'sla_compliance_percent': avg_sla_compliance,
                'avg_response_time_hours': avg_response_time,
                'avg_resolution_time_hours': avg_resolution_time,
                'reopen_rate': avg_reopen_rate,
                'escalation_count': escalation_count,
                'backlog_trend': backlog_trend,
                'performance_vs_team': performance_vs_team,
                'burnout_risk_level': burnout_risk,
            }
        )
        
        logger.info(f"Weekly scorecard generated: {scorecard.id}")
        return scorecard
    
    def _determine_trend(self, values: List[int]) -> str:
        """Determine trend from list of values."""
        if len(values) < 2:
            return 'stable'
        
        # Simple linear trend
        first_half = sum(values[:len(values)//2]) / (len(values)//2)
        second_half = sum(values[len(values)//2:]) / (len(values) - len(values)//2)
        
        change_percent = ((second_half - first_half) / max(first_half, 1)) * 100
        
        if change_percent < -10:
            return 'improving'
        elif change_percent > 10:
            return 'worsening'
        else:
            return 'stable'
    
    def _compare_to_team(self, engineer_value: float, team_avg: Optional[float]) -> str:
        """Compare engineer performance to team average."""
        if team_avg is None:
            return ''
        
        if engineer_value >= team_avg * 1.1:
            return 'Above average (Top 25%)'
        elif engineer_value >= team_avg:
            return 'Above average'
        elif engineer_value >= team_avg * 0.9:
            return 'Average'
        else:
            return 'Below average'


class BurnoutDetector:
    """
    Ethical burnout risk detection based on workload patterns.
    """
    
    def assess_burnout_risk(
        self,
        engineer: Engineer,
        assessment_date: datetime.date = None
    ) -> BurnoutRiskAssessment:
        """
        Assess burnout risk for an engineer.
        
        Args:
            engineer: Engineer instance
            assessment_date: Date of assessment (defaults to today)
            
        Returns:
            BurnoutRiskAssessment instance
        """
        if assessment_date is None:
            assessment_date = timezone.now().date()
        
        logger.info(f"Assessing burnout risk for {engineer.full_name} on {assessment_date}")
        
        # Get recent metrics (last 14 days)
        lookback_start = assessment_date - timedelta(days=14)
        recent_metrics = EngineerMetrics.objects.filter(
            engineer=engineer,
            period_start__date__gte=lookback_start,
            period_start__date__lte=assessment_date,
            period_type='daily'
        ).order_by('period_start')
        
        if not recent_metrics.exists():
            logger.warning(f"No recent metrics for {engineer.full_name}")
            return None
        
        # Analyze signals
        workloads = [m.tickets_assigned for m in recent_metrics]
        mttr_values = [m.avg_resolution_time for m in recent_metrics if m.avg_resolution_time]
        backlogs = [m.backlog_size for m in recent_metrics]
        
        # Signal 1: Sustained high workload
        avg_workload = sum(workloads) / len(workloads)
        sustained_high_workload = avg_workload > settings.BURNOUT_HIGH_WORKLOAD_THRESHOLD
        
        # Signal 2: Rising MTTR
        rising_mttr = False
        if len(mttr_values) >= 2:
            first_half_mttr = sum(mttr_values[:len(mttr_values)//2]) / (len(mttr_values)//2)
            second_half_mttr = sum(mttr_values[len(mttr_values)//2:]) / (len(mttr_values) - len(mttr_values)//2)
            mttr_change = ((second_half_mttr - first_half_mttr) / max(first_half_mttr, 1)) * 100
            rising_mttr = mttr_change > settings.BURNOUT_MTTR_INCREASE_PERCENT
        else:
            mttr_change = None
        
        # Signal 3: Increasing backlog
        backlog_change = backlogs[-1] - backlogs[0] if len(backlogs) >= 2 else 0
        increasing_backlog = backlog_change > settings.BURNOUT_BACKLOG_THRESHOLD
        
        # Signal 4: Frequent SLA pressure
        sla_breach_count = sum(
            m.first_response_sla_breaches + m.resolution_sla_breaches
            for m in recent_metrics
        )
        frequent_sla_pressure = sla_breach_count > 5
        
        # Signal 5: No recovery periods (consistently high workload)
        low_workload_days = sum(1 for w in workloads if w < avg_workload * 0.5)
        no_recovery_periods = low_workload_days == 0
        
        # Calculate risk level
        risk_signals = sum([
            sustained_high_workload,
            rising_mttr,
            increasing_backlog,
            frequent_sla_pressure,
            no_recovery_periods
        ])
        
        if risk_signals >= 4:
            risk_level = 'high'
        elif risk_signals >= 2:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            risk_level,
            sustained_high_workload,
            rising_mttr,
            increasing_backlog
        )
        
        # Create assessment
        assessment, created = BurnoutRiskAssessment.objects.update_or_create(
            engineer=engineer,
            assessment_date=assessment_date,
            defaults={
                'risk_level': risk_level,
                'sustained_high_workload': sustained_high_workload,
                'rising_mttr': rising_mttr,
                'increasing_backlog': increasing_backlog,
                'frequent_sla_pressure': frequent_sla_pressure,
                'no_recovery_periods': no_recovery_periods,
                'current_workload': int(avg_workload),
                'workload_trend': 'increasing' if workloads[-1] > workloads[0] else 'stable',
                'mttr_change_percent': mttr_change,
                'backlog_change': backlog_change,
                'recommendations': recommendations,
            }
        )
        
        logger.info(f"Burnout risk assessed: {engineer.full_name} - {risk_level} risk")
        return assessment
    
    def _generate_recommendations(
        self,
        risk_level: str,
        high_workload: bool,
        rising_mttr: bool,
        increasing_backlog: bool
    ) -> str:
        """Generate recommendations based on risk signals."""
        recommendations = []
        
        if risk_level == 'high':
            recommendations.append("⚠️ HIGH RISK: Immediate intervention recommended")
        
        if high_workload:
            recommendations.append("• Consider redistributing workload")
        
        if rising_mttr:
            recommendations.append("• Investigate causes of increasing resolution time")
            recommendations.append("• Provide additional support or training")
        
        if increasing_backlog:
            recommendations.append("• Help clear backlog with team support")
        
        if risk_level == 'low':
            recommendations.append("✓ Workload appears sustainable")
        
        return '\n'.join(recommendations)
