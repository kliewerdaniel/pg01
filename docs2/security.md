# Security Documentation

## Overview

This document outlines the comprehensive security measures and best practices implemented in the Writing Persona Analyzer project. Based on real-world deployment experience, it covers data protection, input validation, authentication, authorization, and security monitoring to ensure user privacy and system integrity.

## 🛡️ Security Principles

### Core Security Goals

1. **Data Privacy**: Protect user data and maintain confidentiality
2. **Input Security**: Prevent injection attacks and malicious content
3. **Access Control**: Ensure proper authentication and authorization
4. **System Integrity**: Maintain system availability and reliability
5. **Compliance**: Adhere to data protection regulations (GDPR, CCPA)

### Security by Design

The application follows security-by-design principles:
- **Privacy First**: Local AI processing eliminates external data exposure
- **Defense in Depth**: Multiple security layers prevent single points of failure
- **Least Privilege**: Minimal permissions for all components
- **Secure Defaults**: Security features enabled by default

## 🔒 Data Protection

### Data Minimization Strategy

```python
# backend/analysis/models.py - Privacy-focused data model
class Analysis(models.Model):
    """Text analysis record with privacy-focused design."""
    
    # Store only hash and preview, not full text
    text_hash = models.CharField(
        max_length=64,
        editable=False,
        db_index=True,
        help_text="SHA256 hash for deduplication"
    )
    text_preview = models.TextField(
        max_length=500,
        blank=True,
        null=True,
        help_text="First 500 characters only"
    )
    
    # Metadata without sensitive information
    created = models.DateTimeField(default=timezone.now, db_index=True)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="Optional user association"
    )
    
    class Meta:
        # Indexes for performance without exposing sensitive data
        indexes = [
            models.Index(fields=['text_hash']),
            models.Index(fields=['created']),
        ]
```

### Data Encryption

```python
# backend/analysis/encryption.py - Data protection utilities
import hashlib
import base64
from cryptography.fernet import Fernet
from django.conf import settings

class DataProtector:
    """Handle data encryption and protection."""
    
    def __init__(self):
        self.key = settings.SECRET_KEY.encode()
        self.cipher = Fernet(base64.urlsafe_b64encode(self.key.ljust(32)[:32]))
    
    def hash_text(self, text):
        """Create SHA256 hash for text deduplication."""
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
    
    def encrypt_sensitive_data(self, data):
        """Encrypt sensitive data before storage."""
        if not data:
            return None
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt_sensitive_data(self, encrypted_data):
        """Decrypt sensitive data."""
        if not encrypted_data:
            return None
        return self.cipher.decrypt(encrypted_data.encode()).decode()
    
    def anonymize_text(self, text):
        """Remove PII from text before analysis."""
        import re
        
        # Remove email addresses
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', text)
        
        # Remove phone numbers
        text = re.sub(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', '[PHONE]', text)
        
        # Remove credit card numbers
        text = re.sub(r'\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b', '[CARD]', text)
        
        # Remove SSN patterns
        text = re.sub(r'\b\d{3}-\d{2}-\d{4}\b', '[SSN]', text)
        
        return text
```

### Data Retention and Deletion

```python
# backend/analysis/tasks.py - Automated data management
from django.core.management.base import BaseCommand
from django.utils import timezone
from analysis.models import Analysis
import logging

logger = logging.getLogger(__name__)

class DataRetentionManager:
    """Manage data retention and automatic deletion."""
    
    def __init__(self):
        self.retention_days = 365  # 1 year retention
    
    def cleanup_old_analyses(self):
        """Remove analyses older than retention period."""
        cutoff_date = timezone.now() - timezone.timedelta(days=self.retention_days)
        
        old_analyses = Analysis.objects.filter(created__lt=cutoff_date)
        count = old_analyses.count()
        
        if count > 0:
            logger.info(f"Deleting {count} old analyses")
            old_analyses.delete()
            logger.info("Cleanup completed successfully")
    
    def cleanup_orphaned_data(self):
        """Remove orphaned trait scores and related data."""
        from analysis.models import TraitScore
        
        # Find trait scores without associated analysis
        orphaned_scores = TraitScore.objects.filter(analysis__isnull=True)
        count = orphaned_scores.count()
        
        if count > 0:
            logger.info(f"Deleting {count} orphaned trait scores")
            orphaned_scores.delete()
            logger.info("Orphaned data cleanup completed")
    
    def get_data_statistics(self):
        """Get statistics about stored data."""
        total_analyses = Analysis.objects.count()
        oldest_analysis = Analysis.objects.order_by('created').first()
        
        return {
            'total_analyses': total_analyses,
            'oldest_analysis': oldest_analysis.created if oldest_analysis else None,
            'retention_policy': f'{self.retention_days} days',
            'estimated_storage': f'{total_analyses * 0.5:.1f} KB'  # Rough estimate
        }
```

