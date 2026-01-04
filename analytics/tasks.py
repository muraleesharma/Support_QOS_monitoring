"""
Celery tasks for analytics calculations.
"""
import logging
from datetime import datetime, timedelta
from celery import shared_task
from django.utils import timezone

from zoho.models import Engineer
from analytics.services import MetricsCalculator, ScorecardGenerator, BurnoutDetector

logger = logging.getLogger(__name__)


@shared_task(
    name='analytics.tasks.calculate_engineer_metrics',
    bind=True,
    max_retries=3
)
def calculate_engineer_metrics(self, period_type='daily'):
    """
    Calculate metrics for all engineers.
    
    Args:
        period_type: Type of period (hourly, daily, weekly)
    """
    logger.info(f"Starting engineer metrics calculation ({period_type})")
    
    try:
        calculator = MetricsCalculator()
        
        # Determine period
        now = timezone.now()
        if period_type == 'hourly':
            period_end = now.replace(minute=0, second=0, microsecond=0)
            period_start = period_end - timedelta(hours=1)
        elif period_type == 'daily':
            period_end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_start = period_end - timedelta(days=1)
        elif period_type == 'weekly':
            # Start of current week (Monday)
            period_end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            days_since_monday = period_end.weekday()
            period_start = period_end - timedelta(days=days_since_monday + 7)
            period_end = period_start + timedelta(days=7)
        else:
            raise ValueError(f"Invalid period_type: {period_type}")
        
        # Calculate for all active engineers
        engineers = Engineer.objects.filter(is_active=True)
        count = 0
        
        for engineer in engineers:
            try:
                calculator.calculate_engineer_metrics(
                    engineer=engineer,
                    period_start=period_start,
                    period_end=period_end,
                    period_type=period_type
                )
                count += 1
            except Exception as e:
                logger.error(f"Failed to calculate metrics for {engineer.full_name}: {e}")
        
        # Calculate team benchmark
        try:
            calculator.calculate_team_benchmark(
                period_start=period_start,
                period_end=period_end,
                period_type=period_type
            )
        except Exception as e:
            logger.error(f"Failed to calculate team benchmark: {e}")
        
        logger.info(f"Metrics calculation completed: {count} engineers processed")
        return {
            'status': 'success',
            'engineers_processed': count,
            'period_type': period_type
        }
        
    except Exception as e:
        logger.error(f"Metrics calculation task failed: {e}")
        raise self.retry(exc=e)


@shared_task(
    name='analytics.tasks.generate_weekly_scorecards',
    bind=True,
    max_retries=2
)
def generate_weekly_scorecards(self):
    """
    Generate weekly scorecards for all engineers.
    """
    logger.info("Starting weekly scorecard generation")
    
    try:
        generator = ScorecardGenerator()
        
        # Get last Monday
        today = timezone.now().date()
        days_since_monday = today.weekday()
        last_monday = today - timedelta(days=days_since_monday + 7)
        
        engineers = Engineer.objects.filter(is_active=True)
        count = 0
        
        for engineer in engineers:
            try:
                generator.generate_weekly_scorecard(
                    engineer=engineer,
                    week_start=last_monday
                )
                count += 1
            except Exception as e:
                logger.error(f"Failed to generate scorecard for {engineer.full_name}: {e}")
        
        logger.info(f"Weekly scorecard generation completed: {count} scorecards generated")
        return {
            'status': 'success',
            'scorecards_generated': count,
            'week_start': str(last_monday)
        }
        
    except Exception as e:
        logger.error(f"Scorecard generation task failed: {e}")
        raise self.retry(exc=e)


@shared_task(
    name='analytics.tasks.detect_burnout_risk',
    bind=True,
    max_retries=2
)
def detect_burnout_risk(self):
    """
    Detect burnout risk for all engineers.
    """
    logger.info("Starting burnout risk detection")
    
    try:
        detector = BurnoutDetector()
        today = timezone.now().date()
        
        engineers = Engineer.objects.filter(is_active=True)
        count = 0
        high_risk_count = 0
        
        for engineer in engineers:
            try:
                assessment = detector.assess_burnout_risk(
                    engineer=engineer,
                    assessment_date=today
                )
                
                if assessment:
                    count += 1
                    if assessment.risk_level == 'high':
                        high_risk_count += 1
                        logger.warning(
                            f"HIGH BURNOUT RISK: {engineer.full_name} - "
                            f"{assessment.recommendations}"
                        )
                        
            except Exception as e:
                logger.error(f"Failed to assess burnout risk for {engineer.full_name}: {e}")
        
        logger.info(
            f"Burnout risk detection completed: {count} assessments, "
            f"{high_risk_count} high risk"
        )
        
        return {
            'status': 'success',
            'assessments_completed': count,
            'high_risk_count': high_risk_count
        }
        
    except Exception as e:
        logger.error(f"Burnout detection task failed: {e}")
        raise self.retry(exc=e)
