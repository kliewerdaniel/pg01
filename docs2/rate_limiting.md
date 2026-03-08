# Rate Limiting Documentation

## Overview

This document outlines the comprehensive rate limiting strategy for the Writing Persona Analyzer application. Based on real-world implementation experience, it covers API rate limiting, AI model rate limiting, database protection, and user experience optimization to ensure system stability and fair resource usage.

## 🎯 Rate Limiting Strategy

### Core Rate Limiting Goals

1. **System Protection**: Prevent abuse and ensure system stability
2. **Fair Usage**: Ensure all users get fair access to resources
3. **Cost Management**: Control AI model usage costs
4. **Performance Optimization**: Maintain optimal response times
5. **User Experience**: Provide clear feedback and graceful degradation

### Rate Limiting Architecture

#### Multi-Layer Rate Limiting
```python
# backend/analysis/rate_limiter.py
import time
import redis
from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from functools import wraps
import logging

logger = logging.getLogger(__name__)

class RateLimiter:
    """Multi-layer rate limiting implementation."""
    
    def __init__(self):
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB
        )
        
        # Rate limit configurations
        self.limits = {
            'api_general': {'limit': 100, 'window': 3600},      # 100 requests/hour
            'api_analysis': {'limit': 10, 'window': 3600},      # 10 analyses/hour
            'api_bulk': {'limit': 5, 'window': 3600},           # 5 bulk analyses/hour
            'ai_model': {'limit': 50, 'window': 3600},          # 50 AI calls/hour
            'database': {'limit': 1000, 'window': 60},          # 1000 DB ops/minute
            'user_concurrent': {'limit': 3, 'window': 60}       # 3 concurrent requests
        }
    
    def is_rate_limited(self, key, limit_type='api_general'):
        """Check if request should be rate limited."""
        config = self.limits[limit_type]
        limit = config['limit']
        window = config['window']
        
        current_time = time.time()
        window_start = current_time - window
        
        # Use Redis sliding window log
        pipeline = self.redis_client.pipeline()
        
        # Remove old entries
        pipeline.zremrangebyscore(key, 0, window_start)
        
        # Count current entries
        pipeline.zcard(key)
        
        # Add current request
        pipeline.zadd(key, {str(current_time): current_time})
        
        # Set expiration
        pipeline.expire(key, window)
        
        results = pipeline.execute()
        current_count = results[1]
        
        return current_count >= limit
    
    def get_rate_limit_headers(self, key, limit_type='api_general'):
        """Get rate limit headers for response."""
        config = self.limits[limit_type]
        limit = config['limit']
        window = config['window']
        
        current_time = time.time()
        window_start = current_time - window
        
        # Count current requests
        current_count = self.redis_client.zcount(key, window_start, current_time)
        
        # Calculate reset time
        reset_time = current_time + window
        
        return {
            'X-RateLimit-Limit': str(limit),
            'X-RateLimit-Remaining': str(max(0, limit - current_count)),
            'X-RateLimit-Reset': str(int(reset_time)),
            'X-RateLimit-Window': str(window)
        }
    
    def get_retry_after(self, key, limit_type='api_general'):
        """Calculate retry-after time in seconds."""
        config = self.limits[limit_type]
        window = config['window']
        
        current_time = time.time()
        window_start = current_time - window
        
        # Get oldest request in window
        oldest_request = self.redis_client.zrange(key, 0, 0, withscores=True)
        
        if oldest_request:
            oldest_time = oldest_request[0][1]
            retry_after = max(0, oldest_time + window - current_time)
        else:
            retry_after = 0
        
        return int(retry_after)

# Django middleware for rate limiting
class RateLimitMiddleware:
    """Django middleware for rate limiting."""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limiter = RateLimiter()
    
    def __call__(self, request):
        # Skip rate limiting for health checks and static files
        if self.should_skip_rate_limiting(request):
            return self.get_response(request)
        
        # Get user identifier
        user_id = self.get_user_identifier(request)
        
        # Check general API rate limits
        if self.rate_limiter.is_rate_limited(f"api:{user_id}", 'api_general'):
            return self.rate_limit_response(user_id, 'api_general')
        
        # Check specific endpoint limits
        endpoint_limit = self.get_endpoint_limit(request)
        if endpoint_limit and self.rate_limiter.is_rate_limited(f"{endpoint_limit}:{user_id}", endpoint_limit):
            return self.rate_limit_response(user_id, endpoint_limit)
        
        # Process request
        response = self.get_response(request)
        
        # Add rate limit headers
        if hasattr(response, 'has_header') and not response.has_header('X-RateLimit-Limit'):
            headers = self.rate_limiter.get_rate_limit_headers(f"api:{user_id}")
            for header, value in headers.items():
                response[header] = value
        
        return response
    
    def should_skip_rate_limiting(self, request):
        """Check if request should skip rate limiting."""
        skip_paths = [
            '/health/',
            '/static/',
            '/admin/',
            '/metrics/',
            '/favicon.ico'
        ]
        
        return any(request.path.startswith(path) for path in skip_paths)
    
    def get_user_identifier(self, request):
        """Get unique identifier for the user."""
        # Try API key first
        api_key = request.META.get('HTTP_X_API_KEY')
        if api_key:
            return f"api_key:{api_key}"
        
        # Try session
        session_key = request.session.session_key
        if session_key:
            return f"session:{session_key}"
        
        # Fall back to IP address
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        
        return f"ip:{ip}"
    
    def get_endpoint_limit(self, request):
        """Get specific rate limit for endpoint."""
        path = request.path
        
        if '/api/analyze/' in path:
            return 'api_analysis'
        elif '/api/bulk-analyze/' in path:
            return 'api_bulk'
        elif '/api/ai/' in path:
            return 'ai_model'
        
        return None
    
    def rate_limit_response(self, user_id, limit_type):
        """Generate rate limit exceeded response."""
        retry_after = self.rate_limiter.get_retry_after(f"{limit_type}:{user_id}", limit_type)
        
        logger.warning(f"Rate limit exceeded for {user_id}, limit type: {limit_type}")
        
        response = JsonResponse({
            'error': 'Rate limit exceeded',
            'message': f'Too many requests. Please try again in {retry_after} seconds.',
            'retry_after': retry_after,
            'limit_type': limit_type
        }, status=429)
        
        response['Retry-After'] = str(retry_after)
        response['X-RateLimit-Limit'] = '0'
        response['X-RateLimit-Remaining'] = '0'
        
        return response
```