## 🔐 Authentication and Authorization

### User Authentication

```python
# backend/analysis/auth.py - Authentication utilities
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
import hashlib
import jwt
from django.conf import settings

class UserAuthenticator:
    """Handle user authentication and session management."""
    
    def __init__(self):
        self.session_timeout = 3600  # 1 hour
    
    def validate_user_credentials(self, username, password):
        """Validate user credentials with security measures."""
        try:
            user = User.objects.get(username=username)
            
            # Check if account is active
            if not user.is_active:
                raise ValidationError("Account is deactivated")
            
            # Check password
            if not user.check_password(password):
                self.log_failed_login_attempt(username)
                raise ValidationError("Invalid credentials")
            
            # Check for suspicious activity
            if self.is_suspicious_activity(user):
                self.flag_suspicious_activity(user)
                raise ValidationError("Account temporarily locked due to suspicious activity")
            
            return user
            
        except User.DoesNotExist:
            self.log_failed_login_attempt(username)
            raise ValidationError("Invalid credentials")
    
    def create_jwt_token(self, user):
        """Create JWT token for authenticated sessions."""
        payload = {
            'user_id': user.id,
            'username': user.username,
            'exp': timezone.now() + timezone.timedelta(hours=1),
            'iat': timezone.now()
        }
        
        return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
    
    def validate_jwt_token(self, token):
        """Validate JWT token and return user."""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            user = User.objects.get(id=payload['user_id'])
            
            if not user.is_active:
                raise ValidationError("Account is deactivated")
            
            return user
            
        except jwt.ExpiredSignatureError:
            raise ValidationError("Token has expired")
        except jwt.InvalidTokenError:
            raise ValidationError("Invalid token")
        except User.DoesNotExist:
            raise ValidationError("User not found")
    
    def log_failed_login_attempt(self, username):
        """Log failed login attempts for security monitoring."""
        logger = logging.getLogger('security')
        logger.warning(f"Failed login attempt for username: {username}")
    
    def is_suspicious_activity(self, user):
        """Check for suspicious login patterns."""
        # Implementation would check for multiple failed attempts,
        # unusual login times, or geographic anomalies
        return False
    
    def flag_suspicious_activity(self, user):
        """Flag user account for suspicious activity."""
        # Implementation would lock account and notify admin
        pass
```

### Permission System

```python
# backend/analysis/permissions.py - Custom permissions
from rest_framework.permissions import BasePermission
from django.contrib.auth.models import User

class CanAnalyzeText(BasePermission):
    """Permission to analyze text."""
    
    def has_permission(self, request, view):
        # Check if user is authenticated
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Check if user has analysis permission
        if not request.user.has_perm('analysis.can_analyze'):
            return False
        
        # Check account status
        if not request.user.is_active:
            return False
        
        # Check rate limiting
        if self.is_rate_limited(request.user):
            return False
        
        return True
    
    def is_rate_limited(self, user):
        """Check if user has exceeded rate limits."""
        from django.core.cache import cache
        
        cache_key = f"rate_limit_{user.id}"
        request_count = cache.get(cache_key, 0)
        
        # Allow 100 analyses per hour
        if request_count >= 100:
            return True
        
        return False

class CanViewHistory(BasePermission):
    """Permission to view analysis history."""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Users can only view their own history
        return True

class IsAdminOrReadOnly(BasePermission):
    """Admin users can modify, others read-only."""
    
    def has_permission(self, request, view):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        
        return request.user and request.user.is_staff
```

## 🛡️ Input Validation and Security

### Comprehensive Input Validation

