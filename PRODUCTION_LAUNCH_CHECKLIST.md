# Production Launch Checklist

## Overview
This checklist ensures Fraud Shield is production-ready with proper security, privacy, and monitoring configurations for public deployment.

---

## 1. Environment Configuration

### Required Environment Variables

#### Backend Configuration
Create/update `backend/.env` with:

```bash
# ============================================
# PRODUCTION MODE CONFIGURATION
# ============================================
APP_MODE=live                              # CRITICAL: Set to "live" for production

# ============================================
# RATE LIMITING (Live Mode: Stricter)
# ============================================
RATE_LIMIT_PER_DAY=50                      # Max requests per IP per day
RATE_LIMIT_PER_MINUTE=10                   # Max requests per IP per minute
MAX_INPUT_LENGTH=2000                      # Max characters in input text

# ============================================
# SECURITY FLAGS
# ============================================
ENABLE_ABUSE_THROTTLING=true               # Enable spam/abuse detection
SHOW_DEBUG_INFO=false                      # Hide debug info in responses
ENABLE_CORS=false                          # Disable CORS in production (or configure specific origins)

# ============================================
# PRIVACY & DPDP COMPLIANCE
# ============================================
PRIVACY_AUDIT_MODE=false                   # Set to true for zero-persistence audit mode
DATA_RETENTION_DAYS=30                     # Days to retain anonymized analysis records
LOG_LEVEL=INFO                             # Production: INFO, Staging: DEBUG

# ============================================
# LLM CONFIGURATION
# ============================================
LLM_ENABLED=true                           # Enable AI-powered analysis
LLM_PROVIDER=openai                        # openai, azure, anthropic
OPENAI_API_KEY=sk-...                      # Your OpenAI API key
LLM_MODEL=gpt-4                            # Model to use
LLM_TIMEOUT=10                             # Timeout in seconds
LLM_MAX_RETRIES=2                          # Max retry attempts

# ============================================
# DATABASE (Optional - for persistent storage)
# ============================================
DATABASE_URL=postgresql://user:pass@localhost:5432/fraudshield
ENABLE_PERSISTENCE=false                   # Enable only if database configured

# ============================================
# MONITORING & LOGGING
# ============================================
SENTRY_DSN=https://...@sentry.io/...       # Error tracking (optional)
LOG_TO_FILE=true                           # Enable file-based logging
LOG_FILE_PATH=/var/log/fraudshield/app.log
```

#### Frontend Configuration
Create/update `frontend/.env` with:

```bash
APP_MODE=live                              # Match backend mode
BACKEND_API_URL=http://localhost:8000      # Or your production API URL
```

---

## 2. Security Verification

### Pre-Launch Security Checklist

- [ ] **APP_MODE** set to `live` in backend `.env`
- [ ] **Rate limits** configured (50/day, 10/min for live)
- [ ] **Input length** limited to 2000 characters
- [ ] **Abuse throttling** enabled (`ENABLE_ABUSE_THROTTLING=true`)
- [ ] **Debug info** disabled (`SHOW_DEBUG_INFO=false`)
- [ ] **CORS** disabled or restricted to specific origins
- [ ] **API keys** secured (never commit to git)
- [ ] **HTTPS** enabled (use reverse proxy like nginx)
- [ ] **Authentication** added (if public-facing)
- [ ] **Firewall** configured (allow only necessary ports)

### Input Validation Checks

- [ ] Max input length enforcement working (reject >2000 chars in live mode)
- [ ] Abuse pattern detection active (spam, excessive URLs, binary data)
- [ ] Consent validation enforced (reject requests without consent)
- [ ] Sanitization applied (URLs, OTPs, PINs masked in logs)

### Error Handling

- [ ] Friendly error messages in live mode (no stack traces)
- [ ] Error logging configured (capture errors without exposing to users)
- [ ] Sentry or equivalent error tracking set up (optional but recommended)

---

## 3. Privacy & DPDP Compliance

### Privacy Configuration Checklist