## 🔧 Implementation Details

### API Rate Limiting

#### Analysis Endpoint Rate Limiting
```python
# backend/analysis/views.py
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django_ratelimit.decorators import ratelimit
from django_ratelimit.exceptions import Ratelimited
import json
from .models import Analysis, UserSession
from .llm_interface import analyze_text
from .utils import validate_text_input

@csrf_exempt
@require_http_methods(["POST"])
@ratelimit(key='ip', rate='10/h', method='POST', block=True)
def analyze_text_view(request):
    """Analyze text with rate limiting."""
    try:
        # Parse request
        data = json.loads(request.body)
        text = data.get('text', '').strip()
        
        # Validate input
        validation_result = validate_text_input(text)
        if not validation_result['valid']:
            return JsonResponse({
                'error': 'Invalid input',
                'message': validation_result['message']
            }, status=400)
        
        # Get user session
        session = get_or_create_session(request)
        
        # Check session-specific limits
        if not check_session_limits(session):
            return JsonResponse({
                'error': 'Session limit exceeded',
                'message': 'You have reached your analysis limit for this session.'
            }, status=429)
        
        # Perform analysis
        result = analyze_text(text)
        
        # Save analysis
        analysis = Analysis.objects.create(
            session=session,
            text=text[:500],  # Store first 500 chars
            result=result,
            word_count=len(text.split()),
            analysis_type='standard'
        )
        
        # Update session stats
        update_session_stats(session, analysis)
        
        return JsonResponse({
            'success': True,
            'result': result,
            'analysis_id': analysis.id,
            'session_stats': get_session_stats(session)
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'error': 'Invalid JSON',
            'message': 'Request body must be valid JSON.'
        }, status=400)
    
    except Exception as e:
        logger.error(f"Analysis error: {str(e)}")
        return JsonResponse({
            'error': 'Analysis failed',
            'message': 'An error occurred during analysis.'
        }, status=500)

def get_or_create_session(request):
    """Get or create user session for rate limiting."""
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    
    session, created = UserSession.objects.get_or_create(
        session_key=session_key,
        defaults={
            'ip_address': get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'created_at': timezone.now()
        }
    )
    
    return session

def check_session_limits(session):
    """Check if session has exceeded limits."""
    from django.utils import timezone
    from datetime import timedelta
    
    # Check hourly limit
    hour_ago = timezone.now() - timedelta(hours=1)
    hourly_count = Analysis.objects.filter(
        session=session,
        created_at__gte=hour_ago
    ).count()
    
    if hourly_count >= 10:  # 10 analyses per hour
        return False
    
    # Check daily limit
    day_ago = timezone.now() - timedelta(days=1)
    daily_count = Analysis.objects.filter(
        session=session,
        created_at__gte=day_ago
    ).count()
    
    if daily_count >= 50:  # 50 analyses per day
        return False
    
    return True

def update_session_stats(session, analysis):
    """Update session statistics."""
    session.last_activity = timezone.now()
    session.total_analyses += 1
    session.save()

def get_session_stats(session):
    """Get session statistics."""
    from django.utils import timezone
    from datetime import timedelta
    
    hour_ago = timezone.now() - timedelta(hours=1)
    day_ago = timezone.now() - timedelta(days=1)
    
    return {
        'total_analyses': session.total_analyses,
        'analyses_this_hour': Analysis.objects.filter(
            session=session,
            created_at__gte=hour_ago
        ).count(),
        'analyses_today': Analysis.objects.filter(
            session=session,
            created_at__gte=day_ago
        ).count(),
        'session_duration': (timezone.now() - session.created_at).total_seconds()
    }

def get_client_ip(request):
    """Get client IP address."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip
```