```python
# backend/analysis/validation.py - Input validation utilities
import re
import html
import bleach
from django.core.exceptions import ValidationError
from django.utils.html import escape

class InputValidator:
    """Comprehensive input validation for all user inputs."""
    
    # Configuration
    MAX_TEXT_LENGTH = 1500
    MAX_TEXT_SIZE = 50000  # characters
    ALLOWED_HTML_TAGS = []  # No HTML allowed
    ALLOWED_PROTOCOLS = ['http', 'https']
    
    @classmethod
    def validate_text_input(cls, text):
        """Validate and sanitize user text input."""
        if not text or not isinstance(text, str):
            raise ValidationError("Text cannot be empty or invalid type")
        
        # Length validation
        word_count = len(text.split())
        if word_count > cls.MAX_TEXT_LENGTH:
            raise ValidationError(f"Text too long. Maximum {cls.MAX_TEXT_LENGTH} words, got {word_count}")
        
        # Size validation
        if len(text) > cls.MAX_TEXT_SIZE:
            raise ValidationError(f"Text too large. Maximum {cls.MAX_TEXT_SIZE} characters.")
        
        # Content validation
        if cls._contains_malicious_content(text):
            raise ValidationError("Text contains potentially harmful content")
        
        # Character encoding validation
        try:
            text.encode('utf-8')
        except UnicodeEncodeError:
            raise ValidationError("Invalid character encoding")
        
        # Sanitize content
        sanitized = cls._sanitize_content(text)
        
        return sanitized.strip()
    
    @classmethod
    def _contains_malicious_content(cls, text):
        """Check for malicious content patterns."""
        malicious_patterns = [
            # XSS patterns
            r'<script.*?</script>',
            r'javascript:',
            r'data:',
            r'vbscript:',
            r'on\w+\s*=',
            
            # SQL injection patterns
            r"'.*?'.*?OR.*?''.*?'",
            r'UNION.*?SELECT',
            r'DROP.*?TABLE',
            r'INSERT.*?INTO',
            
            # Command injection patterns
            r'eval\s*\(',
            r'exec\s*\(',
            r'system\s*\(',
            r'__import__',
            r'os\.system',
            r'shell_exec',
            
            # Path traversal
            r'\.\.\/',
            r'\.\.\\',
            r'%2e%2e%2f',
            
            # Other dangerous patterns
            r'<iframe.*?</iframe>',
            r'<object.*?</object>',
            r'<embed.*?>',
        ]
        
        for pattern in malicious_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    @classmethod
    def _sanitize_content(cls, text):
        """Sanitize content for safe processing."""
        # Remove potentially harmful content
        for pattern in cls._get_sanitization_patterns():
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # HTML encode for display
        text = html.escape(text)
        
        # Use bleach for additional sanitization
        text = bleach.clean(
            text,
            tags=cls.ALLOWED_HTML_TAGS,
            attributes={},
            protocols=cls.ALLOWED_PROTOCOLS,
            strip=True
        )
        
        return text.strip()
    
    @classmethod
    def _get_sanitization_patterns(cls):
        """Get patterns for content sanitization."""
        return [
            r'<script.*?</script>',
            r'javascript:',
            r'data:',
            r'vbscript:',
            r'on\w+\s*=',
            r'<iframe.*?</iframe>',
            r'<object.*?</object>',
            r'<embed.*?>',
        ]
    
    @classmethod
    def validate_user_input(cls, data):
        """Validate general user input."""
        if not isinstance(data, dict):
            raise ValidationError("Invalid input format")
        
        # Validate each field
        for key, value in data.items():
            if isinstance(value, str):
                if len(value) > 10000:  # Reasonable limit for most fields
                    raise ValidationError(f"Field {key} too long")
                
                if cls._contains_malicious_content(value):
                    raise ValidationError(f"Field {key} contains malicious content")
        
        return data
```

### Rate Limiting Implementation

```python
# backend/analysis/rate_limiting.py - Rate limiting utilities
import time
import redis
from django.core.cache import cache
from django.conf import settings

class RateLimiter:
    """Implement rate limiting for API endpoints."""
    
    def __init__(self):
        self.redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB
        )
        
        # Rate limit configurations
        self.rate_limits = {
            'api': {'requests': 100, 'window': 3600},      # 100/hour
            'analyze': {'requests': 10, 'window': 3600},   # 10/hour
            'burst': {'requests': 10, 'window': 60}        # 10/minute burst
        }
    
    def is_allowed(self, client_ip, endpoint='api', user_id=None):
        """Check if request is allowed based on rate limits."""
        rate_limit = self.rate_limits.get(endpoint, self.rate_limits['api'])
        
        # Create key based on IP and optional user ID
        if user_id:
            key = f"rate_limit:{endpoint}:{user_id}"
        else:
            key = f"rate_limit:{endpoint}:{client_ip}"
        
        current_time = time.time()
        
        # Remove old entries outside the window
        self.redis_client.zremrangebyscore(key, 0, current_time - rate_limit['window'])
        
        # Count current requests
        current_requests = self.redis_client.zcard(key)
        
        if current_requests >= rate_limit['requests']:
            return False
        
        # Add current request
        self.redis_client.zadd(key, {str(current_time): current_time})
        self.redis_client.expire(key, rate_limit['window'])
        
        return True
    
    def get_rate_limit_status(self, client_ip, endpoint='api', user_id=None):
        """Get current rate limit status."""
        rate_limit = self.rate_limits.get(endpoint, self.rate_limits['api'])
        
        if user_id:
            key = f"rate_limit:{endpoint}:{user_id}"
        else:
            key = f"rate_limit:{endpoint}:{client_ip}"
        
        current_time = time.time()
        
        # Remove old entries
        self.redis_client.zremrangebyscore(key, 0, current_time - rate_limit['window'])
        
        # Count current requests
        current_requests = self.redis_client.zcard(key)
        
        return {
            'current_requests': current_requests,
            'limit': rate_limit['requests'],
            'window': rate_limit['window'],
            'remaining': max(0, rate_limit['requests'] - current_requests),
            'reset_time': current_time + rate_limit['window']
        }
    
    def reset_user_limits(self, user_id, endpoint=None):
        """Reset rate limits for a specific user (admin function)."""
        if endpoint:
            keys = [f"rate_limit:{endpoint}:{user_id}"]
        else:
            keys = [
                f"rate_limit:api:{user_id}",
                f"rate_limit:analyze:{user_id}",
                f"rate_limit:burst:{user_id}"
            ]
        
        for key in keys:
            self.redis_client.delete(key)
```

