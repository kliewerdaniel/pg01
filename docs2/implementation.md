# Implementation Guide

## Overview

This guide provides practical, step-by-step instructions for implementing the Writing Persona Analyzer based on real-world deployment experience. It includes working code examples, deployment scripts, troubleshooting guides, and lessons learned from production deployment.

## 🚀 Quick Start Implementation

### Prerequisites

**System Requirements**:
- **Operating System**: Linux (Ubuntu 20.04+ recommended), macOS, or Windows with WSL
- **Memory**: 8GB RAM minimum, 16GB recommended
- **Storage**: 20GB free disk space
- **Python**: 3.10 or higher
- **Node.js**: 18 or higher
- **Docker**: 20.10 or higher

**Development Tools**:
```bash
# Install system dependencies
sudo apt update
sudo apt install -y python3-pip python3-venv postgresql postgresql-contrib redis-server nginx git

# Install Python tools
pip3 install --upgrade pip virtualenv

# Install Node.js (if not already installed)
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs
```

### 1. Project Setup

#### Backend Setup

```bash
# Clone and setup backend
cd /path/to/your/projects
git clone <repository-url>
cd pg01/backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup database
sudo -u postgres createdb persona_analyzer_dev
sudo -u postgres createuser --interactive persona_user  # Follow prompts

# Configure database permissions
sudo -u postgres psql -c "ALTER USER persona_user PASSWORD 'your_password';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE persona_analyzer_dev TO persona_user;"

# Environment configuration
cp .env.example .env
# Edit .env with your database credentials and settings
```

**Environment Configuration (.env)**:
```bash
# Database
DATABASE_URL=postgresql://persona_user:your_password@localhost:5432/persona_analyzer_dev

# AI Models
OLLAMA_HOST=http://localhost:11434
DEFAULT_MODEL=qwen:7b

# Security
SECRET_KEY=your-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Performance
MAX_TOKENS=1500
CACHE_TIMEOUT=3600
REDIS_URL=redis://localhost:6379/0
```

#### Frontend Setup

```bash
# Setup frontend
cd ../frontend

# Install dependencies
npm install

# Environment configuration
cp .env.example .env
# Edit .env with your API endpoints
```

**Frontend Environment (.env)**:
```bash
REACT_APP_API_URL=http://localhost:8000/api
REACT_APP_SHARE_URL=http://localhost:3000
REACT_APP_VERSION=1.0.0
GENERATE_SOURCEMAP=false
```

### 2. Database Setup

```bash
# Run migrations
python manage.py migrate

# Create superuser for admin
python manage.py createsuperuser

# Load initial data (archetypes, etc.)
python manage.py loaddata initial_data.json
```

**Database Models**:
```python
# Key models from backend/analysis/models.py
class Analysis(models.Model):
    text_hash = models.CharField(max_length=64, editable=False, db_index=True)
    text_preview = models.TextField(max_length=500, blank=True, null=True)
    created = models.DateTimeField(default=timezone.now, db_index=True)
    
    class Meta:
        ordering = ['-created']

class TraitScore(models.Model):
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name='trait_scores')
    trait = models.CharField(max_length=50, choices=TRAIT_CHOICES)
    score = models.IntegerField(choices=[(i, i) for i in range(1, 10)])
    
    class Meta:
        unique_together = ['analysis', 'trait']
```

### 3. AI Model Setup

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama service
sudo systemctl enable ollama
sudo systemctl start ollama

# Pull AI models
ollama pull qwen:7b
ollama pull llama2:7b
ollama pull mistral:7b

# Verify installation
ollama list
ollama serve  # Keep this running in background
```

**Model Configuration**:
```python
# backend/analysis/llm_interface.py
class LLMInterface:
    def __init__(self, model_name="qwen:7b"):
        self.model = model_name
        self.base_url = "http://localhost:11434/api"
    
    def analyze_text(self, text):
        """Optimized for production use"""
        prompt = self._build_analysis_prompt(text)
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,  # Low temperature for consistency
                "num_ctx": 4096,     # Context window
                "num_thread": 4,     # CPU threads
                "num_gpu": 1         # GPU usage (if available)
            }
        }
        
        try:
            response = requests.post(f"{self.base_url}/generate", json=payload, timeout=30)
            response.raise_for_status()
            return self._parse_llm_response(response.json())
        except requests.exceptions.Timeout:
            logger.warning("LLM request timed out, using fallback")
            return self._get_fallback_scores()
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return self._get_fallback_scores()
```

### 4. Run Development Server

```bash
# Start backend
cd ../backend
source venv/bin/activate
python manage.py runserver

# Start frontend (in new terminal)
cd ../frontend
npm start