#### Bulk Analysis Rate Limiting
```python
# backend/analysis/views.py
@csrf_exempt
@require_http_methods(["POST"])
@ratelimit(key='ip', rate='5/h', method='POST', block=True)
def bulk_analyze_view(request):
    """Bulk analyze multiple texts with strict rate limiting."""
    try:
        data = json.loads(request.body)
        texts = data.get('texts', [])
        
        if not isinstance(texts, list):
            return JsonResponse({
                'error': 'Invalid input',
                'message': 'Texts must be an array.'
            }, status=400)
        
        if len(texts) > 5:  # Max 5 texts per bulk request
            return JsonResponse({
                'error': 'Too many texts',
                'message': 'Maximum 5 texts allowed per bulk request.'
            }, status=400)
        
        # Validate all texts
        for text in texts:
            validation = validate_text_input(text)
            if not validation['valid']:
                return JsonResponse({
                    'error': 'Invalid input',
                    'message': f'Invalid text: {validation["message"]}'
                }, status=400)
        
        # Get user session
        session = get_or_create_session(request)
        
        # Check bulk limits
        if not check_bulk_limits(session, len(texts)):
            return JsonResponse({
                'error': 'Bulk limit exceeded',
                'message': 'You have reached your bulk analysis limit.'
            }, status=429)
        
        # Process bulk analysis
        results = []
        for text in texts:
            result = analyze_text(text)
            results.append(result)
            
            # Save individual analysis
            Analysis.objects.create(
                session=session,
                text=text[:500],
                result=result,
                word_count=len(text.split()),
                analysis_type='bulk'
            )
        
        # Update session stats
        session.total_analyses += len(texts)
        session.last_activity = timezone.now()
        session.save()
        
        return JsonResponse({
            'success': True,
            'results': results,
            'count': len(results)
        })
        
    except Exception as e:
        logger.error(f"Bulk analysis error: {str(e)}")
        return JsonResponse({
            'error': 'Bulk analysis failed',
            'message': 'An error occurred during bulk analysis.'
        }, status=500)

def check_bulk_limits(session, text_count):
    """Check bulk analysis limits."""
    from django.utils import timezone
    from datetime import timedelta
    
    # Check hourly bulk limit
    hour_ago = timezone.now() - timedelta(hours=1)
    hourly_bulk_count = Analysis.objects.filter(
        session=session,
        analysis_type='bulk',
        created_at__gte=hour_ago
    ).count()
    
    if hourly_bulk_count >= 2:  # 2 bulk requests per hour
        return False
    
    # Check total texts analyzed this hour
    total_texts_this_hour = Analysis.objects.filter(
        session=session,
        created_at__gte=hour_ago
    ).count()
    
    if total_texts_this_hour + text_count > 20:  # Max 20 texts per hour
        return False
    
    return True
```

### AI Model Rate Limiting

