# Development Quick Start

## For Developers

### 1. Clone and Setup

```bash
cd zoho_qos_platform
python setup.py  # Interactive setup script
```

Or manual setup:

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env
# Edit .env with your credentials

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser
```

### 2. Start Development Servers

**Terminal 1 - Django**:
```bash
python manage.py runserver
```

**Terminal 2 - Celery Worker**:
```bash
celery -A core worker -l info
```

**Terminal 3 - Celery Beat**:
```bash
celery -A core beat -l info
```

**Terminal 4 - Redis** (if not running as service):
```bash
redis-server
```

### 3. Initial Data Load

1. Visit: http://localhost:8000/api/zoho/oauth/authorize/
2. Complete Zoho OAuth flow
3. Wait for initial sync to complete

Or trigger manual sync:
```bash
curl -X POST http://localhost:8000/api/zoho/sync/ -d "type=full&full=true"
```

## Development Tools

### Django Shell
```bash
python manage.py shell
```

Example queries:
```python
from zoho.models import Ticket, Engineer
from analytics.models import EngineerMetrics

# Get all open tickets
open_tickets = Ticket.objects.filter(status='Open')

# Get engineer metrics
metrics = EngineerMetrics.objects.filter(period_type='daily').order_by('-period_start')[:10]

# Check SLA compliance
from django.db.models import Avg
avg_compliance = EngineerMetrics.objects.aggregate(Avg('sla_compliance_percent'))
```

### Database Shell
```bash
python manage.py dbshell
```

### Create Test Data
```bash
python manage.py shell
```

```python
from zoho.models import Department, Engineer, Ticket
from django.utils import timezone
from datetime import timedelta

# Create test department
dept = Department.objects.create(
    zoho_id='test_dept_1',
    name='Test Support'
)

# Create test engineer
engineer = Engineer.objects.create(
    zoho_id='test_eng_1',
    email='test@example.com',
    first_name='Test',
    last_name='Engineer',
    department=dept
)

# Create test ticket
ticket = Ticket.objects.create(
    zoho_id='test_ticket_1',
    ticket_number='TEST-001',
    subject='Test ticket',
    status='Open',
    priority='High',
    assignee=engineer,
    department=dept,
    created_time=timezone.now(),
    modified_time=timezone.now(),
    first_response_sla_due=timezone.now() + timedelta(hours=24),
    resolution_sla_due=timezone.now() + timedelta(hours=48)
)
```

### Run Celery Tasks Manually
```bash
python manage.py shell
```

```python
from zoho.tasks import sync_zoho_tickets
from analytics.tasks import calculate_engineer_metrics
from alerts.tasks import monitor_sla_breaches

# Run tasks synchronously (for testing)
sync_zoho_tickets()
calculate_engineer_metrics()
monitor_sla_breaches()

# Or run async
sync_zoho_tickets.delay()
```

### Check Celery Status
```bash
# Active tasks
celery -A core inspect active

# Scheduled tasks
celery -A core inspect scheduled

# Registered tasks
celery -A core inspect registered

# Worker stats
celery -A core inspect stats
```

### Clear Cache
```bash
python manage.py shell
```

```python
from django.core.cache import cache
cache.clear()
```

### View Logs
```bash
# Application logs
tail -f logs/zoho_qos.log

# Django development server logs
# (shown in terminal)

# Celery logs
# (shown in celery terminal)
```

## Testing

### Run Tests
```bash
# All tests
python manage.py test

# Specific app
python manage.py test zoho
python manage.py test analytics

# Specific test case
python manage.py test zoho.tests.TestZohoClient

# With coverage
pip install coverage
coverage run --source='.' manage.py test
coverage report
coverage html  # Generate HTML report
```

### Create Tests

Example test file `zoho/tests.py`:

```python
from django.test import TestCase
from zoho.models import Ticket, Engineer
from zoho.services.zoho_client import ZohoDeskClient