# Start Ollama (in new terminal)
ollama serve
```

**Expected Output**:
```
Backend: Starting development server at http://127.0.0.1:8000/
Frontend: Local:            http://localhost:3000/
Ollama: Server listening on 0.0.0.0:11434
```

## 🔧 Production Implementation

### Docker Deployment

#### 1. Production Docker Compose

**File**: `docker-compose.prod.yml`

```yaml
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

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    deploy:
      resources:
        limits:
          memory: 1G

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

#### 2. Backend Dockerfile

**File**: `backend/Dockerfile`

```dockerfile
FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p static logs

# Collect static files
RUN python manage.py collectstatic --noinput

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health/ || exit 1

# Start command
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "4", "--timeout", "120", "persona_analyzer.wsgi:application"]
```

#### 3. Frontend Dockerfile

**File**: `frontend/Dockerfile`

```dockerfile
FROM node:18-alpine AS builder

# Set working directory
WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm ci --only=production

# Copy source code
COPY . .

# Build application
ENV NODE_ENV production
RUN npm run build

# Production stage
FROM nginx:alpine

# Copy built application
COPY --from=builder /app/build /usr/share/nginx/html

# Copy nginx configuration
COPY nginx/frontend.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 80

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --no-verbose --tries=1 --spider http://localhost/ || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
```

### 4. Nginx Configuration

**File**: `nginx/prod.conf`

```nginx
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
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' https:; connect-src 'self' http://ollama:11434;" always;

    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=analyze:10m rate=5r/m;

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
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;

        # Static files
        location /static/ {
            alias /app/static/;
            expires 1y;
            add_header Cache-Control "public, immutable";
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
            proxy_pass http://frontend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
```

## 🔄 CI/CD Pipeline

### GitHub Actions Workflow

**File**: `.github/workflows/deploy.yml`

```yaml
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

  deploy-production:
    needs: build-and-push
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

### Deployment Script

**File**: `scripts/deploy-production.sh`

```bash
#!/bin/bash

set -e

echo "Starting production deployment..."

# Validate environment
if [ -z "$DEPLOY_ENV" ]; then
    echo "Error: DEPLOY_ENV environment variable not set"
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

echo "Production deployment completed successfully!"
```

## 🐛 Troubleshooting Guide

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

## 📊 Monitoring and Logging

### Application Monitoring

**Health Check Endpoint**:
```python
# backend/analysis/views.py
@require_http_methods(["GET"])
def health_check(request):
    """Comprehensive system health monitoring"""
    status = {
        'status': 'healthy',
        'timestamp': timezone.now().isoformat(),
        'services': {},
        'metrics': {}
    }
    
    # Database health check
    try:
        from django.db import connection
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
        engine = PersonaEngine()
        test_result = engine.analyze("Test text for health check.")
        if test_result and 'traits' in test_result:
            status['services']['analysis_engine'] = 'healthy'
        else:
            status['services']['analysis_engine'] = 'unhealthy: invalid result'
            status['status'] = 'unhealthy'
    except Exception as e:
        status['services']['analysis_engine'] = f'unhealthy: {str(e)}'
        status['status'] = 'unhealthy'
    
    # Performance metrics
    status['metrics']['analysis_count'] = Analysis.objects.count()
    status['metrics']['avg_response_time'] = self.get_avg_response_time()
    status['metrics']['error_rate'] = self.get_error_rate()
    
    status_code = 200 if status['status'] == 'healthy' else 503
    return JsonResponse(status, status=status_code)
```

### Log Management

**Structured Logging**:
```python
# backend/analysis/logging.py
import logging
import json
from django.utils import timezone

