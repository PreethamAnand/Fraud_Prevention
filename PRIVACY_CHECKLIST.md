# Privacy Implementation - Developer Checklist

## ✅ Quick Verification Guide

Use this checklist to verify the privacy implementation is working correctly.

---

## 🔍 Pre-Deployment Checklist

### 1. Environment Configuration

- [ ] `.env` file contains privacy variables:
  ```bash
  PRIVACY_AUDIT_MODE=false
  ENABLE_PERSISTENCE=false
  HASH_ALGORITHM=sha256
  ```

- [ ] `.env` file is in `.gitignore` (never commit!)

- [ ] `.env.example` updated with privacy variables

### 2. Code Verification

- [ ] `backend/app/privacy.py` exists (500+ lines)
- [ ] `backend/app/models.py` has consent validator
- [ ] `backend/app/main.py` imports privacy utilities
- [ ] `/v1/analyze` endpoint validates consent
- [ ] `/v1/privacy` endpoint exists

### 3. Testing

- [ ] Backend server starts without errors:
  ```bash
  cd backend
  python -m uvicorn app.main:app --reload --port 8000
  ```

- [ ] Privacy test suite passes:
  ```bash
  python test_privacy.py
  # Should show: 7/7 tests passed
  ```

- [ ] Manual consent rejection test:
  ```bash
  curl -X POST http://localhost:8000/v1/analyze \
    -H "Content-Type: application/json" \
    -d '{"text": "Test", "options": {"consent": false}}'
  
  # Should return: 403 Forbidden
  ```

- [ ] Manual valid request test:
  ```bash
  curl -X POST http://localhost:8000/v1/analyze \
    -H "Content-Type: application/json" \
    -d '{
      "text": "I am from RBI. Pay Rs 999 now.",
      "options": {"consent": true}
    }'
  
  # Should return: 200 OK with privacy headers
  ```

### 4. Privacy Headers Verification

- [ ] Test response includes these headers:
  ```
  X-Privacy-Mode: standard
  X-Detection-Mode: RULES_PLUS_AI
  X-Consent-Required: true
  X-Consent-Granted: true
  X-DPDP-Compliant: true
  X-Data-Retention: none
  ```

- [ ] Verify with curl:
  ```bash
  curl -i http://localhost:8000/v1/analyze ... | grep "X-"
  ```

### 5. Privacy Info Endpoint

- [ ] Privacy endpoint responds:
  ```bash
  curl http://localhost:8000/v1/privacy | jq
  ```

- [ ] Response includes compliance info:
  ```json
  {
    "compliance": {
      "dpdp_act_2023": true,
      "explicit_consent_required": true
    }
  }
  ```

### 6. Evidence Sanitization

- [ ] Test with sensitive data:
  ```bash
  curl -X POST http://localhost:8000/v1/analyze \
    -d '{
      "text": "Visit http://phishing.com. OTP: 123456",
      "options": {"consent": true}
    }'
  ```

- [ ] Response timeline should show:
  - `[URL_REDACTED]` instead of actual URL
  - `[OTP_REDACTED]` instead of OTP digits

### 7. Logging Verification

- [ ] Check logs for privacy compliance:
  ```bash
  tail -f logs/app.log
  ```

- [ ] Verify logs contain:
  - ✅ `text_hash` (8-digit hash)
  - ✅ `privacy_safe: true` marker
  - ❌ NO raw user text
  - ❌ NO URLs, OTPs, PINs

### 8. Audit Mode Testing

- [ ] Enable audit mode in `.env`:
  ```bash
  PRIVACY_AUDIT_MODE=true
  ```

- [ ] Restart backend

- [ ] Check audit mode status:
  ```bash
  curl http://localhost:8000/v1/privacy | jq '.audit_mode'
  ```

- [ ] Verify response shows:
  ```json
  {
    "audit_mode_enabled": true,
    "rules_only_mode": true,
    "data_retention": "none"
  }
  ```

---

## 🚀 Deployment Checklist

### Before Deploying

- [ ] All tests pass (7/7)
- [ ] No PII in logs (verified manually)
- [ ] Privacy headers present in responses
- [ ] Consent rejection returns 403
- [ ] Documentation reviewed
- [ ] Security team approval (if required)

### Production Environment

- [ ] Set `ENVIRONMENT=production`
- [ ] Set `PRIVACY_AUDIT_MODE` based on requirements
- [ ] Set `ENABLE_PERSISTENCE=false` (recommended)
- [ ] Use HTTPS (required for production)
- [ ] Review CORS settings (`ALLOWED_ORIGINS`)

