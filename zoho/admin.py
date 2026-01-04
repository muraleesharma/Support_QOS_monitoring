"""
Zoho app admin configuration.
"""
from django.contrib import admin
from zoho.models import ZohoOAuthToken, Department, Engineer, Ticket, TicketComment


@admin.register(ZohoOAuthToken)
class ZohoOAuthTokenAdmin(admin.ModelAdmin):
    list_display = ['id', 'token_type', 'expires_at', 'created_at']
    readonly_fields = ['access_token', 'refresh_token', 'created_at', 'updated_at']


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'zoho_id', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'zoho_id']


@admin.register(Engineer)
class EngineerAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'email', 'role', 'department', 'is_active']
    list_filter = ['is_active', 'department', 'role']
    search_fields = ['first_name', 'last_name', 'email', 'zoho_id']


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = [
        'ticket_number', 'subject', 'status', 'priority',
        'assignee', 'created_time', 'first_response_sla_breach',
        'resolution_sla_breach'
    ]
    list_filter = [
        'status', 'priority', 'first_response_sla_breach',
        'resolution_sla_breach', 'department'
    ]
    search_fields = ['ticket_number', 'subject', 'zoho_id']
    readonly_fields = ['zoho_id', 'created_at', 'updated_at', 'synced_at']


@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'commenter_email', 'created_time', 'is_public']
    list_filter = ['is_public', 'created_time']
    search_fields = ['ticket__ticket_number', 'commenter_email', 'content']
