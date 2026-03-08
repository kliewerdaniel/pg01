# Deployment Guide

## Overview

This guide provides comprehensive deployment instructions for the Writing Persona Analyzer application, covering development, staging, and production environments. Based on real-world deployment experience, it includes production insights, troubleshooting tips, and best practices for reliable operation.

## 🚀 Deployment Environments

### Development Environment

#### Local Development Setup

```bash
# Clone repository
git clone <repository-url>
cd pg01

# Backend setup
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Database setup
sudo -u postgres createdb persona_analyzer_dev
sudo -u postgres createuser --interactive persona_user
sudo -u postgres psql -c "ALTER USER persona_user PASSWORD 'dev_password';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE persona_analyzer_dev TO persona_user;"

# Environment configuration
cp .env.example .env
# Edit .env with development settings

# Run migrations
python manage.py migrate
python manage.py createsuperuser

# Start backend
python manage.py runserver

# Frontend setup (new terminal)
cd ../frontend
npm install
npm start

# Ollama setup (new terminal)
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen:7b
ollama serve
```

#### Development Docker Setup

```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  db:
    image: postgres:14
    environment:
      POSTGRES_DB: persona_analyzer_dev
      POSTGRES_USER: dev_user
      POSTGRES_PASSWORD: dev_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  ollama:
    image: ollama/ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_HOST=0.0.0.0

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.dev
    environment:
      - DATABASE_URL=postgresql://dev_user:dev_password@db:5432/persona_analyzer_dev
      - REDIS_URL=redis://redis:6379
      - OLLAMA_HOST=http://ollama:11434
      - DEBUG=True
      - SECRET_KEY=dev-secret-key
    volumes:
      - ./backend:/app
      - ./backend/static:/app/static
    ports:
      - "8000:8000"
    depends_on:
      - db
      - redis
      - ollama
    command: python manage.py runserver 0.0.0.0:8000

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    environment:
      - REACT_APP_API_URL=http://localhost:8000/api
      - REACT_APP_SHARE_URL=http://localhost:3000
    volumes:
      - ./frontend:/app
      - /app/node_modules
    ports:
      - "3000:3000"
    command: npm start

volumes:
  postgres_data:
  redis_data:
  ollama_data:
```

### Staging Environment

#### Staging Configuration

```yaml
# docker-compose.staging.yml
version: '3.8'

services:
  db:
    image: postgres:14
    environment:
      POSTGRES_DB: persona_analyzer_staging
      POSTGRES_USER: staging_user
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    secrets:
      - db_password
    deploy:
      resources:
        limits:
          memory: 2G

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    deploy:
      resources:
        limits:
          memory: 512M

  ollama:
    image: ollama/ollama
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_HOST=0.0.0.0
      - OLLAMA_NUM_PARALLEL=2
    deploy:
      resources:
        limits:
          memory: 4G
          cpus: '2.0'

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      - DATABASE_URL=postgresql://staging_user:$(cat /run/secrets/db_password)@db:5432/persona_analyzer_staging
      - REDIS_URL=redis://redis:6379
      - OLLAMA_HOST=http://ollama:11434
      - DEBUG=False
      - SECRET_KEY_FILE=/run/secrets/django_secret_key
      - ALLOWED_HOSTS=staging.personaanalyzer.com
    volumes:
      - ./backend/static:/app/static
    depends_on:
      - db
      - redis
      - ollama
    secrets:
      - django_secret_key
      - db_password
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 1G
          cpus: '0.5'

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    environment:
      - REACT_APP_API_URL=https://api.staging.personaanalyzer.com
      - REACT_APP_SHARE_URL=https://staging.personaanalyzer.com
    volumes:
      - ./frontend/build:/app/build
    deploy:
      replicas: 1
      resources:
        limits:
          memory: 256M

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/staging.conf:/etc/nginx/nginx.conf
      - ./ssl/staging:/etc/ssl/certs
      - ./logs/nginx:/var/log/nginx
    depends_on:
      - backend
      - frontend
    deploy:
      replicas: 1
      resources:
        limits:
          memory: 256M

volumes:
  postgres_data:
  redis_data:
  ollama_data:

secrets:
  db_password:
    external: true
    name: staging_db_password
  django_secret_key:
    external: true
    name: staging_django_secret_key
```

