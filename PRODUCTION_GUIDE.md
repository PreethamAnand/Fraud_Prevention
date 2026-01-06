# 🚀 Production Deployment Guide

## Production Changes Summary

This document explains all production-hardening changes made to the Fraud Prevention MVP.

---

## 📦 1. Dependency Management

### **What Changed:**
- ✅ Separated frontend and backend dependencies
- ✅ Created `requirements-dev.txt` for development tools
- ✅ Added production-critical packages

### **Files:**
- `backend/requirements.txt` - Production dependencies only
- `backend/requirements-dev.txt` - Dev/test tools (pytest, black, ruff)
- `frontend/requirements.txt` - Streamlit and UI dependencies

### **New Production Dependencies:**
```
slowapi==0.1.9              # Rate limiting
structlog==23.3.0           # Structured logging
python-json-logger==2.0.7   # JSON log formatting
python-jose[cryptography]   # Future authentication
passlib[bcrypt]             # Future password hashing
```

### **Why This Matters:**
- **Smaller Docker images** - Dev tools not in production
- **Faster deployments** - Only essential packages
- **Security** - Reduced attack surface
- **Clear dependencies** - Know what's required vs nice-to-have

---

## 🔒 2. Security Enhancements

### **Rate Limiting** (`app/middleware.py`)
- **What:** Limits requests per IP/API key to prevent abuse
- **Default:** 100/day, 20/minute (configurable via `.env`)
- **Technology:** SlowAPI with Redis/memory backend
- **Why:** Prevents DDoS, credential stuffing, API abuse

```python
# Configured in .env
RATE_LIMIT_PER_DAY=100
RATE_LIMIT_PER_MINUTE=20
REDIS_URL=redis://localhost:6379  # Optional, uses memory if not set
```

### **Request Size Limiting**
- **What:** Blocks requests larger than 100KB
- **Why:** Prevents memory exhaustion attacks
- **Configurable:** `MAX_REQUEST_SIZE_KB` in `.env`

### **Input Sanitization** (`app/security.py`)
- **What:** Removes malicious patterns from user input
- **Detects:**
  - SQL injection attempts
  - XSS/script injection
  - Path traversal
  - Null byte attacks
- **Why:** Defense-in-depth against malicious input

### **Security Headers**
All responses include:
```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000
Content-Security-Policy: default-src 'self'
```

---

## 📊 3. Structured Logging (`app/logging_config.py`)

### **What Changed:**
- ✅ JSON-formatted logs for machine parsing
- ✅ Privacy-safe logging (no raw user text)
- ✅ Automatic PII redaction
- ✅ Performance metrics included

### **Log Format:**
```json
{
  "event": "fraud_analysis_complete",
  "request_id": "550e8400-e29b-41d4",
  "risk_level": "high",
  "risk_score": 88,
  "processing_time_ms": 342.15,
  "text_length": 156,
  "text_hash": 12345678,
  "timestamp": "2026-01-05T10:23:45.123456Z"
}
```

### **Privacy Protection:**
- ❌ **Never logs:** Raw user text, API keys, passwords, OTPs
- ✅ **Does log:** Text hash, length, risk scores, metadata

### **Why This Matters:**
- **Compliance:** GDPR, data privacy regulations
- **Monitoring:** Easy to parse with ELK, Splunk, Datadog
- **Debugging:** Request IDs trace through system
- **Performance:** Track latencies, identify bottlenecks

---

## 🏥 4. Enhanced Health Checks

### **`/health` - Liveness Probe**
- **Purpose:** Is the service running?
- **Returns:** Service status, environment, component health
- **Use:** Kubernetes liveness probe

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "production",
  "services": {
    "rules_engine": "operational",
    "llm_service": "operational|degraded",
    "caching": "disabled|operational",
    "audit_logging": "disabled|operational"
  },
  "degraded_mode": false
}
```

### **`/ready` - Readiness Probe**
- **Purpose:** Is the service ready to accept traffic?
- **Returns:** 200 if ready, 503 if not
- **Checks:** Rules loaded, services initialized
- **Use:** Kubernetes readiness probe, load balancer health checks

### **Why This Matters:**
- **Zero-downtime deploys** - Load balancer waits for readiness
- **Auto-healing** - Kubernetes restarts unhealthy pods
- **Monitoring** - Alert on degraded mode

---

## ⚙️ 5. Environment Configuration (`app/config.py`)

### **Startup Validation:**
The app now validates ALL environment variables at startup and fails fast if critical config is missing.

### **Validation Checks:**
✅ `ENVIRONMENT` is valid (development/staging/production)  
✅ LLM API key present (warns if missing, doesn't fail)  
✅ Redis URL valid if caching enabled  
✅ Database URL valid if audit logging enabled  
✅ Rate limits are reasonable

### **Degraded Mode:**
If `OPENAI_API_KEY` is missing, the system:
- ✅ Still starts successfully
- ✅ Uses rules-only mode (no LLM)
- ⚠️ Logs warning about degraded mode
- ⚠️ Sets `degraded: true` in responses

### **New Environment Variables:**
```bash
# Production Configuration
ENVIRONMENT=production          # development | staging | production
LOG_LEVEL=INFO                  # DEBUG | INFO | WARNING | ERROR

# Rate Limiting
RATE_LIMIT_PER_DAY=100
RATE_LIMIT_PER_MINUTE=20
REDIS_URL=redis://localhost:6379

