"""
Zoho data synchronization service.
Handles syncing tickets, engineers, and departments from Zoho Desk.
"""
import logging
from datetime import datetime
from typing import List, Dict, Any
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from zoho.models import Ticket, Engineer, Department, TicketComment
from zoho.services.zoho_client import ZohoDeskClient

logger = logging.getLogger(__name__)


class ZohoSyncService:
    """
    Service for synchronizing Zoho Desk data to local database.
    """
    
    def __init__(self):
        self.client = ZohoDeskClient()
    
    def sync_departments(self) -> int:
        """
        Sync departments from Zoho Desk.
        
        Returns:
            Number of departments synced
        """
        logger.info("Starting department sync...")
        
        try:
            departments_data = self.client.get_departments()
            count = 0
            
            for dept_data in departments_data:
                Department.objects.update_or_create(
                    zoho_id=dept_data['id'],
                    defaults={
                        'name': dept_data.get('name', ''),
                        'description': dept_data.get('description', ''),
                        'is_active': dept_data.get('isActive', True),
                    }
                )
                count += 1
            
            logger.info(f"Synced {count} departments")
            return count
            
        except Exception as e:
            logger.error(f"Department sync failed: {e}")
            raise
    
    def sync_engineers(self) -> int:
        """
        Sync engineers/agents from Zoho Desk.
        
        Returns:
            Number of engineers synced
        """
        logger.info("Starting engineer sync...")
        
        try:
            all_agents = []
            from_index = 0
            limit = 100
            
            # Paginate through all agents
            while True:
                response = self.client.get_agents(from_index=from_index, limit=limit)
                agents = response.get('data', [])
                
                if not agents:
                    break
                
                all_agents.extend(agents)
                
                if len(agents) < limit:
                    break
                
                from_index += limit
            
            count = 0
            for agent_data in all_agents:
                # Get department if exists
                department = None
                if agent_data.get('departmentId'):
                    department = Department.objects.filter(
                        zoho_id=agent_data['departmentId']
                    ).first()
                
                Engineer.objects.update_or_create(
                    zoho_id=agent_data['id'],
                    defaults={
                        'email': agent_data.get('emailId', ''),
                        'first_name': agent_data.get('firstName', ''),
                        'last_name': agent_data.get('lastName', ''),
                        'role': agent_data.get('role', {}).get('name', ''),
                        'department': department,
                        'is_active': agent_data.get('isActive', True),
                    }
                )
                count += 1
            
            logger.info(f"Synced {count} engineers")
            return count
            
        except Exception as e:
            logger.error(f"Engineer sync failed: {e}")
            raise
    
    def sync_tickets(self, status: str = None, full_sync: bool = False) -> int:
        """
        Sync tickets from Zoho Desk.
        
        Args:
            status: Optional status filter
            full_sync: If True, fetch all historical tickets
            
        Returns:
            Number of tickets synced
        """
        logger.info(f"Starting ticket sync (full_sync={full_sync}, status={status})...")
        
        try:
            if full_sync:
                tickets_data = self.client.fetch_all_tickets(status=status)
            else:
                # Fetch recent tickets (last 1000)
                response = self.client.get_tickets(from_index=0, limit=100, status=status)
                tickets_data = response.get('data', [])
            
            count = 0
            for ticket_data in tickets_data:
                self._sync_ticket(ticket_data)
                count += 1
            
            logger.info(f"Synced {count} tickets")
            return count
            
        except Exception as e:
            logger.error(f"Ticket sync failed: {e}")
            raise
    
    def _sync_ticket(self, ticket_data: Dict[str, Any]) -> Ticket:
        """
        Sync a single ticket to database.
        
        Args:
            ticket_data: Ticket data from Zoho API
            
        Returns:
            Ticket instance
        """
        # Get assignee if exists
        assignee = None
        if ticket_data.get('assigneeId'):
            assignee = Engineer.objects.filter(
                zoho_id=ticket_data['assigneeId']
            ).first()
        
        # Get department if exists
        department = None
        if ticket_data.get('departmentId'):
            department = Department.objects.filter(
                zoho_id=ticket_data['departmentId']
            ).first()
        
        # Parse timestamps
        created_time = self._parse_zoho_datetime(ticket_data.get('createdTime'))
        modified_time = self._parse_zoho_datetime(ticket_data.get('modifiedTime'))
        closed_time = self._parse_zoho_datetime(ticket_data.get('closedTime'))
        
        # SLA fields
        first_response_sla_due = self._parse_zoho_datetime(
            ticket_data.get('responseDueDate')
        )
        resolution_sla_due = self._parse_zoho_datetime(
            ticket_data.get('dueDate')
        )
        
        ticket, created = Ticket.objects.update_or_create(
            zoho_id=ticket_data['id'],
            defaults={
                'ticket_number': ticket_data.get('ticketNumber', ''),
                'subject': ticket_data.get('subject', ''),
                'description': ticket_data.get('description', ''),
                'status': ticket_data.get('status', 'Open'),
                'priority': ticket_data.get('priority', 'Medium'),
                'assignee': assignee,
                'department': department,
                'created_time': created_time,
                'modified_time': modified_time,
                'closed_time': closed_time,
                'first_response_sla_due': first_response_sla_due,
                'resolution_sla_due': resolution_sla_due,
                'first_response_sla_breach': ticket_data.get('isResponseOverdue', False),
                'resolution_sla_breach': ticket_data.get('isOverDue', False),
                'channel': ticket_data.get('channel', ''),
                'contact_email': ticket_data.get('email', ''),
            }
        )
        
        # Sync comments for first response time tracking
        if created or not ticket.first_response_time:
            self._sync_ticket_comments(ticket)
        
        return ticket
    
    def _sync_ticket_comments(self, ticket: Ticket):
        """
        Sync comments for a ticket and calculate first response time.
        
        Args:
            ticket: Ticket instance
        """
        try:
            comments_data = self.client.get_ticket_comments(ticket.zoho_id)
            
            for comment_data in comments_data:
                TicketComment.objects.update_or_create(
                    zoho_id=comment_data['id'],
                    defaults={
                        'ticket': ticket,
                        'content': comment_data.get('content', ''),
                        'commenter_email': comment_data.get('commenterEmail', ''),
                        'is_public': comment_data.get('isPublic', True),
                        'created_time': self._parse_zoho_datetime(
                            comment_data.get('createdTime')
                        ),
                    }
                )
            
            # Calculate first response time
            if not ticket.first_response_time:
                first_agent_comment = TicketComment.objects.filter(
                    ticket=ticket,
                    commenter_email__in=Engineer.objects.values_list('email', flat=True)
                ).order_by('created_time').first()
                
                if first_agent_comment:
                    ticket.first_response_time = first_agent_comment.created_time
                    ticket.save(update_fields=['first_response_time'])
                    
        except Exception as e:
            logger.warning(f"Failed to sync comments for ticket {ticket.ticket_number}: {e}")
    
    def _parse_zoho_datetime(self, dt_string: str) -> datetime:
        """
        Parse Zoho datetime string to Django datetime.
        
        Args:
            dt_string: Datetime string from Zoho
            
        Returns:
            Parsed datetime or None
        """
        if not dt_string:
            return None
        
        try:
            # Zoho typically returns ISO format
            dt = parse_datetime(dt_string)
            if dt and timezone.is_naive(dt):
                dt = timezone.make_aware(dt)
            return dt
        except Exception as e:
            logger.warning(f"Failed to parse datetime '{dt_string}': {e}")
            return None
    
    def full_sync(self) -> Dict[str, int]:
        """
        Perform a full sync of all data from Zoho Desk.
        
        Returns:
            Dictionary with sync counts
        """
        logger.info("Starting full Zoho Desk sync...")
        
        results = {
            'departments': 0,
            'engineers': 0,
            'tickets': 0,
        }
        
        try:
            # Sync in order: departments -> engineers -> tickets
            results['departments'] = self.sync_departments()
            results['engineers'] = self.sync_engineers()
            results['tickets'] = self.sync_tickets(full_sync=True)
            
            logger.info(f"Full sync completed: {results}")
            return results
            
        except Exception as e:
            logger.error(f"Full sync failed: {e}")
            raise