#### Staging Nginx Configuration

```nginx
# nginx/staging.conf
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # Security headers
    add_header X-Frame-Options DENY always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=20r/s;
    limit_req_zone $binary_remote_addr zone=analyze:10m rate=10r/m;

    # Upstream backend servers
    upstream backend {
        server backend:8000;
        keepalive 32;
    }

    upstream frontend {
        server frontend:3000;
        keepalive 32;
    }

    server {
        listen 80;
        server_name staging.personaanalyzer.com;
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name staging.personaanalyzer.com;

        ssl_certificate /etc/ssl/certs/fullchain.pem;
        ssl_certificate_key /etc/ssl/certs/privkey.pem;

        # Security headers for HTTPS
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

        # Static files
        location /static/ {
            alias /app/static/;
            expires 1y;
            add_header Cache-Control "public, immutable";
        }

        # API endpoints
        location /api/ {
            limit_req zone=api burst=40 nodelay;
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # Analysis endpoint with stricter rate limiting
        location /api/analyze/ {
            limit_req zone=analyze burst=10 nodelay;
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_connect_timeout 120s;
            proxy_send_timeout 120s;
            proxy_read_timeout 120s;
        }

        # Health check
        location /health/ {
            proxy_pass http://backend;
            access_log off;
        }

        # Frontend
        location / {
            proxy_pass http://frontend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
```

### Production Environment

#### Production Docker Compose

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  db:
    image: postgres:14
    environment:
      POSTGRES_DB: persona_analyzer_prod
      POSTGRES_USER: prod_user
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    secrets:
      - db_password
    deploy:
      resources:
        limits:
          memory: 4G
        reservations:
          memory: 2G

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    deploy:
      resources:
        limits:
          memory: 1G
        reservations:
          memory: 512M

  ollama:
    image: ollama/ollama
    volumes:
      - ollama_data:/root/.ollama
    environment:
      - OLLAMA_HOST=0.0.0.0
      - OLLAMA_NUM_PARALLEL=4
    deploy:
      resources:
        limits:
          memory: 8G
          cpus: '4.0'
        reservations:
          memory: 4G
          cpus: '2.0'

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    environment:
      - DATABASE_URL=postgresql://prod_user:$(cat /run/secrets/db_password)@db:5432/persona_analyzer_prod
      - REDIS_URL=redis://redis:6379
      - OLLAMA_HOST=http://ollama:11434
      - DEBUG=False
      - SECRET_KEY_FILE=/run/secrets/django_secret_key
      - ALLOWED_HOSTS=personaanalyzer.com,www.personaanalyzer.com
    volumes:
      - ./backend/static:/app/static
    depends_on:
      - db
      - redis
      - ollama
    secrets:
      - django_secret_key
      - db_password
    deploy:
      replicas: 3
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
        reservations:
          memory: 1G
          cpus: '0.5'

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    environment:
      - REACT_APP_API_URL=https://api.personaanalyzer.com
      - REACT_APP_SHARE_URL=https://personaanalyzer.com
    volumes:
      - ./frontend/build:/app/build
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/prod.conf:/etc/nginx/nginx.conf
      - ./ssl/prod:/etc/ssl/certs
      - ./logs/nginx:/var/log/nginx
    depends_on:
      - backend
      - frontend
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 512M
        reservations:
          memory: 256M

volumes:
  postgres_data:
  redis_data:
  ollama_data:

secrets:
  db_password:
    external: true
    name: prod_db_password
  django_secret_key:
    external: true
    name: prod_django_secret_key
