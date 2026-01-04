# Zoho Desk QOS + Engineer Intelligence + Manager Dashboards

**Enterprise-grade Django backend platform for Support Operations Intelligence**

[![Django](https://img.shields.io/badge/Django-4.2+-green.svg)](https://www.djangoproject.com/)
[![DRF](https://img.shields.io/badge/DRF-3.14+-blue.svg)](https://www.django-rest-framework.org/)
[![Celery](https://img.shields.io/badge/Celery-5.3+-red.svg)](https://docs.celeryproject.org/)
[![Redis](https://img.shields.io/badge/Redis-5.0+-red.svg)](https://redis.io/)

## 🎯 Overview

A production-ready Django backend that integrates with Zoho Desk API to:

- ✅ **Improve Customer Quality of Service (QOS)**
- ✅ **Monitor Tech Support Engineer Performance Fairly**
- ✅ **Detect SLA Risks & Breaches Proactively**
- ✅ **Generate Weekly Engineer Scorecards**
- ✅ **Detect Burnout Risks Ethically**
- ✅ **Provide Team vs Individual Benchmarks**
- ✅ **Power Manager Dashboards with Actionable Insights**
- ✅ **Scale Using Celery + Redis**

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Manager Dashboards                       │
│          (React / BI Tools / Custom Frontends)              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    REST API Layer (DRF)                      │
│  /api/dashboard/manager/{overview,qos,team-health,...}      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Business Logic Layer                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Analytics  │  │    Alerts    │  │  Dashboards  │      │
│  │   Services   │  │   Services   │  │   Services   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Celery Task Queue                         │
│  • Ticket Sync (15 min)    • SLA Monitoring (5 min)         │
│  • Metrics Calc (hourly)   • Scorecards (weekly)            │
│  • Burnout Detection       • Dashboard Updates              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Redis (Cache + Message Broker)                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  PostgreSQL Database                         │
│  Tickets | Engineers | Metrics | Scorecards | Alerts        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Zoho Desk API                             │
│         (OAuth 2.0 + Exponential Backoff)                    │
└─────────────────────────────────────────────────────────────┘
```

## 📦 Features

### 🔐 Zoho Desk Integration
- **OAuth 2.0** authentication with automatic token refresh
- **Exponential backoff** retry logic for rate limits (429) and server errors (500-504)
- **Full pagination** support for historical data sync
- **Secure token storage** in database

### 📊 Engineer Performance Intelligence
- **Objective metrics**: Response time, MTTR, SLA compliance, reopen rate
- **Load tracking**: Tickets assigned vs resolved, backlog size, priority distribution
- **Quality indicators**: Escalation frequency, ticket aging
- **Team benchmarks**: Fair, load-adjusted comparisons
- **Weekly scorecards**: Automated generation with trend analysis

### 🚨 SLA Monitoring & Alerts
- **Proactive warnings**: Alert at 80% and 95% of SLA time
- **Breach detection**: Real-time monitoring of first response and resolution SLAs
- **Email notifications**: Configurable alert recipients
- **No duplicate alerts**: Smart deduplication logic

### 🔥 Ethical Burnout Detection
- **Multi-signal analysis**: Workload, MTTR trends, backlog, SLA pressure
- **Risk levels**: Low, Medium, High with actionable recommendations
- **No surveillance**: Focus on workload patterns, not personal activity
- **Privacy-first**: Aggregated, non-invasive metrics

### 📈 Manager Dashboards
Five comprehensive API endpoints:

1. **Overview** (`/api/dashboard/manager/overview/`)
   - Total tickets (open/closed)
   - SLA compliance %
   - Active engineers
   - Alert count

2. **QOS Metrics** (`/api/dashboard/manager/qos/`)
   - SLA compliance trends
   - Avg response/resolution times
   - Aging tickets

3. **Team Health** (`/api/dashboard/manager/team-health/`)
   - Workload distribution
   - Burnout risk summary
   - Backlog concentration

4. **Engineer Snapshot** (`/api/dashboard/manager/engineers/`)
   - Individual performance (last 7 days)
   - Latest scorecards
   - Performance vs team

5. **Alerts Summary** (`/api/dashboard/manager/alerts/`)
   - Active SLA breaches
   - SLA warnings
   - Escalation hotspots
   - Critical aging tickets

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL 13+
- Redis 5.0+
- Zoho Desk account with API access

### Installation

1. **Clone and setup**
```bash
cd zoho_qos_platform
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your credentials
```

3. **Setup database**
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

4. **Start services**

Terminal 1 - Django:
```bash
python manage.py runserver
```

Terminal 2 - Celery Worker:
```bash
celery -A core worker -l info
```

Terminal 3 - Celery Beat (Scheduler):
```bash
celery -A core beat -l info
```

Terminal 4 - Redis:
```bash
redis-server
```

### Initial Setup

1. **Authenticate with Zoho**
   - Visit: `http://localhost:8000/api/zoho/oauth/authorize/`
   - Complete OAuth flow
   - Initial sync will start automatically

2. **Trigger manual sync (optional)**
```bash
curl -X POST http://localhost:8000/api/zoho/sync/ \
  -d "type=full&full=true"
```

3. **Access manager dashboard**
```bash
curl http://localhost:8000/api/dashboard/manager/overview/
```

## 📋 API Endpoints

### Zoho Integration
- `GET /api/zoho/oauth/authorize/` - Start OAuth flow
- `GET /api/zoho/oauth/callback/` - OAuth callback
- `POST /api/zoho/sync/` - Manual sync trigger

### Manager Dashboards
- `GET /api/dashboard/manager/overview/` - High-level overview
- `GET /api/dashboard/manager/qos/` - QOS metrics
- `GET /api/dashboard/manager/team-health/` - Team health
- `GET /api/dashboard/manager/engineers/` - Engineer snapshots
- `GET /api/dashboard/manager/alerts/` - Alerts summary

### Admin Panel
- `GET /admin/` - Django admin interface

## ⚙️ Configuration

### Environment Variables

See `.env.example` for all configuration options.

Key settings:
- `ZOHO_CLIENT_ID`, `ZOHO_CLIENT_SECRET` - Zoho API credentials
- `SLA_WARNING_THRESHOLD_PERCENT` - Warning threshold (default: 80%)
- `SLA_CRITICAL_THRESHOLD_PERCENT` - Critical threshold (default: 95%)
- `BURNOUT_HIGH_WORKLOAD_THRESHOLD` - Workload threshold (default: 50 tickets)

### Celery Beat Schedule

Configured in `core/settings.py`:
- **Ticket sync**: Every 15 minutes
- **SLA monitoring**: Every 5 minutes
- **Metrics calculation**: Hourly
- **Weekly scorecards**: Monday 6 AM
- **Burnout detection**: Daily 8 AM
- **Dashboard updates**: Every 30 minutes

## 🧪 Testing

```bash
# Run tests
python manage.py test

# Check migrations
python manage.py makemigrations --check --dry-run

# Validate models
python manage.py check
```

## 📊 Database Schema

### Core Models
- `Ticket` - Zoho tickets with SLA tracking
- `Engineer` - Support engineers
- `Department` - Organizational units
- `TicketComment` - For first response time calculation

### Analytics Models
- `EngineerMetrics` - Periodic performance metrics
- `TeamBenchmark` - Team-wide benchmarks
- `WeeklyScorecard` - Weekly performance summaries
- `BurnoutRiskAssessment` - Burnout risk tracking

### Alert Models
- `SLAAlert` - SLA breach and warning alerts

## 🔒 Security

- ✅ No secrets in code
- ✅ Environment-based configuration
- ✅ Secure OAuth token storage
- ✅ HTTPS in production (configure in settings)
- ✅ CSRF protection
- ✅ SQL injection protection (Django ORM)

## 📈 Scalability

- **Redis caching**: 5-minute cache for dashboard data
- **Celery workers**: Horizontal scaling support
- **Database indexing**: Optimized queries
- **Pagination**: Handles 100k+ tickets
- **Async tasks**: Non-blocking operations

## 🛠️ Troubleshooting

### Zoho API Rate Limits
- Automatic retry with exponential backoff
- Logs show retry attempts
- Adjust sync frequency if needed

### Celery Tasks Not Running
```bash
# Check Celery worker status
celery -A core inspect active

# Check scheduled tasks
celery -A core inspect scheduled
```

### Database Performance
```bash
# Check slow queries
python manage.py dbshell
# Run EXPLAIN ANALYZE on slow queries
```

## 📝 Logging

Logs are written to:
- Console (INFO level)
- `logs/zoho_qos.log` (rotating, 15MB max)

Key loggers:
- `zoho` - Zoho API interactions
- `analytics` - Metrics calculations
- `alerts` - SLA monitoring
- `dashboards` - Dashboard generation

## 🤝 Contributing

1. Follow Django best practices
2. Add tests for new features
3. Update documentation
4. Use meaningful commit messages

## 📄 License

Proprietary - Internal Use Only

## 🙏 Acknowledgments

Built with:
- Django & Django REST Framework
- Celery & Redis
- PostgreSQL
- Zoho Desk API

---

**Built by**: Principal Backend Architect Team  
**For**: Support Operations Excellence  
**Status**: Production-Ready ✅