- [ ] **Consent enforcement** active (explicit user consent required)
- [ ] **Data minimization** verified (no raw text storage, SHA-256 hashing only)
- [ ] **Privacy-safe logging** enabled (URLs/OTPs/PINs masked)
- [ ] **Privacy headers** returned in responses (X-Privacy-Mode, X-Detection-Mode)
- [ ] **Audit mode** documented (PRIVACY_AUDIT_MODE for zero-persistence testing)
- [ ] **Data retention** policy configured (default 30 days for anonymized records)

### DPDP Act 2023 Requirements

- [ ] Privacy policy document created and accessible
- [ ] User consent mechanism visible and clear
- [ ] Data deletion on request mechanism documented
- [ ] Purpose limitation enforced (data used only for fraud detection)
- [ ] Data processing notice displayed (what we collect, why, how long)

---

## 4. Monitoring Hooks

### Application Monitoring

Set up monitoring for:

#### Rate Limiting Events
```python
# Monitor these log events:
- "rate_limit_exceeded" → Track frequency per IP
- "rate_limit_warning" → Alert when approaching limits
```

#### Abuse Detection Events
```python
# Monitor these log events:
- "abuse_pattern_detected" → Track spam attempts
- "input_validation_failed" → Track rejected inputs
- "consent_validation_failed" → Track consent rejections
```

#### Performance Metrics
```python
# Track these metrics:
- processing_time_ms → P50, P95, P99 latency
- timeout_errors → LLM timeout rate
- degraded_mode_rate → % of requests in rules-only mode
```

#### Error Monitoring
```python
# Alert on these errors:
- "analysis_failed" → Internal errors
- HTTPException 500 → Server errors
- LLM errors → AI service failures
```

### Recommended Monitoring Stack

1. **Application Logs**: Structured JSON logging to file/stdout
2. **Error Tracking**: Sentry, Rollbar, or CloudWatch
3. **Metrics**: Prometheus + Grafana or CloudWatch Metrics
4. **Alerts**: PagerDuty, Opsgenie, or CloudWatch Alarms

### Key Metrics to Track

| Metric | Warning Threshold | Critical Threshold | Action |
|--------|-------------------|-------------------|--------|
| Rate limit exceeded/hour | >10 | >50 | Investigate abuse, consider IP blocking |
| Abuse patterns detected/hour | >5 | >20 | Review patterns, update detection rules |
| Processing time P95 | >2s | >5s | Optimize rules, check LLM latency |
| Error rate | >1% | >5% | Investigate root cause, rollback if needed |
| Consent rejection rate | >20% | >50% | Review UX, clarify consent messaging |
| LLM timeout rate | >10% | >30% | Check LLM service, increase timeout |

---

## 5. Pre-Launch Testing

### Functional Testing

- [ ] **Live mode behavior** verified (stricter limits, hidden debug info)
- [ ] **Rate limiting** tested (confirm 50/day, 10/min enforcement)
- [ ] **Input validation** tested (reject >2000 chars, accept ≤2000)
- [ ] **Abuse detection** tested (spam, excessive URLs, binary data rejected)
- [ ] **Consent flow** tested (reject without consent, accept with consent)
- [ ] **Privacy headers** verified (X-Privacy-Mode, X-Detection-Mode present)
- [ ] **Error messages** verified (friendly, no stack traces in live mode)
- [ ] **HIGH risk warnings** verified (stronger warnings in live mode)

### Performance Testing

- [ ] **Load testing** completed (simulate expected traffic)
- [ ] **Stress testing** completed (test beyond expected limits)
- [ ] **LLM degradation** tested (verify rules-only mode works)
- [ ] **Timeout handling** tested (verify graceful degradation)

### Security Testing

- [ ] **Input fuzzing** completed (test with malformed/malicious inputs)
- [ ] **Rate limit bypass** tested (verify limits cannot be circumvented)
- [ ] **Privacy leakage** tested (verify no PII in logs/responses)
- [ ] **CORS** tested (verify only allowed origins can access API)

---

## 6. Deployment Steps

### Backend Deployment

1. **Update environment variables** in production `.env`
2. **Install dependencies**: `cd backend && pip install -r requirements.txt`
3. **Run migrations** (if database configured)
4. **Start application**: `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4`
5. **Configure reverse proxy** (nginx/apache) with HTTPS
6. **Enable firewall** (allow only 80/443)
7. **Set up process manager** (systemd, supervisor, PM2)

