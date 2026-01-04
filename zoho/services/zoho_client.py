"""
Zoho Desk API Client with OAuth 2.0 and automatic token refresh.
Implements exponential backoff retry logic for resilience.
"""
import time
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

import requests
from django.conf import settings
from django.utils import timezone

from zoho.models import ZohoOAuthToken

logger = logging.getLogger(__name__)


class ZohoAPIError(Exception):
    """Custom exception for Zoho API errors."""
    pass


class ZohoRateLimitError(ZohoAPIError):
    """Raised when rate limit is hit."""
    pass


class ZohoDeskClient:
    """
    Enterprise-grade Zoho Desk API client with:
    - OAuth 2.0 authentication
    - Automatic token refresh
    - Exponential backoff retry logic
    - Pagination support
    - Comprehensive error handling
    """
    
    def __init__(self):
        self.client_id = settings.ZOHO_CLIENT_ID
        self.client_secret = settings.ZOHO_CLIENT_SECRET
        self.redirect_uri = settings.ZOHO_REDIRECT_URI
        self.org_id = settings.ZOHO_ORG_ID
        self.auth_base_url = settings.ZOHO_AUTH_BASE_URL
        self.desk_base_url = settings.ZOHO_DESK_BASE_URL
        
        self.max_retries = 5
        self.base_delay = 1  # seconds
        self.max_delay = 60  # seconds
    
    def get_authorization_url(self, state: str = None) -> str:
        """
        Generate OAuth authorization URL.
        
        Args:
            state: Optional state parameter for CSRF protection
            
        Returns:
            Authorization URL string
        """
        params = {
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'response_type': 'code',
            'scope': 'Desk.tickets.READ,Desk.contacts.READ,Desk.agents.READ',
            'access_type': 'offline',
        }
        
        if state:
            params['state'] = state
        
        url = f"{self.auth_base_url}/oauth/v2/auth"
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        
        return f"{url}?{query_string}"
    
    def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token.
        
        Args:
            code: Authorization code from OAuth callback
            
        Returns:
            Token data dictionary
            
        Raises:
            ZohoAPIError: If token exchange fails
        """
        url = f"{self.auth_base_url}/oauth/v2/token"
        
        data = {
            'grant_type': 'authorization_code',
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'redirect_uri': self.redirect_uri,
            'code': code,
        }
        
        try:
            response = requests.post(url, data=data, timeout=30)
            response.raise_for_status()
            token_data = response.json()
            
            # Store token in database
            self._store_token(token_data)
            
            logger.info("Successfully exchanged code for access token")
            return token_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to exchange code for token: {e}")
            raise ZohoAPIError(f"Token exchange failed: {e}")
    
    def refresh_access_token(self, refresh_token: str = None) -> Dict[str, Any]:
        """
        Refresh the access token using refresh token.
        
        Args:
            refresh_token: Optional refresh token (uses stored if not provided)
            
        Returns:
            New token data dictionary
            
        Raises:
            ZohoAPIError: If token refresh fails
        """
        if not refresh_token:
            token_obj = self._get_stored_token()
            if not token_obj:
                raise ZohoAPIError("No stored refresh token found")
            refresh_token = token_obj.refresh_token
        
        url = f"{self.auth_base_url}/oauth/v2/token"
        
        data = {
            'grant_type': 'refresh_token',
            'client_id': self.client_id,
            'client_secret': self.client_secret,
            'refresh_token': refresh_token,
        }
        
        try:
            response = requests.post(url, data=data, timeout=30)
            response.raise_for_status()
            token_data = response.json()
            
            # Update stored token
            self._store_token(token_data, refresh_token)
            
            logger.info("Successfully refreshed access token")
            return token_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to refresh token: {e}")
            raise ZohoAPIError(f"Token refresh failed: {e}")
    
    def _get_stored_token(self) -> Optional[ZohoOAuthToken]:
        """Get the most recent stored token."""
        return ZohoOAuthToken.objects.order_by('-created_at').first()
    
    def _store_token(self, token_data: Dict[str, Any], refresh_token: str = None):
        """
        Store or update OAuth token in database.
        
        Args:
            token_data: Token response from Zoho
            refresh_token: Refresh token (if not in token_data)
        """
        expires_in = token_data.get('expires_in', 3600)
        expires_at = timezone.now() + timedelta(seconds=expires_in)
        
        # Use provided refresh_token or get from token_data
        refresh = refresh_token or token_data.get('refresh_token')
        
        ZohoOAuthToken.objects.create(
            access_token=token_data['access_token'],
            refresh_token=refresh,
            token_type=token_data.get('token_type', 'Bearer'),
            expires_at=expires_at,
            scope=token_data.get('scope', ''),
        )
        
        logger.info(f"Stored new token (expires at {expires_at})")
    
    def _get_valid_access_token(self) -> str:
        """
        Get a valid access token, refreshing if necessary.
        
        Returns:
            Valid access token string
            
        Raises:
            ZohoAPIError: If no token available or refresh fails
        """
        token_obj = self._get_stored_token()
        
        if not token_obj:
            raise ZohoAPIError("No OAuth token found. Please authenticate first.")
        
        # Check if token is expired or about to expire (5 min buffer)
        if token_obj.expires_at <= timezone.now() + timedelta(minutes=5):
            logger.info("Access token expired or expiring soon, refreshing...")
            self.refresh_access_token(token_obj.refresh_token)
            token_obj = self._get_stored_token()
        
        return token_obj.access_token
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Dict[str, Any] = None,
        data: Dict[str, Any] = None,
        retry_count: int = 0
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Zoho Desk API with retry logic.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            params: Query parameters
            data: Request body data
            retry_count: Current retry attempt
            
        Returns:
            Response JSON data
            
        Raises:
            ZohoAPIError: If request fails after retries
            ZohoRateLimitError: If rate limit is hit
        """
        access_token = self._get_valid_access_token()
        
        url = f"{self.desk_base_url}/{endpoint}"
        
        headers = {
            'Authorization': f'Zoho-oauthtoken {access_token}',
            'orgId': self.org_id,
            'Content-Type': 'application/json',
        }
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=data,
                timeout=30
            )
            
            # Handle rate limiting
            if response.status_code == 429:
                if retry_count >= self.max_retries:
                    raise ZohoRateLimitError("Rate limit exceeded, max retries reached")
                
                # Exponential backoff
                delay = min(self.base_delay * (2 ** retry_count), self.max_delay)
                logger.warning(f"Rate limited, retrying in {delay}s (attempt {retry_count + 1})")
                time.sleep(delay)
                
                return self._make_request(method, endpoint, params, data, retry_count + 1)
            
            # Handle server errors with retry
            if response.status_code in [500, 502, 503, 504]:
                if retry_count >= self.max_retries:
                    raise ZohoAPIError(f"Server error {response.status_code}, max retries reached")
                
                delay = min(self.base_delay * (2 ** retry_count), self.max_delay)
                logger.warning(f"Server error {response.status_code}, retrying in {delay}s")
                time.sleep(delay)
                
                return self._make_request(method, endpoint, params, data, retry_count + 1)
            
            # Raise for other HTTP errors
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {method} {endpoint} - {e}")
            raise ZohoAPIError(f"Request failed: {e}")
    
    def get_tickets(
        self,
        from_index: int = 0,
        limit: int = 100,
        status: str = None,
        sort_by: str = 'createdTime'
    ) -> Dict[str, Any]:
        """
        Fetch tickets with pagination.
        
        Args:
            from_index: Starting index for pagination
            limit: Number of records to fetch (max 100)
            status: Filter by status
            sort_by: Sort field
            
        Returns:
            Tickets data dictionary
        """
        params = {
            'from': from_index,
            'limit': min(limit, 100),
            'sortBy': sort_by,
        }
        
        if status:
            params['status'] = status
        
        logger.info(f"Fetching tickets from index {from_index}, limit {limit}")
        return self._make_request('GET', 'tickets', params=params)
    
    def get_ticket(self, ticket_id: str) -> Dict[str, Any]:
        """
        Fetch a single ticket by ID.
        
        Args:
            ticket_id: Zoho ticket ID
            
        Returns:
            Ticket data dictionary
        """
        return self._make_request('GET', f'tickets/{ticket_id}')
    
    def get_ticket_comments(self, ticket_id: str) -> List[Dict[str, Any]]:
        """
        Fetch comments for a ticket.
        
        Args:
            ticket_id: Zoho ticket ID
            
        Returns:
            List of comment dictionaries
        """
        response = self._make_request('GET', f'tickets/{ticket_id}/comments')
        return response.get('data', [])
    
    def get_agents(self, from_index: int = 0, limit: int = 100) -> Dict[str, Any]:
        """
        Fetch support agents/engineers.
        
        Args:
            from_index: Starting index for pagination
            limit: Number of records to fetch
            
        Returns:
            Agents data dictionary
        """
        params = {
            'from': from_index,
            'limit': min(limit, 100),
        }
        
        logger.info(f"Fetching agents from index {from_index}")
        return self._make_request('GET', 'agents', params=params)
    
    def get_departments(self) -> List[Dict[str, Any]]:
        """
        Fetch all departments.
        
        Returns:
            List of department dictionaries
        """
        response = self._make_request('GET', 'departments')
        return response.get('data', [])
    
    def fetch_all_tickets(self, status: str = None) -> List[Dict[str, Any]]:
        """
        Fetch all tickets with automatic pagination.
        
        Args:
            status: Optional status filter
            
        Returns:
            List of all ticket dictionaries
        """
        all_tickets = []
        from_index = 0
        limit = 100
        
        while True:
            response = self.get_tickets(
                from_index=from_index,
                limit=limit,
                status=status
            )
            
            tickets = response.get('data', [])
            if not tickets:
                break
            
            all_tickets.extend(tickets)
            
            # Check if there are more records
            if len(tickets) < limit:
                break
            
            from_index += limit
            
            # Small delay to avoid rate limiting
            time.sleep(0.5)
        
        logger.info(f"Fetched total of {len(all_tickets)} tickets")
        return all_tickets