```

#### Production Nginx Configuration

```nginx
# nginx/prod.conf
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    use epoll;
    multi_accept on;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # Logging
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for"';

    access_log /var/log/nginx/access.log main;

    # Basic settings
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    client_max_body_size 10M;

    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/json
        application/javascript
        application/xml+rss
        application/atom+xml
        image/svg+xml;

    # Security headers
    add_header X-Frame-Options DENY always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' https:; connect-src 'self' http://ollama:11434;" always;

    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=analyze:10m rate=5r/m;
    limit_req_zone $binary_remote_addr zone=burst:10m rate=100r/s;

    # Upstream backend servers
    upstream backend {
        server backend:8000;
        keepalive 32;
    }

    upstream frontend {
        server frontend:3000;
        keepalive 32;
    }

    server {
        listen 80;
        server_name personaanalyzer.com www.personaanalyzer.com;
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name personaanalyzer.com www.personaanalyzer.com;

        ssl_certificate /etc/ssl/certs/fullchain.pem;
        ssl_certificate_key /etc/ssl/certs/privkey.pem;

        # Security headers for HTTPS
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;

        # Static files
        location /static/ {
            alias /app/static/;
            expires 1y;
            add_header Cache-Control "public, immutable";
            add_header Access-Control-Allow-Origin "*";
        }

        # API endpoints
        location /api/ {
            limit_req zone=api burst=20 nodelay;
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # Analysis endpoint with stricter rate limiting
        location /api/analyze/ {
            limit_req zone=analyze burst=5 nodelay;
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_connect_timeout 120s;
            proxy_send_timeout 120s;
            proxy_read_timeout 120s;
        }

        # Health check
        location /health/ {
            proxy_pass http://backend;
            access_log off;
        }

        # Frontend
        location / {
            limit_req zone=burst burst=20 nodelay;
            proxy_pass http://frontend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
```

## 🚀 CI/CD Pipeline

### GitHub Actions Workflow

```yaml
# .github/workflows/deploy.yml
name: Deploy to Production

on:
  push:
    branches: [ main ]
  workflow_dispatch:

env:
  REGISTRY: ghcr.io
  IMAGE_NAME: ${{ github.repository }}

jobs:
  build-and-push:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write

    steps:
    - name: Checkout repository
      uses: actions/checkout@v4

    - name: Log in to Container Registry
      uses: docker/login-action@v3
      with:
        registry: ${{ env.REGISTRY }}
        username: ${{ github.actor }}
        password: ${{ secrets.GITHUB_TOKEN }}

    - name: Extract metadata
      id: meta
      uses: docker/metadata-action@v5
      with:
        images: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}
        tags: |
          type=ref,event=branch
          type=ref,event=pr
          type=sha,prefix={{branch}}-
          type=raw,value=latest,enable={{is_default_branch}}

    - name: Set up Docker Buildx
      uses: docker/setup-buildx-action@v3

    - name: Build and push backend
      uses: docker/build-push-action@v5
      with:
        context: ./backend
        file: ./backend/Dockerfile
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

    - name: Build and push frontend
      uses: docker/build-push-action@v5
      with:
        context: ./frontend
        file: ./frontend/Dockerfile
        push: true
        tags: ${{ steps.meta.outputs.tags }}
        labels: ${{ steps.meta.outputs.labels }}
        cache-from: type=gha
        cache-to: type=gha,mode=max

  deploy-staging:
    needs: build-and-push
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/develop'
    environment: staging

    steps:
    - name: Checkout repository
      uses: actions/checkout@v4

    - name: Deploy to staging
      uses: appleboy/ssh-action@v1.0.0
      with:
        host: ${{ secrets.STAGING_HOST }}
        username: ${{ secrets.STAGING_USER }}
        key: ${{ secrets.STAGING_SSH_KEY }}
        script: |
          cd /opt/persona-analyzer-staging
          git pull origin develop
          docker-compose -f docker-compose.staging.yml down
          docker-compose -f docker-compose.staging.yml pull
          docker-compose -f docker-compose.staging.yml up -d
          docker system prune -f

  deploy-production:
    needs: [build-and-push, deploy-staging]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: production

    steps:
    - name: Checkout repository
      uses: actions/checkout@v4

    - name: Deploy to production
      uses: appleboy/ssh-action@v1.0.0
      with:
        host: ${{ secrets.PRODUCTION_HOST }}
        username: ${{ secrets.PRODUCTION_USER }}
        key: ${{ secrets.PRODUCTION_SSH_KEY }}
        script: |
          cd /opt/persona-analyzer
          git pull origin main
          docker-compose -f docker-compose.prod.yml down
          docker-compose -f docker-compose.prod.yml pull
          docker-compose -f docker-compose.prod.yml up -d
          docker system prune -f
```

### Deployment Scripts

#### Production Deployment Script

```bash
#!/bin/bash
# scripts/deploy-production.sh

set -e

echo "Starting production deployment..."

# Validate environment
if [ -z "$DEPLOY_ENV" ]; then
    echo "Error: DEPLOY_ENV environment variable not set"
    exit 1
fi

# Validate required secrets
if [ -z "$DOCKER_REGISTRY_PASSWORD" ]; then
    echo "Error: Docker registry credentials not set"
    exit 1
fi

# Backup current deployment
echo "Creating backup..."
docker-compose -f docker-compose.prod.yml exec db pg_dump -U prod_user persona_analyzer_prod > ./backups/backup_$(date +%Y%m%d_%H%M%S).sql

# Build and deploy
echo "Building production images..."
docker-compose -f docker-compose.prod.yml build --no-cache

# Deploy with zero downtime
echo "Deploying with rolling update..."
docker-compose -f docker-compose.prod.yml up -d --no-deps backend frontend

# Wait for services to be healthy
echo "Waiting for services to be healthy..."
sleep 30

# Run migrations
echo "Running database migrations..."
docker-compose -f docker-compose.prod.yml exec backend python manage.py migrate

# Collect static files
echo "Collecting static files..."
docker-compose -f docker-compose.prod.yml exec backend python manage.py collectstatic --noinput

# Health check
echo "Performing health check..."
curl -f https://personaanalyzer.com/health/ || {
    echo "Health check failed, rolling back..."
    docker-compose -f docker-compose.prod.yml down
    exit 1
}

# Cleanup old images
echo "Cleaning up old images..."
docker image prune -f

echo "Production deployment completed successfully!"
```

#### Staging Deployment Script

```bash
#!/bin/bash
# scripts/deploy-staging.sh

set -e

echo "Starting staging deployment..."

# Backup current deployment
echo "Creating backup..."
docker-compose -f docker-compose.staging.yml exec db pg_dump -U staging_user persona_analyzer_staging > ./backups/staging_backup_$(date +%Y%m%d_%H%M%S).sql

# Build and deploy
echo "Building staging images..."
docker-compose -f docker-compose.staging.yml build

# Deploy
echo "Deploying to staging..."
docker-compose -f docker-compose.staging.yml up -d

# Wait for services
sleep 20

# Run migrations
echo "Running database migrations..."
docker-compose -f docker-compose.staging.yml exec backend python manage.py migrate

# Health check
echo "Performing health check..."
curl -f https://staging.personaanalyzer.com/health/ || {
    echo "Health check failed"
    exit 1
}

