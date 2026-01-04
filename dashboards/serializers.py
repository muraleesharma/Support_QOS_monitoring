"""
DRF Serializers for dashboard data.
"""
from rest_framework import serializers


class OverviewSerializer(serializers.Serializer):
    """Serializer for dashboard overview."""
    timestamp = serializers.DateTimeField()
    tickets = serializers.DictField()
    sla = serializers.DictField()
    team = serializers.DictField()
    alerts = serializers.DictField()


class QOSMetricsSerializer(serializers.Serializer):
    """Serializer for QOS metrics."""
    sla_compliance = serializers.DictField()
    response_time = serializers.DictField()
    resolution_time = serializers.DictField()
    aging_tickets = serializers.ListField()


class TeamHealthSerializer(serializers.Serializer):
    """Serializer for team health metrics."""
    workload_distribution = serializers.ListField()
    burnout_risk = serializers.DictField()
    total_backlog = serializers.IntegerField()
    team_size = serializers.IntegerField()


class EngineerSnapshotSerializer(serializers.Serializer):
    """Serializer for engineer snapshot."""
    engineers = serializers.ListField()
    total_engineers = serializers.IntegerField()


class AlertsSummarySerializer(serializers.Serializer):
    """Serializer for alerts summary."""
    sla_breaches = serializers.DictField()
    sla_warnings = serializers.DictField()
    escalations = serializers.DictField()
    aging_critical_tickets = serializers.DictField()