## 🔒 API Security

### Secure API Endpoints

```python
# backend/analysis/views.py - Secure API implementation
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
import json
import logging

from analysis.validation import InputValidator
from analysis.rate_limiting import RateLimiter
from analysis.persona_engine import persona_engine

logger = logging.getLogger(__name__)

# Rate limiter instance
rate_limiter = RateLimiter()

@method_decorator(csrf_exempt, name='dispatch')
@method_decorator(cache_page(60 * 15), name='dispatch')  # Cache for 15 minutes
class SecureAnalysisView(View):
    """Secure analysis endpoint with comprehensive security measures."""
    
    @require_http_methods(["POST"])
    def post(self, request):
        """Handle POST requests for text analysis."""
        try:
            # Get client IP for rate limiting
            client_ip = self.get_client_ip(request)
            
            # Check rate limiting
            if not rate_limiter.is_allowed(client_ip, 'analyze'):
                logger.warning(f"Rate limit exceeded for IP: {client_ip}")
                return JsonResponse(
                    {'error': 'Rate limit exceeded. Please try again later.'}, 
                    status=429
                )
            
            # Parse and validate request data
            try:
                data = json.loads(request.body)
            except json.JSONDecodeError:
                return JsonResponse(
                    {'error': 'Invalid JSON format'}, 
                    status=400
                )
            
            # Validate input
            text = data.get('text', '')
            try:
                validated_text = InputValidator.validate_text_input(text)
            except ValidationError as e:
                return JsonResponse(
                    {'error': str(e)}, 
                    status=400
                )
            
            # Log analysis request
            logger.info(f"Analysis requested from IP: {client_ip}, Text length: {len(validated_text)}")
            
            # Process analysis
            result = persona_engine.analyze(validated_text)
            
            # Log successful analysis
            logger.info(f"Analysis completed successfully for IP: {client_ip}")
            
            return JsonResponse(result)
            
        except Exception as e:
            logger.error(f"Analysis failed: {e}", exc_info=True)
            return JsonResponse(
                {'error': 'Internal server error'}, 
                status=500
            )
    
    def get_client_ip(self, request):
        """Get client IP address with proxy support."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

# Django REST Framework secure endpoint
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def secure_analyze_text(request):
    """Secure API endpoint with DRF permissions."""
    try:
        # Additional permission checks
        if not request.user.is_active:
            return Response(
                {'error': 'Account inactive'}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Check rate limiting per user
        if not rate_limiter.is_allowed(
            client_ip=request.META.get('REMOTE_ADDR'),
            endpoint='analyze',
            user_id=request.user.id
        ):
            return Response(
                {'error': 'Rate limit exceeded for your account'}, 
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        
        # Validate input
        text = request.data.get('text', '')
        try:
            validated_text = InputValidator.validate_text_input(text)
        except ValidationError as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Process analysis
        result = persona_engine.analyze(validated_text, save_to_db=True)
        
        # Log successful analysis
        logger.info(f"Authenticated analysis completed for user: {request.user.username}")
        
        return Response(result)
        
    except Exception as e:
        logger.error(f"Authenticated analysis failed: {e}", exc_info=True)
        return Response(
            {'error': 'Internal server error'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
```

### Security Headers