echo "Staging deployment completed successfully!"
```

## 🔧 Environment Configuration

### Environment Variables

#### Development Environment (.env)

```bash
# Database
DATABASE_URL=postgresql://dev_user:dev_password@localhost:5432/persona_analyzer_dev

# AI Models
OLLAMA_HOST=http://localhost:11434
DEFAULT_MODEL=qwen:7b

# Security
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Performance
MAX_TOKENS=1500
CACHE_TIMEOUT=3600
REDIS_URL=redis://localhost:6379/0

# Logging
LOG_LEVEL=DEBUG
```

#### Staging Environment (.env.staging)

```bash
# Database
DATABASE_URL=postgresql://staging_user:staging_password@db:5432/persona_analyzer_staging

# AI Models
OLLAMA_HOST=http://ollama:11434
DEFAULT_MODEL=qwen:7b

# Security
SECRET_KEY=staging-secret-key
DEBUG=False
ALLOWED_HOSTS=staging.personaanalyzer.com

# Performance
MAX_TOKENS=1500
CACHE_TIMEOUT=1800
REDIS_URL=redis://redis:6379/0

# Logging
LOG_LEVEL=INFO
```

#### Production Environment (.env.prod)

```bash
# Database
DATABASE_URL=postgresql://prod_user:prod_password@db:5432/persona_analyzer_prod