### Frontend Deployment

1. **Update environment variables** in production `.env`
2. **Install dependencies**: `cd frontend && pip install -r requirements.txt`
3. **Start Streamlit**: `streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0`
4. **Configure reverse proxy** with HTTPS
5. **Set up process manager**

### Post-Deployment Verification

- [ ] Health check endpoint responding: `/status`
- [ ] Rate limits enforced (test with multiple requests)
- [ ] Input validation working (test with >2000 chars)
- [ ] Abuse detection active (test with spam patterns)
- [ ] Privacy headers present in responses
- [ ] Error tracking receiving events (trigger test error)
- [ ] Logs being written correctly
- [ ] HTTPS working (SSL certificate valid)

---

## 7. Post-Launch Monitoring

### First 24 Hours

Monitor closely:
- [ ] Error rate <1%
- [ ] P95 latency <2s
- [ ] Rate limit exceeded events <10/hour
- [ ] Abuse detection events <5/hour
- [ ] No critical errors in logs

### First Week

Review:
- [ ] User feedback on consent flow
- [ ] False positive rate (legitimate users blocked)
- [ ] False negative rate (fraud not detected)
- [ ] LLM timeout rate
- [ ] Degraded mode frequency

### Ongoing

Establish routine:
- [ ] Weekly review of error logs
- [ ] Monthly review of abuse patterns
- [ ] Quarterly security audit
- [ ] Regular dependency updates
- [ ] Regular performance optimization

---

## 8. Rollback Plan

If issues arise post-launch:

1. **Immediate Actions**
   - Switch APP_MODE back to `demo` (relaxes limits)
   - Disable LLM if causing timeouts (`LLM_ENABLED=false`)
   - Enable debug info temporarily if needed (`SHOW_DEBUG_INFO=true`)
   - Restart services with safe configuration

2. **Investigation**
   - Review error logs for root cause
   - Check monitoring dashboards for anomalies
   - Analyze rate limit and abuse detection events
   - Review user feedback/complaints

3. **Resolution**
   - Apply hotfix if issue identified
   - Test fix in staging environment
   - Re-deploy with fix
   - Monitor closely for 24 hours

---

## 9. Communication Plan

### User Communication

- [ ] Status page set up (optional: status.yourdomain.com)
- [ ] Incident notification channel defined (email, Slack, etc.)
- [ ] Planned maintenance windows scheduled
- [ ] User documentation published

### Internal Communication

- [ ] Launch announcement sent to team
- [ ] Monitoring access provided to team members
- [ ] Incident response process documented
- [ ] On-call rotation established (if applicable)

---

## 10. Final Checklist Summary

### ✅ Pre-Launch (Complete All Before Going Live)

- [ ] Environment variables configured (APP_MODE=live)
- [ ] Security flags verified (rate limits, abuse throttling, debug off)
- [ ] Privacy compliance verified (consent, hashing, logging)
- [ ] Monitoring and alerting configured
- [ ] Testing completed (functional, performance, security)
- [ ] Deployment process documented
- [ ] Rollback plan documented
- [ ] Team briefed on launch

### 📊 Post-Launch (Monitor Continuously)

- [ ] Monitor error rate (<1%)
- [ ] Monitor performance (P95 <2s)
- [ ] Monitor rate limiting (flag excessive blocks)
- [ ] Monitor abuse detection (review patterns)
- [ ] Monitor user feedback
- [ ] Review logs daily (first week)

---

## Support & Resources

- **Backend API Documentation**: `/docs` endpoint (Swagger UI)
- **Privacy Documentation**: `PRIVACY_COMPLIANCE.md`
- **Security Documentation**: `SECURITY.md`
- **Risk Monitoring**: `LAUNCH_RISKS_MONITORING.md`
- **Support Contact**: [Your support email/Slack channel]

---

## Notes

- This checklist assumes deployment on a single server or VPS. Adjust for containerized/cloud deployments.
- For AWS/Azure/GCP, integrate with cloud-native monitoring (CloudWatch, Azure Monitor, Stackdriver).
- Consider adding WAF (Web Application Firewall) for additional protection.
- Regularly update this checklist based on production learnings.

**Last Updated**: December 2024
**Version**: 1.0