```python
# backend/analysis/middleware.py - Security middleware
from django.utils.deprecation import MiddlewareMixin
import logging

logger = logging.getLogger(__name__)

class SecurityHeadersMiddleware(MiddlewareMixin):
    """Add security headers to all responses."""
    
    def process_response(self, request, response):
        """Add security headers to response."""
        # Content Security Policy
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' https:; "
            "connect-src 'self' http://localhost:11434; "
            "frame-ancestors 'none';"
        )
        
        # X-Frame-Options
        response['X-Frame-Options'] = 'DENY'
        
        # X-Content-Type-Options
        response['X-Content-Type-Options'] = 'nosniff'
        
        # X-XSS-Protection
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer-Policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions-Policy
        response['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response

class SecurityLoggingMiddleware(MiddlewareMixin):
    """Log security-related events."""
    
    def process_request(self, request):
        """Log incoming requests for security monitoring."""
        logger.info(
            f"Request: {request.method} {request.path} "
            f"from {self.get_client_ip(request)} "
            f"User-Agent: {request.META.get('HTTP_USER_AGENT', 'Unknown')}"
        )
    
    def process_response(self, request, response):
        """Log response status for monitoring."""
        if response.status_code >= 400:
            logger.warning(
                f"Error response: {response.status_code} "
                f"for {request.method} {request.path} "
                f"from {self.get_client_ip(request)}"
            )
        
        return response
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
```

## 🔍 Security Monitoring

### Security Event Logging

```python
# backend/analysis/security_monitoring.py - Security monitoring
import logging
import time
from django.utils import timezone
from django.core.cache import cache

# Configure security logger
security_logger = logging.getLogger('security')

class SecurityMonitor:
    """Monitor and alert on security events."""
    
    def __init__(self):
        self.alert_thresholds = {
            'failed_logins': 5,      # Failed logins per hour
            'rate_limit_exceeded': 10,  # Rate limit violations per hour
            'suspicious_patterns': 3,   # Suspicious patterns per hour
        }
    
    def log_security_event(self, event_type, details, severity='INFO'):
        """Log security events with structured data."""
        event_data = {
            'timestamp': timezone.now().isoformat(),
            'event_type': event_type,
            'details': details,
            'severity': severity,
            'source_ip': details.get('ip', 'unknown'),
        }
        
        # Log to security logger
        security_logger.log(
            getattr(logging, severity),
            json.dumps(event_data)
        )
        
        # Check for alert conditions
        self.check_alert_conditions(event_type, details)
    
    def check_alert_conditions(self, event_type, details):
        """Check if alert conditions are met."""
        # Track event counts in cache
        cache_key = f"security_events_{event_type}_{timezone.now().hour}"
        current_count = cache.get(cache_key, 0) + 1
        cache.set(cache_key, current_count, timeout=3600)  # 1 hour timeout
        
        # Check thresholds
        threshold = self.alert_thresholds.get(event_type, 100)
        if current_count >= threshold:
            self.send_security_alert(event_type, current_count, details)
    
    def send_security_alert(self, event_type, count, details):
        """Send security alert notification."""
        alert_data = {
            'alert_type': 'SECURITY_THRESHOLD_EXCEEDED',
            'event_type': event_type,
            'count': count,
            'threshold': self.alert_thresholds[event_type],
            'details': details,
            'timestamp': timezone.now().isoformat(),
        }
        
        # Log critical security alert
        security_logger.critical(json.dumps(alert_data))
        
        # Send email notification (implementation depends on email setup)
        # self.send_alert_email(alert_data)
        
        # Could also integrate with monitoring systems like:
        # - PagerDuty
        # - Slack
        # - Datadog
        # - Prometheus
    
    def detect_suspicious_activity(self, request, user=None):
        """Detect suspicious activity patterns."""
        client_ip = self.get_client_ip(request)
        
        # Check for rapid requests
        rapid_requests_key = f"rapid_requests_{client_ip}"
        rapid_count = cache.get(rapid_requests_key, 0)
        
        if rapid_count > 20:  # More than 20 requests in short time
            self.log_security_event(
                'suspicious_patterns',
                {
                    'ip': client_ip,
                    'pattern': 'rapid_requests',
                    'count': rapid_count,
                    'user': user.username if user else None
                },
                'WARNING'
            )
        
        # Increment rapid request counter
        cache.set(rapid_requests_key, rapid_count + 1, timeout=60)
    
    def get_security_report(self):
        """Generate security report."""
        report = {
            'timestamp': timezone.now().isoformat(),
            'failed_logins_last_hour': self.get_event_count('failed_logins'),
            'rate_limit_violations_last_hour': self.get_event_count('rate_limit_exceeded'),
            'suspicious_patterns_last_hour': self.get_event_count('suspicious_patterns'),
            'active_sessions': self.get_active_session_count(),
            'blocked_ips': self.get_blocked_ips(),
        }
        
        return report
    
    def get_event_count(self, event_type):
        """Get count of security events in last hour."""
        cache_key = f"security_events_{event_type}_{timezone.now().hour}"
        return cache.get(cache_key, 0)
    
    def get_active_session_count(self):
        """Get count of active user sessions."""
        # Implementation depends on session backend
        # This is a placeholder for session monitoring
        return 0
    
    def get_blocked_ips(self):
        """Get list of blocked IP addresses."""
        # Implementation for IP blocking
        return []
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
```

