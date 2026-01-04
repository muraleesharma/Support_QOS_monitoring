"""
Zoho Desk Models
Stores tickets, engineers, departments, and OAuth tokens.
"""
from django.db import models
from django.utils import timezone


class ZohoOAuthToken(models.Model):
    """
    Stores Zoho OAuth tokens with automatic refresh capability.
    """
    access_token = models.TextField()
    refresh_token = models.TextField()
    token_type = models.CharField(max_length=50, default='Bearer')
    expires_at = models.DateTimeField()
    scope = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'zoho_oauth_tokens'
        verbose_name = 'Zoho OAuth Token'
        verbose_name_plural = 'Zoho OAuth Tokens'
    
    def is_expired(self):
        """Check if the access token is expired."""
        return timezone.now() >= self.expires_at
    
    def __str__(self):
        return f"Token (expires: {self.expires_at})"


class Department(models.Model):
    """
    Zoho Desk Department.
    """
    zoho_id = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'departments'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Engineer(models.Model):
    """
    Support Engineer from Zoho Desk.
    """
    zoho_id = models.CharField(max_length=100, unique=True, db_index=True)
    email = models.EmailField(unique=True, db_index=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    role = models.CharField(max_length=100, blank=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='engineers'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'engineers'
        ordering = ['first_name', 'last_name']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['zoho_id']),
        ]
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def __str__(self):
        return self.full_name


class Ticket(models.Model):
    """
    Zoho Desk Ticket with SLA tracking.
    """
    STATUS_CHOICES = [
        ('Open', 'Open'),
        ('On Hold', 'On Hold'),
        ('Escalated', 'Escalated'),
        ('Closed', 'Closed'),
    ]
    
    PRIORITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Urgent', 'Urgent'),
    ]
    
    zoho_id = models.CharField(max_length=100, unique=True, db_index=True)
    ticket_number = models.CharField(max_length=50, unique=True, db_index=True)
    subject = models.TextField()
    description = models.TextField(blank=True)
    
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, db_index=True)
    priority = models.CharField(max_length=50, choices=PRIORITY_CHOICES, db_index=True)
    
    assignee = models.ForeignKey(
        Engineer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tickets'
    )
    
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets'
    )
    
    # Timestamps
    created_time = models.DateTimeField(db_index=True)
    modified_time = models.DateTimeField()
    closed_time = models.DateTimeField(null=True, blank=True)
    
    # SLA Fields
    first_response_time = models.DateTimeField(null=True, blank=True)
    first_response_sla_breach = models.BooleanField(default=False)
    first_response_sla_due = models.DateTimeField(null=True, blank=True)
    
    resolution_sla_breach = models.BooleanField(default=False)
    resolution_sla_due = models.DateTimeField(null=True, blank=True)
    
    # Metrics
    reopen_count = models.IntegerField(default=0)
    escalation_count = models.IntegerField(default=0)
    
    # Metadata
    channel = models.CharField(max_length=50, blank=True)
    contact_email = models.EmailField(blank=True)
    
    # Local tracking
    synced_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tickets'
        ordering = ['-created_time']
        indexes = [
            models.Index(fields=['zoho_id']),
            models.Index(fields=['ticket_number']),
            models.Index(fields=['status']),
            models.Index(fields=['priority']),
            models.Index(fields=['created_time']),
            models.Index(fields=['assignee', 'status']),
            models.Index(fields=['first_response_sla_breach']),
            models.Index(fields=['resolution_sla_breach']),
        ]
    
    @property
    def is_open(self):
        return self.status != 'Closed'
    
    @property
    def age_hours(self):
        """Calculate ticket age in hours."""
        if self.closed_time:
            delta = self.closed_time - self.created_time
        else:
            delta = timezone.now() - self.created_time
        return delta.total_seconds() / 3600
    
    @property
    def resolution_time_hours(self):
        """Calculate resolution time in hours."""
        if self.closed_time:
            delta = self.closed_time - self.created_time
            return delta.total_seconds() / 3600
        return None
    
    def __str__(self):
        return f"{self.ticket_number} - {self.subject[:50]}"


class TicketComment(models.Model):
    """
    Comments/responses on tickets for tracking first response time.
    """
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name='comments'
    )
    zoho_id = models.CharField(max_length=100, unique=True, db_index=True)
    content = models.TextField()
    commenter_email = models.EmailField()
    is_public = models.BooleanField(default=True)
    created_time = models.DateTimeField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ticket_comments'
        ordering = ['created_time']
        indexes = [
            models.Index(fields=['ticket', 'created_time']),
        ]
    
    def __str__(self):
        return f"Comment on {self.ticket.ticket_number}"