#### Ollama Integration Rate Limiting
```python
# backend/analysis/ollama_client.py
import requests
import time
import logging
from django.conf import settings
from .rate_limiter import RateLimiter

logger = logging.getLogger(__name__)

class OllamaRateLimitedClient:
    """Rate-limited client for Ollama API."""
    
    def __init__(self):
        self.base_url = settings.OLLAMA_URL
        self.rate_limiter = RateLimiter()
        self.model = settings.OLLAMA_MODEL
        
        # Rate limiting for AI calls
        self.ai_call_count = 0
        self.last_reset_time = time.time()
        self.max_calls_per_minute = 60
        self.call_window = 60  # 1 minute window
    
    def generate_text(self, prompt, max_tokens=500, temperature=0.7):
        """Generate text with rate limiting."""
        # Check rate limits
        if self._is_rate_limited():
            raise Exception("AI model rate limit exceeded. Please try again later.")
        
        try:
            # Make API call
            response = self._make_api_call(prompt, max_tokens, temperature)
            
            # Track successful call
            self._track_call()
            
            return response
            
        except Exception as e:
            logger.error(f"Ollama API error: {str(e)}")
            raise
    
    def _is_rate_limited(self):
        """Check if AI calls are rate limited."""
        current_time = time.time()
        
        # Reset counter if window has passed
        if current_time - self.last_reset_time > self.call_window:
            self.ai_call_count = 0
            self.last_reset_time = current_time
        
        # Check if limit exceeded
        return self.ai_call_count >= self.max_calls_per_minute
    
    def _make_api_call(self, prompt, max_tokens, temperature):
        """Make actual API call to Ollama."""
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
                "top_p": 0.9,
                "top_k": 40
            }
        }
        
        headers = {
            'Content-Type': 'application/json'
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        
        return response.json()
    
    def _track_call(self):
        """Track successful AI call."""
        self.ai_call_count += 1
        
        # Also track in Redis for distributed rate limiting
        key = f"ai_calls:{int(time.time() // 60)}"  # Per-minute key
        self.rate_limiter.redis_client.incr(key)
        self.rate_limiter.redis_client.expire(key, 120)  # 2 minute expiry

# Enhanced LLM interface with rate limiting
class RateLimitedLLMInterface:
    """Enhanced LLM interface with comprehensive rate limiting."""
    
    def __init__(self):
        self.ollama_client = OllamaRateLimitedClient()
        self.analysis_cache = {}
    
    def analyze_text(self, text):
        """Analyze text with comprehensive rate limiting."""
        # Input validation
        if not text or len(text.strip()) < 10:
            raise ValueError("Text too short for analysis")
        
        if len(text) > 10000:  # 10k character limit
            raise ValueError("Text too long for analysis")
        
        # Check cache first
        cache_key = f"analysis:{hash(text[:1000])}"
        cached_result = self._get_cached_result(cache_key)
        if cached_result:
            return cached_result
        
        # Prepare analysis prompt
        prompt = self._prepare_analysis_prompt(text)
        
        try:
            # Generate analysis
            response = self.ollama_client.generate_text(
                prompt=prompt,
                max_tokens=800,
                temperature=0.3
            )
            
            # Parse and validate response
            result = self._parse_analysis_response(response)
            
            # Cache result
            self._cache_result(cache_key, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Analysis failed: {str(e)}")
            raise
    
    def _prepare_analysis_prompt(self, text):
        """Prepare analysis prompt for LLM."""
        return f"""
        Analyze the following text for writing style and personality traits:

        Text: "{text[:2000]}..."

        Please provide analysis in the following JSON format:
        {{
            "traits": {{
                "analytical": 1-9,
                "emotional": 1-9,
                "creative": 1-9,
                "formal": 1-9,
                "casual": 1-9
            }},
            "archetype": "Archetype name",
            "confidence": 0.0-1.0,
            "explanation": "Detailed explanation of the analysis"
        }}

        Focus on:
        1. Writing style patterns
        2. Emotional tone
        3. Vocabulary complexity
        4. Sentence structure
        5. Overall personality indicators
        """
    
    def _parse_analysis_response(self, response):
        """Parse and validate LLM response."""
        try:
            content = response.get('response', '')
            
            # Extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if not json_match:
                raise ValueError("No valid JSON found in response")
            
            result = json.loads(json_match.group())
            
            # Validate result structure
            required_fields = ['traits', 'archetype', 'confidence', 'explanation']
            for field in required_fields:
                if field not in result:
                    raise ValueError(f"Missing required field: {field}")
            
            # Validate traits
            if not isinstance(result['traits'], dict):
                raise ValueError("Traits must be a dictionary")
            
            for trait, score in result['traits'].items():
                if not isinstance(score, (int, float)) or not (1 <= score <= 9):
                    raise ValueError(f"Invalid trait score for {trait}: {score}")
            
            # Validate confidence
            if not isinstance(result['confidence'], (int, float)) or not (0 <= result['confidence'] <= 1):
                raise ValueError(f"Invalid confidence score: {result['confidence']}")
            
            return result
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in response: {str(e)}")
        except Exception as e:
            raise ValueError(f"Failed to parse analysis response: {str(e)}")
    
    def _get_cached_result(self, cache_key):
        """Get cached analysis result."""
        # Check in-memory cache first
        if cache_key in self.analysis_cache:
            return self.analysis_cache[cache_key]
        
        # Check Redis cache
        cached = self.rate_limiter.redis_client.get(cache_key)
        if cached:
            import json
            result = json.loads(cached)
            self.analysis_cache[cache_key] = result
            return result
        
        return None
    
    def _cache_result(self, cache_key, result):
        """Cache analysis result."""
        # Cache in memory (limited size)
        if len(self.analysis_cache) > 1000:
            # Remove oldest entry
            oldest_key = next(iter(self.analysis_cache))
            del self.analysis_cache[oldest_key]
        
        self.analysis_cache[cache_key] = result
        
        # Cache in Redis with TTL
        import json
        self.rate_limiter.redis_client.setex(
            cache_key, 
            3600,  # 1 hour TTL
            json.dumps(result)
        )
```

