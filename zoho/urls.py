"""
Zoho app URL configuration.
"""
from django.urls import path
from zoho.views import ZohoOAuthView, ZohoOAuthCallbackView, SyncControlView

app_name = 'zoho'

urlpatterns = [
    path('oauth/authorize/', ZohoOAuthView.as_view(), name='oauth_authorize'),
    path('oauth/callback/', ZohoOAuthCallbackView.as_view(), name='oauth_callback'),
    path('sync/', SyncControlView.as_view(), name='sync'),
]