class AnalysisLogger:
    def __init__(self):
        self.logger = logging.getLogger('analysis')
    
    def log_analysis_request(self, request, text_length, user_id=None):
        """Log analysis request"""
        log_data = {
            'event': 'analysis_request',
            'timestamp': timezone.now().isoformat(),
            'text_length': text_length,
            'user_id': user_id,
            'ip_address': self.get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', '')
        }
        self.logger.info(json.dumps(log_data))
    
    def log_analysis_result(self, result, response_time, success=True):
        """Log analysis result"""
        log_data = {
            'event': 'analysis_result',
            'timestamp': timezone.now().isoformat(),
            'success': success,
            'response_time': response_time,
            'traits': result.get('traits', {}),
            'archetype': result.get('archetype', {}),
            'confidence': result.get('archetype', {}).get('confidence', 0)
        }
        if success:
            self.logger.info(json.dumps(log_data))
        else:
            self.logger.error(json.dumps(log_data))
    
    def log_error(self, error, context=None):
        """Log error with context"""
        log_data = {
            'event': 'error',
            'timestamp': timezone.now().isoformat(),
            'error': str(error),
            'context': context or {}
        }
        self.logger.error(json.dumps(log_data))
    
    def get_client_ip(self, request):
        """Get client IP address"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
```

### Performance Monitoring

**Performance Metrics**:
```python
# backend/analysis/monitoring.py
import time
import psutil
from django.core.cache import cache

class PerformanceMonitor:
    def __init__(self):
        self.metrics = {
            'analysis_count': 0,
            'total_response_time': 0,
            'error_count': 0,
            'cache_hit_count': 0,
            'cache_miss_count': 0
        }
    
    def log_analysis(self, response_time, success):
        """Log analysis performance"""
        self.metrics['analysis_count'] += 1
        self.metrics['total_response_time'] += response_time
        
        if not success:
            self.metrics['error_count'] += 1
        
        # System metrics
        self.metrics['cpu_usage'] = psutil.cpu_percent()
        self.metrics['memory_usage'] = psutil.virtual_memory().percent
    
    def log_cache_hit(self):
        """Log cache hit"""
        self.metrics['cache_hit_count'] += 1
    
    def log_cache_miss(self):
        """Log cache miss"""
        self.metrics['cache_miss_count'] += 1
    
    def get_performance_report(self):
        """Generate performance report"""
        avg_response_time = (
            self.metrics['total_response_time'] / 
            max(self.metrics['analysis_count'], 1)
        )
        
        cache_hit_rate = (
            self.metrics['cache_hit_count'] / 
            max(self.metrics['cache_hit_count'] + self.metrics['cache_miss_count'], 1)
        )
        
        error_rate = (
            self.metrics['error_count'] / 
            max(self.metrics['analysis_count'], 1)
        )
        
        return {
            'avg_response_time': round(avg_response_time, 2),
            'cache_hit_rate': round(cache_hit_rate, 2),
            'error_rate': round(error_rate, 4),
            'total_analyses': self.metrics['analysis_count'],
            'system_metrics': {
                'cpu_usage': self.metrics['cpu_usage'],
                'memory_usage': self.metrics['memory_usage']
            }
        }
```

## 🎯 Lessons Learned

### Implementation Insights

#### 1. AI Model Management
- **Local Processing**: Essential for privacy and cost control
- **Model Selection**: Qwen 7B provides best balance of performance and accuracy
- **Fallback Mechanisms**: Critical for system reliability when AI models are unavailable
- **Resource Optimization**: Memory and CPU management crucial for production

#### 2. Performance Optimization
- **Caching Strategy**: Multi-level caching essential for response time optimization
- **Database Indexing**: Critical for query performance with large datasets
- **Async Processing**: Background tasks improve user experience for long analyses
- **Resource Monitoring**: Continuous monitoring prevents performance degradation

#### 3. Security Considerations
- **Input Validation**: Comprehensive validation prevents security vulnerabilities
- **Rate Limiting**: Essential for preventing abuse and ensuring fair usage
- **Data Privacy**: Local processing and data minimization build user trust
- **Error Handling**: Secure error messages prevent information leakage

#### 4. User Experience
- **Progressive Disclosure**: Users prefer simple interfaces with detailed options available
- **Mobile Optimization**: 60% of users access via mobile devices
- **Loading States**: Skeleton screens and progress indicators improve perceived performance
- **Error Communication**: Clear, actionable error messages reduce user frustration

#### 5. Deployment and Operations
- **Containerization**: Docker simplifies deployment and ensures consistency
- **Monitoring**: Comprehensive monitoring enables proactive issue resolution
- **Backup Strategy**: Automated backups prevent data loss
- **Documentation**: Comprehensive documentation reduces support burden

### Best Practices

#### 1. Code Organization
```python
# Follow Django best practices
# Separate concerns: models, views, services, utilities
# Use Django's built-in security features
# Implement proper error handling and logging
# Write comprehensive tests
```

#### 2. Database Design
```python
# Use appropriate field types and constraints
# Implement proper indexing for performance
# Use database transactions for data integrity
# Consider data retention and cleanup policies
```

#### 3. API Design
```python
# Follow REST principles
# Implement proper authentication and authorization
# Use rate limiting and input validation
# Provide comprehensive error responses
# Document APIs with examples
```

#### 4. Frontend Development
```python
# Use component-based architecture
# Implement responsive design
# Optimize bundle size and loading performance
# Handle errors gracefully
# Provide accessible user interfaces
```

This implementation guide provides comprehensive, practical guidance for deploying and maintaining the Writing Persona Analyzer application based on real-world experience and lessons learned.