class TicketModelTest(TestCase):
    def setUp(self):
        self.engineer = Engineer.objects.create(
            zoho_id='test_1',
            email='test@example.com',
            first_name='Test',
            last_name='User'
        )
    
    def test_ticket_creation(self):
        ticket = Ticket.objects.create(
            zoho_id='ticket_1',
            ticket_number='T-001',
            subject='Test',
            status='Open',
            priority='High',
            assignee=self.engineer
        )
        self.assertEqual(ticket.is_open, True)
```

## Code Quality

### Linting
```bash
# Install tools
pip install flake8 black isort

# Run flake8
flake8 .

# Format with black
black .

# Sort imports
isort .
```

### Type Checking
```bash
pip install mypy django-stubs
mypy .
```

## Database Management

### Reset Database
```bash
# Delete database
python manage.py flush

# Or drop and recreate
python manage.py reset_db  # If django-extensions installed

# Re-run migrations
python manage.py migrate
```

### Create Migration
```bash
# After model changes
python manage.py makemigrations

# With custom name
python manage.py makemigrations --name add_new_field

# Empty migration
python manage.py makemigrations --empty zoho
```

### View SQL
```bash
# See SQL for migration
python manage.py sqlmigrate zoho 0001

# See all SQL
python manage.py sqlmigrate zoho 0001 --backwards
```

## Debugging

### Django Debug Toolbar

Add to `INSTALLED_APPS` in development:
```python
INSTALLED_APPS = [
    ...
    'debug_toolbar',
]

MIDDLEWARE = [
    'debug_toolbar.middleware.DebugToolbarMiddleware',
    ...
]

INTERNAL_IPS = ['127.0.0.1']
```

### Print Debugging
```python
import logging
logger = logging.getLogger(__name__)

logger.debug("Debug message")
logger.info("Info message")
logger.warning("Warning message")
logger.error("Error message")
```

### PDB Debugging
```python
import pdb; pdb.set_trace()

# Or use ipdb for better experience
import ipdb; ipdb.set_trace()
```

## Performance Profiling

### Django Silk
```bash
pip install django-silk
```

Add to settings and URLs, then visit `/silk/` to see profiling data.

### Query Debugging
```python
from django.db import connection
from django.test.utils import override_settings

with override_settings(DEBUG=True):
    # Your code here
    print(len(connection.queries))
    print(connection.queries)
```

## Common Issues

### Port Already in Use
```bash
# Find process using port 8000
lsof -i :8000  # Mac/Linux
netstat -ano | findstr :8000  # Windows

# Kill process
kill -9 <PID>  # Mac/Linux
taskkill /PID <PID> /F  # Windows
```

### Celery Not Picking Up Tasks
```bash
# Restart celery worker
# Ctrl+C in celery terminal, then restart

# Or use autoreload
celery -A core worker -l info --autoreload
```

### Redis Connection Error
```bash
# Check Redis is running
redis-cli ping

# Start Redis
redis-server

# Check Redis connection
python manage.py shell
>>> from django.core.cache import cache
>>> cache.set('test', 'value')
>>> cache.get('test')
```

## Git Workflow

```bash
# Create feature branch
git checkout -b feature/new-feature

# Make changes and commit
git add .
git commit -m "Add new feature"

# Push to remote
git push origin feature/new-feature

# Create pull request on GitHub/GitLab
```

## Environment Variables

For development, you can override .env with:

```bash
# Linux/Mac
export DEBUG=True
export DATABASE_URL=sqlite:///db.sqlite3

# Windows
set DEBUG=True
set DATABASE_URL=sqlite:///db.sqlite3
```

## Useful Django Commands

```bash
# Show all commands
python manage.py help

# Show migrations
python manage.py showmigrations

# Create app
python manage.py startapp myapp

# Check for issues
python manage.py check

# Validate models
python manage.py validate

# Show URLs
python manage.py show_urls  # Requires django-extensions
```