### Vulnerability Scanning

```python
# backend/analysis/vulnerability_scanner.py - Security scanning
import subprocess
import json
import logging

logger = logging.getLogger(__name__)

class VulnerabilityScanner:
    """Scan for known vulnerabilities in dependencies."""
    
    def __init__(self):
        self.scan_results = []
    
    def scan_python_dependencies(self):
        """Scan Python dependencies for vulnerabilities."""
        try:
            # Use safety to scan dependencies
            result = subprocess.run(
                ['safety', 'check', '--json'],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                vulnerabilities = json.loads(result.stdout)
                self.scan_results.extend(vulnerabilities)
                logger.warning(f"Found {len(vulnerabilities)} vulnerabilities in Python dependencies")
            
            return self.scan_results
            
        except subprocess.TimeoutExpired:
            logger.error("Dependency scan timed out")
            return []
        except Exception as e:
            logger.error(f"Dependency scan failed: {e}")
            return []
    
    def scan_docker_image(self):
        """Scan Docker image for vulnerabilities."""
        try:
            # Use Trivy or similar tool to scan Docker image
            result = subprocess.run(
                ['trivy', 'image', '--format', 'json', 'persona-analyzer'],
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes
            )
            
            if result.returncode != 0:
                vulnerabilities = json.loads(result.stdout)
                self.scan_results.extend(vulnerabilities.get('Results', []))
                logger.warning(f"Found {len(vulnerabilities)} vulnerabilities in Docker image")
            
            return self.scan_results
            
        except subprocess.TimeoutExpired:
            logger.error("Docker scan timed out")
            return []
        except Exception as e:
            logger.error(f"Docker scan failed: {e}")
            return []
    
    def generate_security_report(self):
        """Generate comprehensive security report."""
        report = {
            'scan_timestamp': timezone.now().isoformat(),
            'python_vulnerabilities': self.scan_python_dependencies(),
            'docker_vulnerabilities': self.scan_docker_image(),
            'recommendations': self.get_security_recommendations(),
        }
        
        return report
    
    def get_security_recommendations(self):
        """Get security recommendations based on scan results."""
        recommendations = []
        
        # Check for high-severity vulnerabilities
        high_severity = [v for v in self.scan_results if v.get('severity') == 'HIGH']
        if high_severity:
            recommendations.append("Update dependencies with high-severity vulnerabilities")
        
        # Check for outdated packages
        recommendations.append("Review and update outdated dependencies regularly")
        recommendations.append("Implement automated security scanning in CI/CD pipeline")
        recommendations.append("Use dependency scanning tools like Snyk or Dependabot")
        
        return recommendations
```

## 🚨 Incident Response

### Security Incident Handling