### Post-Deployment

- [ ] Test live endpoint with consent rejection
- [ ] Verify privacy headers in production
- [ ] Monitor logs for PII leakage
- [ ] Set up alerts for consent rejection rate

---

## 🧪 Quick Test Commands

### Test 1: Consent Rejection (Should Fail)
```bash
curl -X POST https://your-domain.com/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "Test", "options": {"consent": false}}'

# Expected: 403 Forbidden
```

### Test 2: Valid Request (Should Succeed)
```bash
curl -X POST https://your-domain.com/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "I am from RBI. Pay Rs 999.",
    "options": {"consent": true}
  }'

# Expected: 200 OK with privacy headers
```

### Test 3: Privacy Info
```bash
curl https://your-domain.com/v1/privacy | jq

# Expected: Compliance info with dpdp_act_2023: true
```

### Test 4: Check Headers
```bash
curl -i https://your-domain.com/v1/analyze \
  -d '{"text": "Test", "options": {"consent": true}}' \
  | grep "X-"

# Expected: See all privacy headers
```

---

## 🔧 Troubleshooting

### Issue: Consent rejection not working

**Symptoms:** Request with `consent: false` returns 200 instead of 403

**Check:**
1. Is `privacy.py` imported in `main.py`?
   ```python
   from app.privacy import validate_consent, ConsentError
   ```

2. Is consent validation code present in `/v1/analyze`?
   ```python
   try:
       validate_consent(consent=body.options.consent)
   except ConsentError as e:
       raise HTTPException(status_code=403, ...)
   ```

3. Restart backend server

---

### Issue: Privacy headers missing

**Symptoms:** Response doesn't include `X-Privacy-Mode` header

**Check:**
1. Is `get_privacy_headers()` called in `/v1/analyze`?
   ```python
   privacy_headers = get_privacy_headers(...)
   return JSONResponse(content=..., headers=privacy_headers)
   ```

2. Are headers being stripped by a proxy?

---

### Issue: Raw text in logs

**Symptoms:** Actual user text appears in logs

**Check:**
1. Is `log_analysis_request()` used instead of direct `logger.info()`?
   ```python
   # ✅ Good
   log_analysis_request(request_id=..., text=body.text, ...)
   
   # ❌ Bad
   logger.info("request", text=body.text)
   ```

2. Is `sanitize_for_logging()` applied to evidence?
   ```python
   evidence_safe = sanitize_for_logging(match.evidence)
   ```

---

### Issue: Audit mode not working

**Symptoms:** LLM still running in audit mode

**Check:**
1. Is `PRIVACY_AUDIT_MODE=true` in `.env`?

2. Is `.env` being loaded?
   ```python
   from dotenv import load_dotenv
   load_dotenv()
   ```

3. Is audit mode check present?
   ```python
   if privacy_config.is_audit_mode():
       llm_available = False
   ```

---

## 📊 Success Criteria

### All Green ✅

- ✅ 7/7 tests passing
- ✅ Consent rejection returns 403
- ✅ Privacy headers present
- ✅ No PII in logs
- ✅ Evidence sanitized
- ✅ Audit mode functional
- ✅ Documentation complete

### Ready for Production

When all criteria met:
1. Get security team approval
2. Deploy to staging first
3. Run tests in staging
4. Deploy to production
5. Monitor for 24 hours

---

## 📚 Documentation Reference

1. **PRIVACY_COMPLETE_SUMMARY.md** - Executive summary
2. **PRIVACY_IMPLEMENTATION.md** - Full implementation guide
3. **PRIVACY_ENFORCEMENT_EXPLAINED.md** - Technical deep dive
4. **PRIVACY_ENV_QUICK_REFERENCE.md** - Environment variables

---

## 🎯 Quick Command Reference

```bash
# Start backend
cd backend
python -m uvicorn app.main:app --reload --port 8000

# Run tests
python test_privacy.py

# Check privacy info
curl http://localhost:8000/v1/privacy | jq

# Test consent rejection
curl -X POST http://localhost:8000/v1/analyze \
  -d '{"text": "Test", "options": {"consent": false}}'

# Test valid request
curl -X POST http://localhost:8000/v1/analyze \
  -d '{"text": "Test", "options": {"consent": true}}'

# Check logs
tail -f logs/app.log | grep privacy_safe
```

---

**Checklist Version:** 1.0  
**Last Updated:** January 6, 2026  
**Status:** Ready for Production ✅
