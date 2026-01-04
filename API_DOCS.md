# API Documentation

## Base URL
```
http://localhost:8000/api
```

## Authentication

Currently using session-based authentication. For production, consider adding:
- JWT tokens
- API keys
- OAuth 2.0

## Manager Dashboard Endpoints

### 1. Overview

**Endpoint**: `GET /dashboard/manager/overview/`

**Description**: High-level overview of QOS and team status

**Response**:
```json
{
  "timestamp": "2026-01-04T12:00:00Z",
  "tickets": {
    "open": 150,
    "closed_today": 45,
    "closed_this_week": 320
  },
  "sla": {
    "today": {
      "compliance_percent": 92.5,
      "breaches": 3,
      "total": 40
    },
    "this_week": {
      "compliance_percent": 89.2,
      "breaches": 25,
      "total": 230
    }
  },
  "team": {
    "active_engineers": 15
  },
  "alerts": {
    "active_count": 8
  }
}
```

### 2. QOS Metrics

**Endpoint**: `GET /dashboard/manager/qos/`

**Description**: Detailed Quality of Service metrics

**Response**:
```json
{
  "sla_compliance": {
    "today": {
      "compliance_percent": 92.5,
      "breaches": 3,
      "total": 40
    },
    "this_week": {
      "compliance_percent": 89.2,
      "breaches": 25,
      "total": 230
    }
  },
  "response_time": {
    "average_hours": 2.5,
    "sample_size": 180
  },
  "resolution_time": {
    "average_hours": 18.3,
    "sample_size": 150
  },
  "aging_tickets": [
    {
      "ticket_number": "12345",
      "subject": "Critical issue with payment gateway",
      "age_hours": 72.5,
      "priority": "High",
      "assignee": "John Doe"
    }
  ]
}
```

### 3. Team Health

**Endpoint**: `GET /dashboard/manager/team-health/`

**Description**: Team capacity and well-being metrics

**Response**:
```json
{
  "workload_distribution": [
    {
      "engineer": "John Doe",
      "open_tickets": 25,
      "high_priority": 8
    },
    {
      "engineer": "Jane Smith",
      "open_tickets": 18,
      "high_priority": 5
    }
  ],
  "burnout_risk": {
    "summary": {
      "high": 2,
      "medium": 5,
      "low": 8
    },
    "at_risk_engineers": [
      {
        "engineer": "John Doe",
        "risk_level": "high",
        "workload": 55,
        "recommendations": "⚠️ HIGH RISK: Immediate intervention recommended\n• Consider redistributing workload\n• Help clear backlog with team support"
      }
    ]
  },
  "total_backlog": 120,
  "team_size": 15
}
```

### 4. Engineer Snapshot

**Endpoint**: `GET /dashboard/manager/engineers/`

**Description**: Individual engineer performance snapshots

**Response**:
```json
{
  "engineers": [
    {
      "engineer": "John Doe",
      "email": "john.doe@company.com",
      "department": "Technical Support",
      "last_7_days": {
        "tickets_handled": 42,
        "tickets_resolved": 38,
        "sla_compliance": 91.5
      },
      "latest_scorecard": {
        "week": "2026-01-01",
        "performance_vs_team": "Above average (Top 25%)",
        "burnout_risk": "medium"
      }
    }
  ],
  "total_engineers": 15
}
```

### 5. Alerts Summary

**Endpoint**: `GET /dashboard/manager/alerts/`

**Description**: Active alerts, SLA risks, and escalations

**Response**:
```json
{
  "sla_breaches": {
    "count": 5,
    "alerts": [
      {
        "ticket_number": "12345",
        "subject": "Critical payment issue",
        "alert_type": "Resolution SLA",
        "time_overdue_minutes": 120,
        "engineer": "John Doe",
        "department": "Technical Support",
        "priority": "High"
      }
    ]
  },
  "sla_warnings": {
    "count": 12,
    "alerts": [
      {
        "ticket_number": "12346",
        "subject": "Login problem",
        "alert_type": "First Response SLA",
        "time_remaining_minutes": 45,
        "percent_elapsed": 85.5,
        "engineer": "Jane Smith",
        "priority": "Medium"
      }
    ]
  },
  "escalations": {
    "count": 3,
    "tickets": [
      {
        "ticket_number": "12347",
        "subject": "Data sync failure",
        "assignee": "John Doe",
        "escalation_count": 2,
        "age_hours": 48.5
      }
    ]
  },
  "aging_critical_tickets": {
    "count": 8,
    "tickets": [
      {
        "ticket_number": "12348",
        "subject": "System outage",
        "priority": "Urgent",
        "age_hours": 96.2,
        "assignee": "Jane Smith"
      }
    ]
  }
}
```

## Zoho Integration Endpoints

### OAuth Authorization

**Endpoint**: `GET /zoho/oauth/authorize/`

**Description**: Redirects to Zoho OAuth authorization page

**Response**: HTTP 302 Redirect to Zoho

### OAuth Callback

**Endpoint**: `GET /zoho/oauth/callback/?code=<auth_code>`

**Description**: Handles OAuth callback from Zoho

**Response**:
```json
{
  "status": "success",
  "message": "OAuth authentication successful. Initial sync started."
}
```

### Manual Sync

**Endpoint**: `POST /zoho/sync/`

**Description**: Trigger manual data synchronization

**Request Body**:
```
type=tickets&full=true
```

**Parameters**:
- `type`: `tickets`, `engineers`, `departments`, or `full`
- `full`: `true` for full historical sync, `false` for recent only

**Response**:
```json
{
  "status": "success",
  "message": "Sync task started: abc123-def456",
  "task_id": "abc123-def456"
}
```

## Error Responses

All endpoints return consistent error responses:

```json
{
  "error": "Error message description"
}
```

**HTTP Status Codes**:
- `200` - Success
- `400` - Bad Request
- `401` - Unauthorized
- `404` - Not Found
- `500` - Internal Server Error

## Rate Limiting

Currently no rate limiting. For production, consider:
- 100 requests/hour for anonymous users
- 1000 requests/hour for authenticated users

## Caching

Dashboard endpoints are cached for 5 minutes. To force refresh:
- Wait 5 minutes
- Or trigger dashboard update task

## Pagination

For future list endpoints, pagination will follow:

```json
{
  "count": 100,
  "next": "http://api.example.com/endpoint/?page=2",
  "previous": null,
  "results": [...]
}
```

## Filtering & Sorting

Future enhancements will support:
- `?engineer=<id>` - Filter by engineer
- `?department=<id>` - Filter by department
- `?date_from=<date>` - Filter by date range
- `?ordering=-created_at` - Sort results

## Webhooks (Future)

Planned webhook support for:
- SLA breach events
- High burnout risk detected
- Weekly scorecard generated

## Example Usage

### Python
```python
import requests

# Get overview
response = requests.get('http://localhost:8000/api/dashboard/manager/overview/')
data = response.json()
print(f"Open tickets: {data['tickets']['open']}")
```

### JavaScript
```javascript
fetch('http://localhost:8000/api/dashboard/manager/overview/')
  .then(response => response.json())
  .then(data => {
    console.log('Open tickets:', data.tickets.open);
  });
```

### cURL
```bash
curl http://localhost:8000/api/dashboard/manager/overview/
```

## Best Practices

1. **Cache responses** on client side for 1-5 minutes
2. **Handle errors gracefully** with fallback UI
3. **Use pagination** for large datasets
4. **Implement retry logic** for failed requests
5. **Monitor API usage** to detect issues early