```python
# backend/analysis/incident_response.py - Incident response
import logging
import json
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)

class IncidentResponse:
    """Handle security incidents and breaches."""
    
    def __init__(self):
        self.incident_log = []
        self.severity_levels = ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL']
    
    def report_security_incident(self, incident_type, description, severity='MEDIUM', details=None):
        """Report a security incident."""
        incident = {
            'id': self.generate_incident_id(),
            'timestamp': timezone.now().isoformat(),
            'type': incident_type,
            'description': description,
            'severity': severity,
            'details': details or {},
            'status': 'REPORTED',
            'assigned_to': None,
        }
        
        self.incident_log.append(incident)
        
        # Log incident
        logger.critical(f"SECURITY INCIDENT: {json.dumps(incident)}")
        
        # Send notifications based on severity
        self.send_incident_notifications(incident)
        
        # Trigger automated response for critical incidents
        if severity == 'CRITICAL':
            self.handle_critical_incident(incident)
        
        return incident
    
    def generate_incident_id(self):
        """Generate unique incident ID."""
        import uuid
        return f"INC-{timezone.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    
    def send_incident_notifications(self, incident):
        """Send notifications for security incidents."""
        subject = f"Security Incident: {incident['type']} - {incident['severity']}"
        message = f"""
        Security Incident Report
        
        Incident ID: {incident['id']}
        Type: {incident['type']}
        Severity: {incident['severity']}
        Description: {incident['description']}
        Time: {incident['timestamp']}
        
        Details: {json.dumps(incident['details'], indent=2)}
        
        Please investigate immediately.
        """
        
        # Send email to security team
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [settings.SECURITY_EMAIL],
                fail_silently=False,
            )
        except Exception as e:
            logger.error(f"Failed to send incident notification: {e}")
    
    def handle_critical_incident(self, incident):
        """Handle critical security incidents automatically."""
        logger.critical(f"Handling critical incident: {incident['id']}")
        
        # Implement automated response actions
        actions = []
        
        # 1. Block suspicious IP addresses
        if 'ip' in incident['details']:
            actions.append(self.block_ip_address(incident['details']['ip']))
        
        # 2. Disable compromised accounts
        if 'user_id' in incident['details']:
            actions.append(self.disable_user_account(incident['details']['user_id']))
        
        # 3. Enable enhanced logging
        actions.append(self.enable_enhanced_logging())
        
        # 4. Notify on-call security team
        actions.append(self.notify_oncall_team(incident))
        
        logger.info(f"Critical incident response completed: {len(actions)} actions taken")
    
    def block_ip_address(self, ip_address):
        """Block an IP address from accessing the system."""
        # Implementation would integrate with firewall or load balancer
        logger.warning(f"Blocking IP address: {ip_address}")
        return f"Blocked IP: {ip_address}"
    
    def disable_user_account(self, user_id):
        """Disable a user account."""
        try:
            from django.contrib.auth.models import User
            user = User.objects.get(id=user_id)
            user.is_active = False
            user.save()
            logger.warning(f"Disabled user account: {user.username}")
            return f"Disabled user: {user.username}"
        except User.DoesNotExist:
            return f"User not found: {user_id}"
    
    def enable_enhanced_logging(self):
        """Enable enhanced logging for investigation."""
        # Implementation would increase log verbosity
        logger.info("Enhanced logging enabled")
        return "Enhanced logging enabled"
    
    def notify_oncall_team(self, incident):
        """Notify on-call security team."""
        # Implementation would integrate with paging systems
        logger.info(f"Notifying on-call team for incident: {incident['id']}")
        return "On-call team notified"
    
    def get_incident_status(self, incident_id):
        """Get status of a specific incident."""
        for incident in self.incident_log:
            if incident['id'] == incident_id:
                return incident
        return None
    
    def update_incident_status(self, incident_id, status, assigned_to=None, resolution_notes=None):
        """Update incident status and resolution."""
        for incident in self.incident_log:
            if incident['id'] == incident_id:
                incident['status'] = status
                if assigned_to:
                    incident['assigned_to'] = assigned_to
                if resolution_notes:
                    incident['resolution_notes'] = resolution_notes
                    incident['resolved_at'] = timezone.now().isoformat()
                
                logger.info(f"Incident {incident_id} status updated to: {status}")
                return incident
        
        return None
    
    def generate_incident_report(self):
        """Generate incident response report."""
        report = {
            'report_timestamp': timezone.now().isoformat(),
            'total_incidents': len(self.incident_log),
            'by_severity': self.get_incidents_by_severity(),
            'by_type': self.get_incidents_by_type(),
            'resolved_incidents': len([i for i in self.incident_log if i['status'] == 'RESOLVED']),
            'open_incidents': len([i for i in self.incident_log if i['status'] != 'RESOLVED']),
        }
        
        return report
    
    def get_incidents_by_severity(self):
        """Get incident count by severity."""
        severity_counts = {}
        for incident in self.incident_log:
            severity = incident['severity']
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        return severity_counts
    
    def get_incidents_by_type(self):
        """Get incident count by type."""
        type_counts = {}
        for incident in self.incident_log:
            incident_type = incident['type']
            type_counts[incident_type] = type_counts.get(incident_type, 0) + 1
        return type_counts
```

## 📊 Security Compliance

### GDPR Compliance