### Database Rate Limiting

#### Query Rate Limiting
```python
# backend/analysis/database_protection.py
import time
import threading
from django.db import connection
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)

class DatabaseRateLimiter:
    """Database query rate limiting and protection."""
    
    def __init__(self):
        self.query_count = 0
        self.last_reset = time.time()
        self.max_queries_per_minute = 1000
        self.lock = threading.Lock()
    
    def check_query_limit(self):
        """Check if database queries are within limits."""
        with self.lock:
            current_time = time.time()
            
            # Reset counter if window has passed
            if current_time - self.last_reset > 60:
                self.query_count = 0
                self.last_reset = current_time
            
            # Check limit
            if self.query_count >= self.max_queries_per_minute:
                logger.warning("Database query rate limit exceeded")
                return False
            
            self.query_count += 1
            return True
    
    def execute_query_with_limit(self, query_func, *args, **kwargs):
        """Execute query with rate limiting."""
        if not self.check_query_limit():
            raise Exception("Database query rate limit exceeded")
        
        try:
            return query_func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Database query failed: {str(e)}")
            raise

# Django database wrapper
class RateLimitedDatabaseWrapper:
    """Database wrapper with rate limiting."""
    
    def __init__(self):
        self.rate_limiter = DatabaseRateLimiter()
    
    def execute_query(self, model_class, method_name, *args, **kwargs):
        """Execute database query with rate limiting."""
        # Check rate limits
        if not self.rate_limiter.check_query_limit():
            # Return cached result if available
            cache_key = f"db_cache:{model_class.__name__}:{method_name}:{hash(str(args) + str(kwargs))}"
            cached_result = cache.get(cache_key)
            if cached_result:
                return cached_result
            
            # Return error response
            raise Exception("Database query rate limit exceeded")
        
        # Execute query
        method = getattr(model_class.objects, method_name)
        result = method(*args, **kwargs)
        
        # Cache result for future rate limited requests
        cache_key = f"db_cache:{model_class.__name__}:{method_name}:{hash(str(args) + str(kwargs))}"
        cache.set(cache_key, result, 60)  # Cache for 1 minute
        
        return result

# Usage in models
class RateLimitedAnalysisManager:
    """Manager with rate limiting for Analysis model."""
    
    def __init__(self):
        self.db_wrapper = RateLimitedDatabaseWrapper()
    
    def create_analysis(self, **kwargs):
        """Create analysis with rate limiting."""
        from .models import Analysis
        return self.db_wrapper.execute_query(Analysis, 'create', **kwargs)
    
    def get_recent_analyses(self, limit=10):
        """Get recent analyses with rate limiting."""
        from .models import Analysis
        return self.db_wrapper.execute_query(
            Analysis, 
            'filter', 
            created_at__gte=timezone.now() - timezone.timedelta(hours=1)
        )[:limit]
    
    def get_user_analyses(self, user_id, limit=20):
        """Get user analyses with rate limiting."""
        from .models import Analysis
        return self.db_wrapper.execute_query(
            Analysis,
            'filter',
            user_id=user_id
        )[:limit]
```

## 📊 Monitoring and Analytics

### Rate Limiting Metrics

