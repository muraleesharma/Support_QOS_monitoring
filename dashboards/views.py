"""
Manager Dashboard API Views.
"""
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from dashboards.services import ManagerDashboardService
from dashboards.serializers import (
    OverviewSerializer,
    QOSMetricsSerializer,
    TeamHealthSerializer,
    EngineerSnapshotSerializer,
    AlertsSummarySerializer
)

logger = logging.getLogger(__name__)


class ManagerOverviewView(APIView):
    """
    GET /api/dashboard/manager/overview/
    
    Returns high-level overview of QOS and team status.
    """
    
    def get(self, request):
        """Get manager dashboard overview."""
        try:
            service = ManagerDashboardService()
            data = service.get_overview()
            
            serializer = OverviewSerializer(data)
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Failed to get overview: {e}")
            return Response(
                {'error': 'Failed to retrieve overview'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class QOSMetricsView(APIView):
    """
    GET /api/dashboard/manager/qos/
    
    Returns detailed QOS metrics including SLA compliance and response times.
    """
    
    def get(self, request):
        """Get QOS metrics."""
        try:
            service = ManagerDashboardService()
            data = service.get_qos_metrics()
            
            serializer = QOSMetricsSerializer(data)
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Failed to get QOS metrics: {e}")
            return Response(
                {'error': 'Failed to retrieve QOS metrics'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class TeamHealthView(APIView):
    """
    GET /api/dashboard/manager/team-health/
    
    Returns team health metrics including workload distribution and burnout risk.
    """
    
    def get(self, request):
        """Get team health metrics."""
        try:
            service = ManagerDashboardService()
            data = service.get_team_health()
            
            serializer = TeamHealthSerializer(data)
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Failed to get team health: {e}")
            return Response(
                {'error': 'Failed to retrieve team health'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class EngineerSnapshotView(APIView):
    """
    GET /api/dashboard/manager/engineers/
    
    Returns snapshot of all engineers with recent performance.
    """
    
    def get(self, request):
        """Get engineer snapshot."""
        try:
            service = ManagerDashboardService()
            data = service.get_engineer_snapshot()
            
            serializer = EngineerSnapshotSerializer(data)
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Failed to get engineer snapshot: {e}")
            return Response(
                {'error': 'Failed to retrieve engineer snapshot'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AlertsSummaryView(APIView):
    """
    GET /api/dashboard/manager/alerts/
    
    Returns summary of active alerts, SLA risks, and escalations.
    """
    
    def get(self, request):
        """Get alerts summary."""
        try:
            service = ManagerDashboardService()
            data = service.get_alerts_summary()
            
            serializer = AlertsSummarySerializer(data)
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Failed to get alerts summary: {e}")
            return Response(
                {'error': 'Failed to retrieve alerts summary'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
