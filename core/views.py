"""Root API View."""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.reverse import reverse

from django.shortcuts import render
from django.views import View

class DashboardHomeView(View):
    """
    Renders the beautiful glassmorphism dashboard home page.
    """
    def get(self, request):
        return render(request, 'index.html')

class APIRootView(APIView):
    """
    Landing page for the Zoho QOS Platform API.
    Provides links to main dashboard and documentation areas.
    """
    def get(self, request, format=None):
        return Response({
            'name': 'Zoho QOS Platform API',
            'version': '1.0.0',
            'status': 'Online',
            'endpoints': {
                'manager_dashboard': reverse('dashboards:manager_overview', request=request),
                'zoho_oauth': reverse('zoho:authorize', request=request),
                'admin_panel': request.build_absolute_uri('/admin/'),
            },
            'documentation': 'See API_DOCS.md in the project root for full endpoint details.'
        })