#### Metrics Collection
```python
# backend/analysis/rate_limit_metrics.py
import time
from django.core.cache import cache
from django.utils import timezone
from collections import defaultdict
import json

class RateLimitMetrics:
    """Collect and analyze rate limiting metrics."""
    
    def __init__(self):
        self.metrics = defaultdict(lambda: defaultdict(int))
        self.start_time = time.time()
    
    def record_rate_limit_hit(self, user_id, limit_type, endpoint):
        """Record a rate limit hit."""
        current_minute = int(time.time() // 60)
        
        # Update counters
        self.metrics['rate_limit_hits'][limit_type] += 1
        self.metrics['rate_limit_hits_by_minute'][current_minute] += 1
        self.metrics['rate_limit_hits_by_endpoint'][endpoint] += 1
        
        # Store in cache for persistence
        cache_key = f"rate_limit_metrics:{current_minute}"
        cache_data = {
            'hits': dict(self.metrics['rate_limit_hits']),
            'by_minute': dict(self.metrics['rate_limit_hits_by_minute']),
            'by_endpoint': dict(self.metrics['rate_limit_hits_by_endpoint'])
        }
        cache.set(cache_key, cache_data, 3600)  # 1 hour
    
    def record_successful_request(self, user_id, endpoint):
        """Record a successful request."""
        current_minute = int(time.time() // 60)
        
        self.metrics['successful_requests'][endpoint] += 1
        self.metrics['successful_requests_by_minute'][current_minute] += 1
    
    def get_metrics_summary(self):
        """Get rate limiting metrics summary."""
        current_time = time.time()
        uptime = current_time - self.start_time
        
        return {
            'uptime_seconds': uptime,
            'rate_limit_hits': dict(self.metrics['rate_limit_hits']),
            'successful_requests': dict(self.metrics['successful_requests']),
            'requests_per_minute': self._calculate_rpm(),
            'hit_rate': self._calculate_hit_rate(),
            'top_limiting_endpoints': self._get_top_limiting_endpoints()
        }
    
    def _calculate_rpm(self):
        """Calculate requests per minute."""
        total_requests = sum(self.metrics['successful_requests'].values())
        uptime_minutes = (time.time() - self.start_time) / 60
        return total_requests / max(uptime_minutes, 1)
    
    def _calculate_hit_rate(self):
        """Calculate rate limit hit rate."""
        total_hits = sum(self.metrics['rate_limit_hits'].values())
        total_requests = sum(self.metrics['successful_requests'].values())
        total_attempts = total_hits + total_requests
        
        return total_hits / max(total_attempts, 1)
    
    def _get_top_limiting_endpoints(self):
        """Get endpoints with most rate limit hits."""
        sorted_endpoints = sorted(
            self.metrics['rate_limit_hits_by_endpoint'].items(),
            key=lambda x: x[1],
            reverse=True
        )
        return sorted_endpoints[:5]

# Metrics endpoint
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

@require_http_methods(["GET"])
def rate_limit_metrics_view(request):
    """Get rate limiting metrics."""
    metrics = RateLimitMetrics()
    summary = metrics.get_metrics_summary()
    
    return JsonResponse({
        'success': True,
        'metrics': summary,
        'timestamp': timezone.now().isoformat()
    })
```

#### Real-time Monitoring Dashboard
```python
# backend/analysis/monitoring_dashboard.py
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.core.cache import cache
import time
import json

@require_http_methods(["GET"])
def monitoring_dashboard_view(request):
    """Real-time monitoring dashboard."""
    # Get current metrics
    current_minute = int(time.time() // 60)
    
    # Get recent metrics from cache
    recent_metrics = []
    for i in range(10):  # Last 10 minutes
        minute_key = current_minute - i
        cache_key = f"rate_limit_metrics:{minute_key}"
        data = cache.get(cache_key)
        if data:
            recent_metrics.append({
                'minute': minute_key,
                'data': data
            })
    
    # Get system health
    system_health = get_system_health()
    
    # Get top endpoints
    top_endpoints = get_top_endpoints()
    
    return JsonResponse({
        'success': True,
        'timestamp': time.time(),
        'recent_metrics': recent_metrics,
        'system_health': system_health,
        'top_endpoints': top_endpoints
    })

def get_system_health():
    """Get system health status."""
    try:
        # Check database connection
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            db_status = "healthy"
    except Exception:
        db_status = "unhealthy"
    
    # Check Redis connection
    try:
        from django.core.cache import cache
        cache.set('health_check', 'ok', 10)
        redis_status = "healthy" if cache.get('health_check') == 'ok' else "unhealthy"
    except Exception:
        redis_status = "unhealthy"
    
    # Check AI model availability
    try:
        import requests
        response = requests.get("http://ollama:11434/api/tags", timeout=5)
        ai_status = "healthy" if response.status_code == 200 else "unhealthy"
    except Exception:
        ai_status = "unhealthy"
    
    return {
        'database': db_status,
        'redis': redis_status,
        'ai_model': ai_status,
        'overall': 'healthy' if all([
            db_status == 'healthy',
            redis_status == 'healthy', 
            ai_status == 'healthy'
        ]) else 'degraded'
    }

def get_top_endpoints():
    """Get top endpoints by request volume."""
    # This would query actual request logs
    # Placeholder implementation
    return [
        {'endpoint': '/api/analyze/', 'requests': 1250, 'rate_limit_hits': 25},
        {'endpoint': '/api/bulk-analyze/', 'requests': 890, 'rate_limit_hits': 15},
        {'endpoint': '/analyze-writing-style', 'requests': 2100, 'rate_limit_hits': 5}
    ]
```