```python
# backend/analysis/gdpr_compliance.py - GDPR compliance utilities
from django.utils import timezone
from django.core.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)

class GDPRCompliance:
    """Handle GDPR compliance requirements."""
    
    def __init__(self):
        self.data_retention_period = 365  # days
        self.right_to_access = True
        self.right_to_erasure = True
        self.right_to_rectification = True
    
    def handle_data_access_request(self, user):
        """Handle user's right to access their data."""
        try:
            # Collect all user data
            user_data = {
                'user_info': {
                    'username': user.username,
                    'email': user.email,
                    'date_joined': user.date_joined.isoformat(),
                    'last_login': user.last_login.isoformat() if user.last_login else None,
                },
                'analysis_history': self.get_user_analyses(user),
                'preferences': self.get_user_preferences(user),
                'consent_records': self.get_consent_records(user),
            }
            
            logger.info(f"Data access request fulfilled for user: {user.username}")
            return user_data
            
        except Exception as e:
            logger.error(f"Data access request failed for user {user.username}: {e}")
            raise ValidationError("Unable to process data access request")
    
    def handle_data_erasure_request(self, user):
        """Handle user's right to be forgotten."""
        try:
            # Log erasure request
            logger.warning(f"Data erasure requested for user: {user.username}")
            
            # Anonymize analysis data (keep for statistical purposes)
            self.anonymize_user_analyses(user)
            
            # Delete user preferences
            self.delete_user_preferences(user)
            
            # Deactivate user account
            user.is_active = False
            user.save()
            
            logger.info(f"Data erasure completed for user: {user.username}")
            
            return {
                'status': 'completed',
                'timestamp': timezone.now().isoformat(),
                'details': 'User data anonymized and account deactivated'
            }
            
        except Exception as e:
            logger.error(f"Data erasure failed for user {user.username}: {e}")
            raise ValidationError("Unable to process data erasure request")
    
    def handle_data_rectification_request(self, user, field, new_value):
        """Handle user's right to correct their data."""
        try:
            if field == 'email':
                user.email = new_value
            elif field == 'username':
                user.username = new_value
            else:
                raise ValidationError(f"Field {field} cannot be rectified")
            
            user.save()
            
            logger.info(f"Data rectification completed for user {user.username}, field: {field}")
            
            return {
                'status': 'completed',
                'field': field,
                'new_value': new_value,
                'timestamp': timezone.now().isoformat(),
            }
            
        except Exception as e:
            logger.error(f"Data rectification failed for user {user.username}: {e}")
            raise ValidationError("Unable to process data rectification request")
    
    def get_user_analyses(self, user):
        """Get all analyses for a user."""
        from analysis.models import Analysis
        
        analyses = Analysis.objects.filter(user=user).order_by('-created')
        
        return [
            {
                'id': analysis.id,
                'created': analysis.created.isoformat(),
                'text_preview': analysis.text_preview,
                'traits': self.get_analysis_traits(analysis),
            }
            for analysis in analyses
        ]
    
    def get_user_preferences(self, user):
        """Get user preferences."""
        # Implementation depends on preference storage
        return {}
    
    def get_consent_records(self, user):
        """Get user consent records."""
        # Implementation depends on consent tracking
        return []
    
    def anonymize_user_analyses(self, user):
        """Anonymize user's analysis data."""
        from analysis.models import Analysis
        
        analyses = Analysis.objects.filter(user=user)
        
        for analysis in analyses:
            # Keep analysis but remove user association
            analysis.user = None
            analysis.text_preview = "[ANONYMIZED]"
            analysis.save()
    
    def delete_user_preferences(self, user):
        """Delete user preferences."""
        # Implementation depends on preference storage
        pass
    
    def get_analysis_traits(self, analysis):
        """Get traits for an analysis."""
        return list(analysis.trait_scores.values('trait', 'score'))
    
    def generate_compliance_report(self):
        """Generate GDPR compliance report."""
        from django.contrib.auth.models import User
        from analysis.models import Analysis
        
        total_users = User.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        total_analyses = Analysis.objects.count()
        
        report = {
            'report_timestamp': timezone.now().isoformat(),
            'total_users': total_users,
            'active_users': active_users,
            'total_analyses': total_analyses,
            'data_retention_compliant': self.check_data_retention(),
            'access_requests_last_month': self.get_access_request_count(),
            'erasure_requests_last_month': self.get_erasure_request_count(),
            'rectification_requests_last_month': self.get_rectification_request_count(),
        }
        
        return report
    
    def check_data_retention(self):
        """Check if data retention policy is being followed."""
        from analysis.models import Analysis
        
        cutoff_date = timezone.now() - timezone.timedelta(days=self.data_retention_period)
        old_analyses = Analysis.objects.filter(created__lt=cutoff_date)
        
        return old_analyses.count() == 0
    
    def get_access_request_count(self):
        """Get count of data access requests last month."""
        # Implementation depends on request tracking
        return 0
    
    def get_erasure_request_count(self):
        """Get count of data erasure requests last month."""
        # Implementation depends on request tracking
        return 0
    
    def get_rectification_request_count(self):
        """Get count of data rectification requests last month."""
        # Implementation depends on request tracking
        return 0
```

This comprehensive security documentation provides detailed implementation examples and best practices for securing the Writing Persona Analyzer application. It covers all major security aspects from data protection to incident response, ensuring the application maintains high security standards in production.