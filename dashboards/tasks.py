"""
Celery tasks for dashboard updates.
"""
import logging
from celery import shared_task
from django.core.cache import cache

from dashboards.services import ManagerDashboardService

logger = logging.getLogger(__name__)


@shared_task(
    name='dashboards.tasks.update_manager_dashboards',
    bind=True,
    max_retries=2
)
def update_manager_dashboards(self):
    """
    Pre-compute and cache manager dashboard data.
    """
    logger.info("Starting manager dashboard update task")
    
    try:
        service = ManagerDashboardService()
        
        # Clear existing cache
        cache_keys = [
            'dashboard_overview',
            'dashboard_qos',
            'dashboard_team_health',
            'dashboard_engineer_snapshot',
            'dashboard_alerts'
        ]
        
        for key in cache_keys:
            cache.delete(key)
        
        # Pre-compute all dashboard data
        service.get_overview()
        service.get_qos_metrics()
        service.get_team_health()
        service.get_engineer_snapshot()
        service.get_alerts_summary()
        
        logger.info("Manager dashboard update completed")
        return {
            'status': 'success',
            'message': 'All dashboard data updated'
        }
        
    except Exception as e:
        logger.error(f"Dashboard update task failed: {e}")
        raise self.retry(exc=e)
