"""
Security Middleware for Production
Rate limiting, request validation, and security headers
"""

from fastapi import Request, HTTPException, status
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time
import os
from app.logging_config import get_logger

logger = get_logger(__name__)

# ============================================
# RATE LIMITING
# ============================================

def get_identifier(request: Request) -> str:
    """
    Get unique identifier for rate limiting
    Uses IP address + optional API key header
    """
    client_ip = get_remote_address(request)
    api_key = request.headers.get("X-API-Key", "")
    
    # If authenticated with API key, use that (allows higher limits)
    if api_key:
        return f"api_key:{api_key[:8]}"
    
    return f"ip:{client_ip}"


# Initialize rate limiter
limiter = Limiter(
    key_func=get_identifier,
    default_limits=["100/day", "20/minute"],  # Conservative defaults
    storage_uri=os.getenv("REDIS_URL", "memory://"),  # Use Redis in production
    strategy="fixed-window"
)


# ============================================
# REQUEST SIZE LIMITING
# ============================================

class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Limit request body size to prevent memory exhaustion"""
    
    def __init__(self, app, max_size: int = 1024 * 100):  # 100 KB default
        super().__init__(app)
        self.max_size = max_size
    
    async def dispatch(self, request: Request, call_next):
        # Check Content-Length header
        content_length = request.headers.get("content-length")
        
        if content_length and int(content_length) > self.max_size:
            logger.warning(
                "request_too_large",
                content_length=content_length,
                max_size=self.max_size,
                client_ip=request.client.host if request.client else "unknown"
            )
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Request body too large. Maximum size: {self.max_size} bytes"
            )
        
        response = await call_next(request)
        return response


# ============================================
# SECURITY HEADERS
# ============================================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses"""
    
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        
        # Remove server header (safe method for MutableHeaders)
        if "server" in response.headers:
            del response.headers["server"]
        
        return response


# ============================================
# REQUEST LOGGING & TIMING
# ============================================

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log all requests with timing and metadata"""
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Log incoming request
        logger.info(
            "request_received",
            method=request.method,
            path=request.url.path,
            client_ip=request.client.host if request.client else "unknown",
            user_agent=request.headers.get("user-agent", "unknown")
        )
        
        try:
            response = await call_next(request)
            
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000
            
            # Log successful response
            logger.info(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2)
            )
            
            # Add timing header
            response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
            
            return response
        
        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            
            logger.error(
                "request_failed",
                method=request.method,
                path=request.url.path,
                duration_ms=round(duration_ms, 2),
                error=str(e),
                error_type=type(e).__name__
            )
            raise
