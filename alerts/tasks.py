"""
Celery tasks for SLA monitoring and alerting.
"""
import logging
from celery import shared_task

from alerts.services import SLAMonitor

logger = logging.getLogger(__name__)


@shared_task(
    name='alerts.tasks.monitor_sla_breaches',
    bind=True,
    max_retries=3,
    default_retry_delay=60
)
def monitor_sla_breaches(self):
    """
    Monitor SLA breaches and send alerts.
    """
    logger.info("Starting SLA breach monitoring task")
    
    try:
        monitor = SLAMonitor()
        results = monitor.monitor_sla_breaches()
        
        logger.info(
            f"SLA monitoring completed: {results['warnings']} warnings, "
            f"{results['breaches']} breaches"
        )
        
        return {
            'status': 'success',
            'warnings_created': results['warnings'],
            'breaches_created': results['breaches']
        }
        
    except Exception as e:
        logger.error(f"SLA monitoring task failed: {e}")
        raise self.retry(exc=e)