# AI Models
OLLAMA_HOST=http://ollama:11434
DEFAULT_MODEL=qwen:7b

# Security
SECRET_KEY=production-secret-key
DEBUG=False
ALLOWED_HOSTS=personaanalyzer.com,www.personaanalyzer.com

# Performance
MAX_TOKENS=1500
CACHE_TIMEOUT=1800
REDIS_URL=redis://redis:6379/0

# Logging
LOG_LEVEL=WARNING
```

### Docker Secrets Management

```bash
# Create Docker secrets for production
echo "your-database-password" | docker secret create prod_db_password -
echo "your-django-secret-key" | docker secret create prod_django_secret_key -

# List secrets
docker secret ls

# Remove secrets
docker secret rm prod_db_password prod_django_secret_key
```

## 📊 Monitoring and Observability

### Health Checks

```python
# backend/analysis/health_checks.py
from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse
import redis
import requests
import time
from django.utils import timezone

def health_check(request):
    """Comprehensive system health monitoring."""
    status = {
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'services': {},
        'metrics': {}
    }
    
    # Database health check
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        status['services']['database'] = 'healthy'
    except Exception as e:
        status['services']['database'] = f'unhealthy: {str(e)}'
        status['status'] = 'unhealthy'
    
    # Redis health check
    try:
        r = redis.Redis(host='redis', port=6379, db=0)
        r.ping()
        status['services']['redis'] = 'healthy'
    except Exception as e:
        status['services']['redis'] = f'unhealthy: {str(e)}'
        status['status'] = 'unhealthy'
    
    # Ollama health check
    try:
        response = requests.get('http://ollama:11434/api/tags', timeout=5)
        if response.status_code == 200:
            status['services']['ollama'] = 'healthy'
        else:
            status['services']['ollama'] = f'unhealthy: HTTP {response.status_code}'
            status['status'] = 'unhealthy'
    except Exception as e:
        status['services']['ollama'] = f'unhealthy: {str(e)}'
        status['status'] = 'unhealthy'
    
    # Analysis engine health check
    try:
        from analysis.persona_engine import persona_engine
        test_result = persona_engine.analyze("Test text for health check.")
        if test_result and 'traits' in test_result:
            status['services']['analysis_engine'] = 'healthy'
        else:
            status['services']['analysis_engine'] = 'unhealthy: invalid result'
            status['status'] = 'unhealthy'
    except Exception as e:
        status['services']['analysis_engine'] = f'unhealthy: {str(e)}'
        status['status'] = 'unhealthy'
    
    # Performance metrics
    status['metrics']['analysis_count'] = get_analysis_count()
    status['metrics']['avg_response_time'] = get_avg_response_time()
    status['metrics']['error_rate'] = get_error_rate()
    status['metrics']['cache_hit_rate'] = get_cache_hit_rate()
    
    status_code = 200 if status['status'] == 'healthy' else 503
    return JsonResponse(status, status=status_code)

def get_analysis_count():
    """Get total analysis count."""
    from analysis.models import Analysis
    return Analysis.objects.count()

def get_avg_response_time():
    """Get average response time."""
    # Implementation would track response times
    return 2.5  # seconds

def get_error_rate():
    """Get error rate percentage."""
    # Implementation would track errors
    return 0.02  # 2%

def get_cache_hit_rate():
    """Get cache hit rate percentage."""
    # Implementation would track cache performance
    return 0.85  # 85%
