"""
Analytics Models
Stores engineer metrics, scorecards, and burnout risk assessments.
"""
from django.db import models
from django.utils import timezone
from zoho.models import Engineer


class EngineerMetrics(models.Model):
    """
    Periodic metrics for engineer performance.
    Calculated hourly/daily for trending.
    """
    engineer = models.ForeignKey(
        Engineer,
        on_delete=models.CASCADE,
        related_name='metrics'
    )
    
    # Time period
    period_start = models.DateTimeField(db_index=True)
    period_end = models.DateTimeField(db_index=True)
    period_type = models.CharField(
        max_length=20,
        choices=[
            ('hourly', 'Hourly'),
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
        ],
        default='daily'
    )
    
    # Load Metrics
    tickets_assigned = models.IntegerField(default=0)
    tickets_resolved = models.IntegerField(default=0)
    tickets_open = models.IntegerField(default=0)
    backlog_size = models.IntegerField(default=0)
    high_priority_count = models.IntegerField(default=0)
    
    # Time Metrics (in hours)
    avg_first_response_time = models.FloatField(null=True, blank=True)
    median_first_response_time = models.FloatField(null=True, blank=True)
    avg_resolution_time = models.FloatField(null=True, blank=True)  # MTTR
    median_resolution_time = models.FloatField(null=True, blank=True)
    
    # Quality Metrics
    sla_compliance_percent = models.FloatField(default=0.0)
    first_response_sla_breaches = models.IntegerField(default=0)
    resolution_sla_breaches = models.IntegerField(default=0)
    reopen_rate = models.FloatField(default=0.0)
    escalation_count = models.IntegerField(default=0)
    
    # Metadata
    calculated_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'engineer_metrics'
        ordering = ['-period_start']
        unique_together = ['engineer', 'period_start', 'period_type']
        indexes = [
            models.Index(fields=['engineer', 'period_start']),
            models.Index(fields=['period_type', 'period_start']),
        ]
    
    def __str__(self):
        return f"{self.engineer.full_name} - {self.period_type} - {self.period_start.date()}"


class TeamBenchmark(models.Model):
    """
    Team-wide benchmarks for comparison.
    """
    period_start = models.DateTimeField(db_index=True)
    period_end = models.DateTimeField(db_index=True)
    period_type = models.CharField(max_length=20, default='daily')
    
    # Aggregate metrics
    avg_first_response_time = models.FloatField(null=True, blank=True)
    median_first_response_time = models.FloatField(null=True, blank=True)
    avg_resolution_time = models.FloatField(null=True, blank=True)
    median_resolution_time = models.FloatField(null=True, blank=True)
    
    avg_sla_compliance = models.FloatField(default=0.0)
    avg_reopen_rate = models.FloatField(default=0.0)
    
    total_tickets_handled = models.IntegerField(default=0)
    total_engineers = models.IntegerField(default=0)
    
    calculated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'team_benchmarks'
        ordering = ['-period_start']
        unique_together = ['period_start', 'period_type']
    
    def __str__(self):
        return f"Team Benchmark - {self.period_type} - {self.period_start.date()}"


class WeeklyScorecard(models.Model):
    """
    Weekly engineer scorecard with comprehensive performance summary.
    """
    engineer = models.ForeignKey(
        Engineer,
        on_delete=models.CASCADE,
        related_name='scorecards'
    )
    
    week_start = models.DateField(db_index=True)
    week_end = models.DateField()
    
    # Summary metrics
    tickets_handled = models.IntegerField(default=0)
    tickets_resolved = models.IntegerField(default=0)
    
    sla_compliance_percent = models.FloatField(default=0.0)
    avg_response_time_hours = models.FloatField(null=True, blank=True)
    avg_resolution_time_hours = models.FloatField(null=True, blank=True)
    
    reopen_rate = models.FloatField(default=0.0)
    escalation_count = models.IntegerField(default=0)
    
    backlog_trend = models.CharField(
        max_length=20,
        choices=[
            ('improving', 'Improving'),
            ('stable', 'Stable'),
            ('worsening', 'Worsening'),
        ],
        default='stable'
    )
    
    # Comparison to team
    performance_vs_team = models.CharField(
        max_length=50,
        blank=True,
        help_text='e.g., "Above average", "Top 25%"'
    )
    
    # Burnout risk
    burnout_risk_level = models.CharField(
        max_length=20,
        choices=[
            ('low', 'Low'),
            ('medium', 'Medium'),
            ('high', 'High'),
        ],
        default='low'
    )
    
    # Notes
    notes = models.TextField(blank=True)
    
    generated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'weekly_scorecards'
        ordering = ['-week_start']
        unique_together = ['engineer', 'week_start']
        indexes = [
            models.Index(fields=['engineer', 'week_start']),
            models.Index(fields=['week_start']),
        ]
    
    def __str__(self):
        return f"{self.engineer.full_name} - Week of {self.week_start}"


class BurnoutRiskAssessment(models.Model):
    """
    Ethical burnout risk assessment based on workload patterns.
    """
    engineer = models.ForeignKey(
        Engineer,
        on_delete=models.CASCADE,
        related_name='burnout_assessments'
    )
    
    assessment_date = models.DateField(db_index=True)
    
    risk_level = models.CharField(
        max_length=20,
        choices=[
            ('low', 'Low'),
            ('medium', 'Medium'),
            ('high', 'High'),
        ],
        default='low'
    )
    
    # Risk signals
    sustained_high_workload = models.BooleanField(default=False)
    rising_mttr = models.BooleanField(default=False)
    increasing_backlog = models.BooleanField(default=False)
    frequent_sla_pressure = models.BooleanField(default=False)
    no_recovery_periods = models.BooleanField(default=False)
    
    # Metrics
    current_workload = models.IntegerField(default=0)
    workload_trend = models.CharField(max_length=20, blank=True)
    mttr_change_percent = models.FloatField(null=True, blank=True)
    backlog_change = models.IntegerField(default=0)
    
    # Recommendations
    recommendations = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'burnout_risk_assessments'
        ordering = ['-assessment_date']
        indexes = [
            models.Index(fields=['engineer', 'assessment_date']),
            models.Index(fields=['risk_level', 'assessment_date']),
        ]
    
    def __str__(self):
        return f"{self.engineer.full_name} - {self.risk_level} risk - {self.assessment_date}"