# Request Limits
MAX_REQUEST_SIZE_KB=100

# Feature Flags
ENABLE_LLM_REASONING=true
ENABLE_CACHING=false
ENABLE_AUDIT_LOGGING=false

# Optional: Database
DATABASE_URL=postgresql://user:pass@localhost:5432/fraud_db
```

---

## 🛡️ 6. Production-Ready API Endpoint

### **Enhanced `/v1/analyze` Endpoint:**

#### **Security:**
- ✅ Rate limited (20 req/min by default)
- ✅ Input sanitization
- ✅ Request size validation
- ✅ Malicious pattern detection

#### **Observability:**
- ✅ Request ID tracking
- ✅ Processing time measurement
- ✅ Structured logging at each step
- ✅ Error classification

#### **Reliability:**
- ✅ Graceful LLM failures
- ✅ Detailed error messages (dev mode only)
- ✅ Proper HTTP status codes

#### **Response Additions:**
```json
{
  "request_id": "550e8400-e29b-41d4",
  "processing_time_ms": 342.15,
  "degraded": false,
  ...
}
```

---

## 📋 7. Deployment Checklist

### **Before Production:**

1. **Install Production Dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Configure Environment:**
   ```bash
   cp .env.example .env
   # Edit .env with production values
   ```

3. **Set Critical Variables:**
   ```bash
   ENVIRONMENT=production
   OPENAI_API_KEY=sk-proj-your-key
   ALLOWED_ORIGINS=https://yourdomain.com
   LOG_LEVEL=INFO
   ```

4. **Test Health Checks:**
   ```bash
   curl http://localhost:8000/health
   curl http://localhost:8000/ready
   ```

5. **Disable API Docs (Production):**
   - Automatically disabled when `ENVIRONMENT=production`

6. **Setup Redis (Optional):**
   ```bash
   # For persistent rate limiting
   docker run -d -p 6379:6379 redis:alpine
   REDIS_URL=redis://localhost:6379
   ```

7. **Configure Reverse Proxy:**
   - Nginx/Traefik with SSL termination
   - Forward headers: X-Real-IP, X-Forwarded-For

---

## 🐳 8. Docker Deployment

### **Dockerfile Example:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY backend/app ./app
COPY config ./config

# Non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Environment
ENV ENVIRONMENT=production
ENV PYTHONUNBUFFERED=1

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD curl -f http://localhost:8000/ready || exit 1

# Run
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 📈 9. Monitoring & Observability

### **Log Aggregation:**
All logs are JSON-formatted for easy ingestion:

```bash
# Example: Export to Datadog
export DD_API_KEY=your_key
python -m app.main 2>&1 | dd-trace-agent
```

### **Metrics to Monitor:**
- `request_completed.duration_ms` - Response time
- `fraud_analysis_complete.risk_level` - Detection stats
- `rate_limit_exceeded` - Abuse attempts
- `llm_request_failed` - LLM availability
- `request_failed` - Error rate

### **Alerts to Configure:**
- Error rate > 5%
- P95 latency > 2 seconds
- LLM service down
- Rate limit hits > 100/hour

---

## 🔄 10. Deployment Strategies

### **Zero-Downtime Deployment:**
1. Deploy new version alongside old
2. Health check passes on new version
3. Route 10% traffic to new version
4. Monitor errors/latency
5. Gradually increase to 100%
6. Remove old version

### **Kubernetes Example:**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fraud-api
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    spec:
      containers:
      - name: api
        image: fraud-api:v1.0.0
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
```

---

## 🎯 Summary of Production Benefits

| Feature | Before | After | Impact |
|---------|--------|-------|--------|
| **Rate Limiting** | ❌ None | ✅ 20 req/min | Prevents abuse |
| **Request Size** | ❌ Unlimited | ✅ 100KB max | Prevents DoS |
| **Logging** | ❌ Print statements | ✅ Structured JSON | Observable |
| **PII Protection** | ❌ Logs raw text | ✅ Hashed only | GDPR compliant |
| **Health Checks** | ⚠️ Basic | ✅ Comprehensive | Auto-healing |
| **Input Validation** | ⚠️ Minimal | ✅ Strict | Security hardened |
| **Error Handling** | ⚠️ Generic | ✅ Detailed | Debuggable |
| **Env Validation** | ❌ None | ✅ Startup checks | Fail fast |
| **Security Headers** | ❌ None | ✅ All headers | Defense-in-depth |

---

## 🚦 Next Steps

1. **Test locally** with `ENVIRONMENT=production`
2. **Review logs** - ensure no PII leakage
3. **Load test** - verify rate limits work
4. **Setup monitoring** - integrate with your stack
5. **Deploy to staging** first
6. **Configure alerts** before production
7. **Document runbooks** for incidents

---

## 📞 Troubleshooting

### **"LLM service degraded"**
- Check `OPENAI_API_KEY` is set
- Verify API key is valid
- System will work in rules-only mode

### **"Rate limit exceeded"**
- Increase limits in `.env`
- Setup Redis for distributed rate limiting
- Consider IP whitelisting for internal services

### **"Request too large"**
- Increase `MAX_REQUEST_SIZE_KB`
- Consider compression for large payloads

### **Slow response times**
- Check LLM latency (`processing_time_ms` in logs)
- Consider caching for repeat queries
- Scale horizontally if CPU-bound

---

**Your MVP is now production-ready!** 🎉