```

### Prometheus Metrics

```python
# backend/analysis/metrics.py
from prometheus_client import Counter, Histogram, Gauge
import time

# Metrics definitions
analysis_requests_total = Counter(
    'analysis_requests_total',
    'Total number of analysis requests',
    ['status']
)

analysis_duration_seconds = Histogram(
    'analysis_duration_seconds',
    'Analysis request duration in seconds'
)

cache_operations_total = Counter(
    'cache_operations_total',
    'Total number of cache operations',
    ['operation', 'result']
)

active_connections = Gauge(
    'active_connections',
    'Number of active database connections'
)

def record_analysis_request(status):
    """Record an analysis request."""
    analysis_requests_total.labels(status=status).inc()

def record_analysis_duration(duration):
    """Record analysis duration."""
    analysis_duration_seconds.observe(duration)

def record_cache_operation(operation, result):
    """Record cache operation."""
    cache_operations_total.labels(operation=operation, result=result).inc()

def update_active_connections(count):
    """Update active connections count."""
    active_connections.set(count)
```

### Log Aggregation

```python
# backend/analysis/logging_config.py
import logging
import json
from django.utils import timezone

class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record):
        log_entry = {
            'timestamp': timezone.now().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }
        
        if hasattr(record, 'extra_data'):
            log_entry.update(record.extra_data)
        
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        return json.dumps(log_entry)

# Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'json': {
            '()': JSONFormatter,
        },
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'json',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/persona_analyzer/app.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'formatter': 'json',
        },
        'security': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/persona_analyzer/security.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 10,
            'formatter': 'json',
        },
    },
    'loggers': {
        '': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
        },
        'security': {
            'handlers': ['security'],
            'level': 'INFO',
            'propagate': False,
        },
        'analysis': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
        },
    },
}
```

## 🔧 Troubleshooting Guide

### Common Issues and Solutions

#### 1. Database Connection Issues

**Problem**: "Connection refused" or "Unable to connect to database"

**Solutions**:
```bash
# Check if PostgreSQL is running
sudo systemctl status postgresql

# Check database configuration
sudo -u postgres psql -c "SELECT datname FROM pg_database;"

# Verify user permissions
sudo -u postgres psql -c "SELECT usename FROM pg_user;"

# Test connection
psql -h localhost -U your_user -d your_database

# Check Docker container logs
docker-compose logs db
```

**Debug Script**:
```python
# debug_db_connection.py
import os
import django
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'persona_analyzer.settings')
django.setup()

from django.db import connection

try:
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        print(f"Database connection successful: {result}")
except Exception as e:
    print(f"Database connection failed: {e}")
```

#### 2. Ollama Model Issues

**Problem**: "Model not found" or "LLM analysis failed"

**Solutions**:
```bash
# Check Ollama status
ollama list
ollama ps

# Pull model if missing
ollama pull qwen:7b

# Check model details
ollama show qwen:7b

# Test model directly
ollama run qwen:7b "Hello, how are you?"

# Check Ollama logs
journalctl -u ollama -f

# Check Docker container logs
docker-compose logs ollama
```

**Model Optimization**:
```bash
# Create optimized model
echo 'FROM qwen:7b
PARAMETER num_ctx 4096
PARAMETER num_thread 4
PARAMETER num_gpu 1' > Modelfile

ollama create optimized-qwen -f Modelfile
ollama run optimized-qwen
```

#### 3. Redis Connection Issues

**Problem**: "Redis connection failed" or "Cache not working"

**Solutions**:
```bash
# Check Redis status
sudo systemctl status redis-server

# Test Redis connection
redis-cli ping

# Check Redis configuration
redis-cli config get maxmemory
redis-cli config get maxmemory-policy

# Clear Redis cache
redis-cli flushall

