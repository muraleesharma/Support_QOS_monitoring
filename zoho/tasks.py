"""
Celery tasks for Zoho Desk synchronization.
"""
import logging
from celery import shared_task

from zoho.services.sync_service import ZohoSyncService

logger = logging.getLogger(__name__)


@shared_task(
    name='zoho.tasks.sync_zoho_tickets',
    bind=True,
    max_retries=3,
    default_retry_delay=300  # 5 minutes
)
def sync_zoho_tickets(self, full_sync=False):
    """
    Celery task to sync tickets from Zoho Desk.
    
    Args:
        full_sync: If True, perform full historical sync
    """
    logger.info(f"Starting Zoho ticket sync task (full_sync={full_sync})")
    
    try:
        sync_service = ZohoSyncService()
        count = sync_service.sync_tickets(full_sync=full_sync)
        
        logger.info(f"Ticket sync task completed: {count} tickets synced")
        return {
            'status': 'success',
            'tickets_synced': count
        }
        
    except Exception as e:
        logger.error(f"Ticket sync task failed: {e}")
        # Retry the task
        raise self.retry(exc=e)


@shared_task(
    name='zoho.tasks.sync_zoho_engineers',
    bind=True,
    max_retries=3,
    default_retry_delay=300
)
def sync_zoho_engineers(self):
    """
    Celery task to sync engineers from Zoho Desk.
    """
    logger.info("Starting Zoho engineer sync task")
    
    try:
        sync_service = ZohoSyncService()
        count = sync_service.sync_engineers()
        
        logger.info(f"Engineer sync task completed: {count} engineers synced")
        return {
            'status': 'success',
            'engineers_synced': count
        }
        
    except Exception as e:
        logger.error(f"Engineer sync task failed: {e}")
        raise self.retry(exc=e)


@shared_task(
    name='zoho.tasks.sync_zoho_departments',
    bind=True,
    max_retries=3,
    default_retry_delay=300
)
def sync_zoho_departments(self):
    """
    Celery task to sync departments from Zoho Desk.
    """
    logger.info("Starting Zoho department sync task")
    
    try:
        sync_service = ZohoSyncService()
        count = sync_service.sync_departments()
        
        logger.info(f"Department sync task completed: {count} departments synced")
        return {
            'status': 'success',
            'departments_synced': count
        }
        
    except Exception as e:
        logger.error(f"Department sync task failed: {e}")
        raise self.retry(exc=e)


@shared_task(
    name='zoho.tasks.full_zoho_sync',
    bind=True,
    max_retries=2,
    default_retry_delay=600  # 10 minutes
)
def full_zoho_sync(self):
    """
    Celery task to perform full Zoho Desk sync.
    """
    logger.info("Starting full Zoho sync task")
    
    try:
        sync_service = ZohoSyncService()
        results = sync_service.full_sync()
        
        logger.info(f"Full sync task completed: {results}")
        return {
            'status': 'success',
            'results': results
        }
        
    except Exception as e:
        logger.error(f"Full sync task failed: {e}")
        raise self.retry(exc=e)
