# Deployment Guide

## Production Deployment

### 1. Environment Setup

```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install -y python3.10 python3-pip postgresql redis-server nginx

# Create application user
sudo useradd -m -s /bin/bash zohoqos
sudo su - zohoqos
```

### 2. Application Setup

```bash
# Clone repository
git clone <your-repo-url> zoho_qos_platform
cd zoho_qos_platform

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install gunicorn psycopg2-binary
```

### 3. Database Setup

```bash
# Create PostgreSQL database
sudo -u postgres psql
CREATE DATABASE zoho_qos;
CREATE USER zohoqos_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE zoho_qos TO zohoqos_user;
\q
```

### 4. Configure Environment

```bash
# Copy and edit .env
cp .env.example .env
nano .env
```

Update production values:
```env
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DATABASE_URL=postgresql://zohoqos_user:secure_password@localhost:5432/zoho_qos
SECRET_KEY=<generate-strong-secret-key>
```

### 5. Run Migrations

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

### 6. Setup Gunicorn

Create `/etc/systemd/system/zohoqos.service`:

```ini
[Unit]
Description=Zoho QOS Platform
After=network.target

[Service]
User=zohoqos
Group=zohoqos
WorkingDirectory=/home/zohoqos/zoho_qos_platform
Environment="PATH=/home/zohoqos/zoho_qos_platform/venv/bin"
ExecStart=/home/zohoqos/zoho_qos_platform/venv/bin/gunicorn \
    --workers 4 \
    --bind unix:/home/zohoqos/zoho_qos_platform/zohoqos.sock \
    core.wsgi:application

[Install]
WantedBy=multi-user.target
```

### 7. Setup Celery Worker

Create `/etc/systemd/system/zohoqos-celery.service`:

```ini
[Unit]
Description=Zoho QOS Celery Worker
After=network.target

[Service]
User=zohoqos
Group=zohoqos
WorkingDirectory=/home/zohoqos/zoho_qos_platform
Environment="PATH=/home/zohoqos/zoho_qos_platform/venv/bin"
ExecStart=/home/zohoqos/zoho_qos_platform/venv/bin/celery -A core worker -l info

[Install]
WantedBy=multi-user.target
```

### 8. Setup Celery Beat

Create `/etc/systemd/system/zohoqos-celerybeat.service`:

```ini
[Unit]
Description=Zoho QOS Celery Beat
After=network.target

[Service]
User=zohoqos
Group=zohoqos
WorkingDirectory=/home/zohoqos/zoho_qos_platform
Environment="PATH=/home/zohoqos/zoho_qos_platform/venv/bin"
ExecStart=/home/zohoqos/zoho_qos_platform/venv/bin/celery -A core beat -l info

[Install]
WantedBy=multi-user.target
```

### 9. Configure Nginx

Create `/etc/nginx/sites-available/zohoqos`:

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    location /static/ {
        alias /home/zohoqos/zoho_qos_platform/staticfiles/;
    }

    location / {
        proxy_pass http://unix:/home/zohoqos/zoho_qos_platform/zohoqos.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/zohoqos /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 10. Start Services

```bash
sudo systemctl daemon-reload
sudo systemctl enable zohoqos zohoqos-celery zohoqos-celerybeat
sudo systemctl start zohoqos zohoqos-celery zohoqos-celerybeat
```

### 11. SSL Certificate (Let's Encrypt)

```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

### 12. Monitoring

Check service status:
```bash
sudo systemctl status zohoqos
sudo systemctl status zohoqos-celery
sudo systemctl status zohoqos-celerybeat
```

View logs:
```bash
sudo journalctl -u zohoqos -f
sudo journalctl -u zohoqos-celery -f
tail -f /home/zohoqos/zoho_qos_platform/logs/zoho_qos.log
```

## Docker Deployment (Alternative)

### 1. Create Dockerfile

```dockerfile
FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "core.wsgi:application"]
```

### 2. Create docker-compose.yml

```yaml
version: '3.8'

services:
  db:
    image: postgres:13
    environment:
      POSTGRES_DB: zoho_qos
      POSTGRES_USER: zohoqos
      POSTGRES_PASSWORD: secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine

  web:
    build: .
    command: gunicorn core.wsgi:application --bind 0.0.0.0:8000
    volumes:
      - .:/app
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db
      - redis

  celery:
    build: .
    command: celery -A core worker -l info
    volumes:
      - .:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis

  celery-beat:
    build: .
    command: celery -A core beat -l info
    volumes:
      - .:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis

volumes:
  postgres_data:
```

### 3. Deploy with Docker

```bash
docker-compose up -d
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py createsuperuser
```

## Health Checks

### Application Health
```bash
curl http://yourdomain.com/admin/
```

### Celery Health
```bash
celery -A core inspect ping
celery -A core inspect active
```

### Database Health
```bash
python manage.py dbshell
SELECT COUNT(*) FROM tickets;
```

## Backup Strategy

### Database Backup
```bash
# Daily backup
pg_dump -U zohoqos_user zoho_qos > backup_$(date +%Y%m%d).sql

# Automated backup script
0 2 * * * /usr/bin/pg_dump -U zohoqos_user zoho_qos > /backups/zoho_qos_$(date +\%Y\%m\%d).sql
```

### Application Backup
```bash
# Backup media and logs
tar -czf backup_$(date +%Y%m%d).tar.gz logs/ media/
```

## Scaling

### Horizontal Scaling

1. **Multiple Celery Workers**
```bash
# Start multiple workers
celery -A core worker -l info --concurrency=4 -n worker1@%h
celery -A core worker -l info --concurrency=4 -n worker2@%h
```

2. **Load Balancer**
```nginx
upstream zohoqos_backend {
    server unix:/home/zohoqos/zoho_qos_platform/zohoqos1.sock;
    server unix:/home/zohoqos/zoho_qos_platform/zohoqos2.sock;
}
```

### Database Optimization

```sql
-- Add indexes for common queries
CREATE INDEX idx_tickets_assignee_status ON tickets(assignee_id, status);
CREATE INDEX idx_tickets_created_time ON tickets(created_time DESC);
CREATE INDEX idx_engineer_metrics_period ON engineer_metrics(period_start, period_type);
```

## Monitoring & Alerts

### Setup Sentry (Error Tracking)

```bash
pip install sentry-sdk
```

Add to `settings.py`:
```python
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

sentry_sdk.init(
    dsn="your-sentry-dsn",
    integrations=[DjangoIntegration()],
    traces_sample_rate=1.0,
)
```

### Setup Prometheus (Metrics)

```bash
pip install django-prometheus
```

## Security Checklist

- [ ] Change DEBUG to False
- [ ] Set strong SECRET_KEY
- [ ] Configure ALLOWED_HOSTS
- [ ] Enable HTTPS
- [ ] Set secure cookie flags
- [ ] Configure CORS properly
- [ ] Use environment variables for secrets
- [ ] Enable database connection pooling
- [ ] Set up firewall rules
- [ ] Regular security updates
- [ ] Enable rate limiting
- [ ] Configure backup retention

## Troubleshooting

### High Memory Usage
```bash
# Check Celery worker memory
ps aux | grep celery

# Restart workers
sudo systemctl restart zohoqos-celery
```

### Database Connection Issues
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Check connections
sudo -u postgres psql -c "SELECT * FROM pg_stat_activity;"
```

### Redis Issues
```bash
# Check Redis status
redis-cli ping

# Monitor Redis
redis-cli monitor
```