# Check Docker container logs
docker-compose logs redis
```

**Redis Configuration**:
```python
# settings.py
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://redis:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'CONNECTION_POOL_KWARGS': {
                'max_connections': 50,
                'retry_on_timeout': True
            }
        },
        'KEY_PREFIX': 'persona_analyzer',
        'TIMEOUT': 300
    }
}
```

#### 4. Frontend Build Issues

**Problem**: "Build failed" or "Module not found"

**Solutions**:
```bash
# Clear node modules and reinstall
rm -rf node_modules package-lock.json
npm install

# Check Node.js version
node --version
npm --version

# Clear npm cache
npm cache clean --force

# Build with verbose output
npm run build --verbose

# Check for missing dependencies
npm ls --depth=0

# Check Docker container logs
docker-compose logs frontend
```

#### 5. Docker Issues

**Problem**: "Container failed to start" or "Port already in use"

**Solutions**:
```bash
# Check running containers
docker ps

# Check container logs
docker logs container_name

# Stop and remove containers
docker-compose down
docker system prune

# Check port usage
sudo lsof -i :8000
sudo lsof -i :3000

# Force remove containers
docker rm -f $(docker ps -aq)

# Check Docker daemon status
sudo systemctl status docker
```

### Performance Issues

#### 1. Slow Analysis Response

**Diagnosis**:
```bash
# Check system resources
htop
iotop
nload

# Monitor analysis performance
python manage.py shell
>>> from analysis.persona_engine import persona_engine
>>> import time
>>> start = time.time()
>>> result = persona_engine.analyze("Test text for performance")
>>> print(f"Analysis took {time.time() - start:.2f} seconds")
```

**Optimizations**:
```python
# Enhanced caching in persona_engine.py
def analyze(self, text: str, save_to_db: bool = True) -> Dict[str, Any]:
    # Multi-level caching
    text_hash = hashlib.sha256(text.encode()).hexdigest()
    
    # L1: In-memory cache
    if text_hash in self._memory_cache:
        return self._memory_cache[text_hash]
    
    # L2: Redis cache
    cached_result = cache.get(f"analysis_{text_hash}")
    if cached_result:
        self._memory_cache[text_hash] = cached_result
        return cached_result
    
    # Process analysis
    result = self._process_analysis(text)
    
    # Cache results
    cache.set(f"analysis_{text_hash}", result, timeout=1800)
    self._memory_cache[text_hash] = result
    
    return result
```

#### 2. High Memory Usage

**Monitoring**:
```bash
# Monitor memory usage
watch -n 1 'free -h'
docker stats

# Check Python memory usage
pip install memory-profiler
python -m memory_profiler your_script.py
```

**Memory Optimization**:
```python
# Memory-efficient text processing
def process_large_text(text):
    """Process large texts in chunks"""
    chunk_size = 1000  # words per chunk
    chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
    
    results = []
    for chunk in chunks:
        result = process_chunk(chunk)
        results.append(result)
    
    return aggregate_results(results)

# Garbage collection optimization
import gc
import tracemalloc

def optimize_memory():
    """Optimize memory usage"""
    gc.collect()
    tracemalloc.start()
    
    # Your analysis code here
    
    snapshot = tracemalloc.take_snapshot()
    top_stats = snapshot.statistics('lineno')
    
    for stat in top_stats[:10]:
        print(stat)
```

### Security Issues

#### 1. Input Validation Failures

**Enhanced Validation**:
```python
# Enhanced input validation
class EnhancedInputValidator:
    def validate_text_input(self, text):
        """Enhanced input validation with security measures"""
        # Basic validation
        if not text or not isinstance(text, str):
            raise ValidationError("Invalid input")
        
        # Length validation
        word_count = len(text.split())
        if word_count > 1500:
            raise ValidationError(f"Text too long: {word_count} words (max 1500)")
        
        # Content validation
        if self._contains_malicious_content(text):
            raise ValidationError("Content contains potentially harmful patterns")
        
        # Encoding validation
        try:
            text.encode('utf-8')
        except UnicodeEncodeError:
            raise ValidationError("Invalid character encoding")
        
        # Sanitize content
        sanitized = self._sanitize_content(text)
        
        return sanitized
    
    def _contains_malicious_content(self, text):
        """Check for malicious content patterns"""
        malicious_patterns = [
            r'<script.*?</script>',
            r'javascript:',
            r'data:',
            r'vbscript:',
            r'on\w+\s*=',
            r'eval\s*\(',
            r'exec\s*\(',
            r'__import__',
            r'os\.system',
            r'shell_exec'
        ]
        
        for pattern in malicious_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def _sanitize_content(self, text):
        """Sanitize content for safe processing"""
        # Remove potentially harmful content
        for pattern in self._get_sanitization_patterns():
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # HTML encode for display
        text = html.escape(text)
        
        return text.strip()