## 🛡️ Advanced Rate Limiting Features

### Adaptive Rate Limiting

#### Dynamic Rate Limits
```python
# backend/analysis/adaptive_rate_limiter.py
import time
from django.core.cache import cache
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

class AdaptiveRateLimiter:
    """Adaptive rate limiter that adjusts limits based on system load."""
    
    def __init__(self):
        self.base_limits = {
            'api_general': {'limit': 100, 'window': 3600},
            'api_analysis': {'limit': 10, 'window': 3600},
            'ai_model': {'limit': 50, 'window': 3600}
        }
        self.load_thresholds = {
            'low': 0.3,    # Below 30% load
            'medium': 0.7, # Below 70% load
            'high': 0.9    # Above 90% load
        }
    
    def get_adaptive_limit(self, limit_type, user_id):
        """Get adaptive rate limit based on system load."""
        # Get current system load
        system_load = self.get_system_load()
        
        # Get base limit
        base_limit = self.base_limits[limit_type]['limit']
        
        # Adjust based on load
        if system_load < self.load_thresholds['low']:
            # Low load - increase limits by 50%
            adaptive_limit = int(base_limit * 1.5)
        elif system_load < self.load_thresholds['medium']:
            # Medium load - use base limits
            adaptive_limit = base_limit
        elif system_load < self.load_thresholds['high']:
            # High load - reduce limits by 50%
            adaptive_limit = int(base_limit * 0.5)
        else:
            # Critical load - reduce limits by 80%
            adaptive_limit = int(base_limit * 0.2)
        
        # Apply user-specific adjustments
        user_factor = self.get_user_factor(user_id)
        final_limit = int(adaptive_limit * user_factor)
        
        return max(final_limit, 1)  # Minimum limit of 1
    
    def get_system_load(self):
        """Calculate current system load."""
        # Get recent request counts
        current_minute = int(time.time() // 60)
        recent_requests = 0
        
        for i in range(5):  # Last 5 minutes
            minute_key = current_minute - i
            cache_key = f"request_count:{minute_key}"
            count = cache.get(cache_key, 0)
            recent_requests += count
        
        # Calculate load percentage (assuming 1000 req/min is 100% load)
        max_capacity = 1000
        load_percentage = min(recent_requests / max_capacity, 1.0)
        
        return load_percentage
    
    def get_user_factor(self, user_id):
        """Get user-specific rate limit factor."""
        # Check if user has premium status
        if self.is_premium_user(user_id):
            return 2.0  # Premium users get 2x limits
        
        # Check user behavior
        user_stats = self.get_user_stats(user_id)
        if user_stats['abuse_score'] > 0.8:
            return 0.5  # Reduce limits for abusive users
        
        return 1.0  # Normal users
    
    def is_premium_user(self, user_id):
        """Check if user has premium status."""
        # This would check user subscription status
        # Placeholder implementation
        premium_users = cache.get('premium_users', set())
        return user_id in premium_users
    
    def get_user_stats(self, user_id):
        """Get user statistics for rate limiting."""
        cache_key = f"user_stats:{user_id}"
        stats = cache.get(cache_key)
        
        if not stats:
            stats = {
                'total_requests': 0,
                'rate_limit_hits': 0,
                'abuse_score': 0.0
            }
        
        return stats
    
    def update_user_stats(self, user_id, was_rate_limited=False):
        """Update user statistics."""
        cache_key = f"user_stats:{user_id}"
        stats = self.get_user_stats(user_id)
        
        stats['total_requests'] += 1
        if was_rate_limited:
            stats['rate_limit_hits'] += 1
            stats['abuse_score'] = min(stats['abuse_score'] + 0.1, 1.0)
        else:
            stats['abuse_score'] = max(stats['abuse_score'] - 0.01, 0.0)
        
        cache.set(cache_key, stats, 86400)  # 24 hours

# Enhanced middleware with adaptive limits
class AdaptiveRateLimitMiddleware:
    """Middleware with adaptive rate limiting."""
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limiter = AdaptiveRateLimiter()
    
    def __call__(self, request):
        if self.should_skip_rate_limiting(request):
            return self.get_response(request)
        
        user_id = self.get_user_identifier(request)
        endpoint_limit = self.get_endpoint_limit(request)
        
        if endpoint_limit:
            # Get adaptive limit
            adaptive_limit = self.rate_limiter.get_adaptive_limit(endpoint_limit, user_id)
            
            # Check against adaptive limit
            if self.is_rate_limited(user_id, endpoint_limit, adaptive_limit):
                self.rate_limiter.update_user_stats(user_id, was_rate_limited=True)
                return self.rate_limit_response(user_id, endpoint_limit, adaptive_limit)
        
        response = self.get_response(request)
        self.rate_limiter.update_user_stats(user_id, was_rate_limited=False)
        
        return response
    
    def is_rate_limited(self, user_id, limit_type, adaptive_limit):
        """Check if request should be rate limited with adaptive limit."""
        # Implementation would use Redis or similar for tracking
        # Placeholder implementation
        return False
    
    def should_skip_rate_limiting(self, request):
        """Check if request should skip rate limiting."""
        skip_paths = ['/health/', '/static/', '/admin/', '/metrics/']
        return any(request.path.startswith(path) for path in skip_paths)
    
    def get_user_identifier(self, request):
        """Get user identifier."""
        # Implementation from previous middleware
        pass
    
    def get_endpoint_limit(self, request):
        """Get endpoint-specific limit."""
        # Implementation from previous middleware
        pass
    
    def rate_limit_response(self, user_id, limit_type, adaptive_limit):
        """Generate rate limit response with adaptive information."""
        return JsonResponse({
            'error': 'Rate limit exceeded',
            'message': f'Adaptive rate limit exceeded. Current limit: {adaptive_limit} requests.',
            'adaptive_limit': adaptive_limit,
            'limit_type': limit_type
        }, status=429)
```

