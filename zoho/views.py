"""
Zoho Desk API views.
"""
import logging
from django.http import JsonResponse, HttpResponseRedirect
from django.views import View
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from zoho.models import Ticket, Engineer, Department
from zoho.services.zoho_client import ZohoDeskClient
from zoho.tasks import sync_zoho_tickets, full_zoho_sync

logger = logging.getLogger(__name__)


class ZohoOAuthView(View):
    """
    Handle Zoho OAuth flow.
    """
    
    def get(self, request):
        """Redirect to Zoho authorization page."""
        client = ZohoDeskClient()
        auth_url = client.get_authorization_url(state='zoho_auth')
        return HttpResponseRedirect(auth_url)


class ZohoOAuthCallbackView(View):
    """
    Handle OAuth callback from Zoho.
    """
    
    def get(self, request):
        """Process OAuth callback and exchange code for token."""
        code = request.GET.get('code')
        error = request.GET.get('error')
        
        if error:
            logger.error(f"OAuth error: {error}")
            return JsonResponse({
                'status': 'error',
                'message': f'OAuth error: {error}'
            }, status=400)
        
        if not code:
            return JsonResponse({
                'status': 'error',
                'message': 'No authorization code provided'
            }, status=400)
        
        try:
            client = ZohoDeskClient()
            token_data = client.exchange_code_for_token(code)
            
            # Trigger initial sync
            full_zoho_sync.delay()
            
            return JsonResponse({
                'status': 'success',
                'message': 'OAuth authentication successful. Initial sync started.',
            })
            
        except Exception as e:
            logger.error(f"OAuth callback failed: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)


class SyncControlView(View):
    """
    Manual sync triggers for admin/testing.
    """
    
    def post(self, request):
        """Trigger manual sync."""
        sync_type = request.POST.get('type', 'tickets')
        full = request.POST.get('full', 'false').lower() == 'true'
        
        if sync_type == 'full':
            task = full_zoho_sync.delay()
        elif sync_type == 'tickets':
            task = sync_zoho_tickets.delay(full_sync=full)
        else:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid sync type'
            }, status=400)
        
        return JsonResponse({
            'status': 'success',
            'message': f'Sync task started: {task.id}',
            'task_id': task.id
        })