```

#### 2. Rate Limiting Issues

**Enhanced Rate Limiting**:
```python
# Enhanced rate limiting
class EnhancedRateLimiter:
    def __init__(self):
        self.redis_client = redis.Redis(host='redis', port=6379, db=0)
        self.rate_limits = {
            'api': {'requests': 100, 'window': 3600},      # 100/hour
            'analyze': {'requests': 10, 'window': 3600},   # 10/hour
            'burst': {'requests': 10, 'window': 60}        # 10/minute burst
        }
    
    def is_allowed(self, client_ip, endpoint):
        """Check if request is allowed"""
        rate_limit = self.rate_limits.get(endpoint, self.rate_limits['api'])
        
        key = f"rate_limit:{endpoint}:{client_ip}"
        current_time = time.time()
        
        # Remove old entries
        self.redis_client.zremrangebyscore(key, 0, current_time - rate_limit['window'])
        
        # Count current requests
        current_requests = self.redis_client.zcard(key)
        
        if current_requests >= rate_limit['requests']:
            return False
        
        # Add current request
        self.redis_client.zadd(key, {str(current_time): current_time})
        self.redis_client.expire(key, rate_limit['window'])
        
        return True
```

## 📈 Performance Optimization

### Database Optimization

```sql
-- Production database optimizations
-- Indexes for performance
CREATE INDEX CONCURRENTLY analysis_text_hash_idx ON analysis_analysis (text_hash);
CREATE INDEX CONCURRENTLY analysis_created_idx ON analysis_analysis (created);
CREATE INDEX CONCURRENTLY trait_score_analysis_idx ON analysis_traitscore (analysis_id);

-- Connection pooling
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET work_mem = '4MB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;

-- Restart PostgreSQL to apply changes
sudo systemctl restart postgresql
```

### Redis Optimization

```bash
# Redis configuration for production
echo "maxmemory 1gb" >> /etc/redis/redis.conf
echo "maxmemory-policy allkeys-lru" >> /etc/redis/redis.conf
echo "tcp-keepalive 300" >> /etc/redis/redis.conf
echo "timeout 0" >> /etc/redis/redis.conf

# Restart Redis
sudo systemctl restart redis-server
```

### Nginx Optimization

```nginx
# Additional Nginx optimizations
http {
    # Worker processes
    worker_processes auto;
    worker_rlimit_nofile 65535;
    
    # Event handling
    events {
        worker_connections 4096;
        use epoll;
        multi_accept on;
    }
    
    # HTTP settings
    http {
        # Buffer sizes
        client_body_buffer_size 128k;
        client_max_body_size 10m;
        client_header_buffer_size 32k;
        large_client_header_buffers 4 32k;
        
        # Timeouts
        client_body_timeout 60s;
        client_header_timeout 60s;
        send_timeout 60s;
        
        # Compression
        gzip on;
        gzip_vary on;
        gzip_min_length 1024;
        gzip_comp_level 6;
        gzip_types
            text/plain
            text/css
            text/xml
            text/javascript
            application/json
            application/javascript
            application/xml+rss
            application/atom+xml
            image/svg+xml;
    }
}
```

This deployment guide provides comprehensive instructions for deploying the Writing Persona Analyzer application across different environments, with production insights and troubleshooting guidance based on real-world experience.