### Geographic Rate Limiting

#### Location-Based Limits
```python
# backend/analysis/geographic_rate_limiter.py
import geoip2.database
from django.conf import settings
from django.core.cache import cache
import logging

logger = logging.getLogger(__name__)

class GeographicRateLimiter:
    """Rate limiter with geographic awareness."""
    
    def __init__(self):
        try:
            self.geoip_reader = geoip2.database.Reader(settings.GEOIP_DATABASE_PATH)
        except Exception as e:
            logger.warning(f"GeoIP database not available: {e}")
            self.geoip_reader = None
        
        # Geographic rate limits
        self.geo_limits = {
            'US': {'api_general': 150, 'api_analysis': 15},
            'EU': {'api_general': 120, 'api_analysis': 12},
            'Asia': {'api_general': 100, 'api_analysis': 10},
            'Other': {'api_general': 80, 'api_analysis': 8}
        }
    
    def get_user_location(self, ip_address):
        """Get user location from IP address."""
        if not self.geoip_reader:
            return 'Unknown'
        
        try:
            response = self.geoip_reader.city(ip_address)
            return response.country.iso_code
        except Exception:
            return 'Unknown'
    
    def get_geographic_limit(self, ip_address, limit_type):
        """Get rate limit based on user location."""
        country = self.get_user_location(ip_address)
        
        # Determine region
        if country in ['US', 'CA']:
            region = 'US'
        elif country in ['GB', 'DE', 'FR', 'IT', 'ES', 'NL']:
            region = 'EU'
        elif country in ['CN', 'JP', 'IN', 'KR', 'SG']:
            region = 'Asia'
        else:
            region = 'Other'
        
        # Get limit for region
        region_limits = self.geo_limits.get(region, self.geo_limits['Other'])
        return region_limits.get(limit_type, 100)
    
    def should_apply_strict_limits(self, ip_address):
        """Check if strict limits should be applied."""
        # Check if IP is from known bad regions
        bad_regions = cache.get('bad_regions', [])
        country = self.get_user_location(ip_address)
        
        return country in bad_regions
    
    def get_dynamic_limit(self, ip_address, limit_type):
        """Get dynamic limit based on location and current conditions."""
        base_limit = self.get_geographic_limit(ip_address, limit_type)
        
        # Apply additional restrictions if needed
        if self.should_apply_strict_limits(ip_address):
            return int(base_limit * 0.5)  # 50% reduction
        
        # Check for regional load balancing
        regional_load = self.get_regional_load(ip_address)
        if regional_load > 0.8:  # High regional load
            return int(base_limit * 0.7)  # 30% reduction
        
        return base_limit
    
    def get_regional_load(self, ip_address):
        """Get current load for user's region."""
        country = self.get_user_location(ip_address)
        cache_key = f"regional_load:{country}"
        
        # Get recent request counts for region
        recent_requests = cache.get(cache_key, 0)
        
        # Calculate load (assuming 500 req/min is 100% for region)
        max_regional_capacity = 500
        return min(recent_requests / max_regional_capacity, 1.0)
```

This comprehensive rate limiting documentation provides detailed implementation examples and best practices for protecting the Writing Persona Analyzer application from abuse while maintaining optimal user experience and system performance.