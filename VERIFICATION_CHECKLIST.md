# ✅ PRODUCTION UPGRADE - VERIFICATION CHECKLIST

Use this checklist to verify your upgrade was successful.

---

## 📋 PRE-UPGRADE VERIFICATION (Before you start)

- [ ] Backup current `.env` file
- [ ] Note current Python version (3.9+)
- [ ] Backend virtual environment exists
- [ ] Have OpenAI API key ready (optional but recommended)

---

## 🔧 INSTALLATION VERIFICATION

### **Dependencies Installed:**
- [ ] Run `pip install -r backend/requirements.txt`
- [ ] Verify no errors during installation
- [ ] Check `slowapi` is installed: `pip show slowapi`
- [ ] Check `structlog` is installed: `pip show structlog`

### **Frontend Setup (Optional):**
- [ ] Run `pip install -r frontend/requirements.txt`
- [ ] Verify streamlit installed: `pip show streamlit`

### **Development Dependencies (Optional):**
- [ ] Run `pip install -r backend/requirements-dev.txt`
- [ ] Verify pytest installed: `pip show pytest`

---

## 🎯 STARTUP VERIFICATION

### **Backend Startup:**
```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

- [ ] No import errors
- [ ] No AttributeError for new modules
- [ ] See logs with `event: "application_starting"`
- [ ] See logs with `event: "application_ready"`
- [ ] Exits cleanly with Ctrl+C

### **Expected Log Output:**
- [ ] `event: "application_starting"`
- [ ] `event: "environment_validation"`
- [ ] `event: "environment_validated"` OR `event: "startup_degraded_mode"`
- [ ] `event: "llm_service_initialized"`
- [ ] `event: "services_initialized"`
- [ ] `event: "application_ready"`

---

## 🏥 HEALTH ENDPOINT VERIFICATION

### **Test `/health`:**
```powershell
curl http://localhost:8000/health | ConvertFrom-Json | ConvertTo-Json
```

**Expected Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development",
  "timestamp": "2026-01-05T...",
  "services": {
    "rules_engine": "operational",
    "llm_service": "operational|degraded",
    "caching": "disabled",
    "audit_logging": "disabled"
  },
  "degraded_mode": false|true
}
```

- [ ] Status is "healthy"
- [ ] All services listed
- [ ] Has `degraded_mode` field
- [ ] Has `timestamp` field

### **Test `/ready`:**
```powershell
curl http://localhost:8000/ready | ConvertFrom-Json
```

**Expected Response:**
```json
{
  "ready": true,
  "timestamp": "2026-01-05T..."
}
```

- [ ] Returns 200 status
- [ ] `ready: true`
- [ ] Has timestamp

---

## 🔍 API ENDPOINT VERIFICATION

### **Test `/v1/analyze`:**
```powershell
$body = @{
    text = "Urgent! Pay Rs.999 via UPI immediately or account will be blocked."
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body

$response.Content | ConvertFrom-Json | ConvertTo-Json
```

**Expected Response Fields:**
- [ ] `risk_level` (string: "low"/"medium"/"high")
- [ ] `risk_score` (integer: 0-100)
- [ ] `rule_score` (integer: 0-100)
- [ ] `llm_score` (integer: 0-100)
- [ ] `detected_indicators` (array of strings)
- [ ] `explanation` (string)
- [ ] `recommended_action` (string)
- [ ] `confidence` (string)
- [ ] `rule_matches` (array)
- [ ] `request_id` (UUID string) ← **NEW**
- [ ] `processing_time_ms` (number) ← **NEW**
- [ ] `degraded` (boolean) ← **NEW**

### **Verify Response Values:**
- [ ] `request_id` matches UUID pattern
- [ ] `processing_time_ms` is between 50-2000
- [ ] `risk_level` is one of: low, medium, high
- [ ] `risk_score` is 0-100
- [ ] For test message: should be "high" risk

---

## 🔐 SECURITY FEATURES VERIFICATION

### **1. Rate Limiting Test:**
```powershell
# Send 25 requests rapidly
1..25 | ForEach-Object {
    try {
        Invoke-WebRequest -Uri "http://localhost:8000/health" `
          -ErrorAction SilentlyContinue
    } catch {
        Write-Host "Request $_: $($.Exception.Response.StatusCode.Value)"
    }
}
```

- [ ] First 20 requests succeed (200)
- [ ] Later requests return 429 (Too Many Requests)
- [ ] See error: "rate_limit_exceeded"

### **2. Request Size Limit Test:**
```powershell
$bigText = "A" * 200000  # 200KB
$body = @{ text = $bigText } | ConvertTo-Json

try {
    Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
      -Method POST `
      -ContentType "application/json" `
      -Body $body -ErrorAction Stop
} catch {
    Write-Host "Status: $($_.Exception.Response.StatusCode.Value)"
}
```

- [ ] Returns 413 (Request Entity Too Large)
- [ ] See error: "Request body too large"

### **3. Input Sanitization Test:**
```powershell
$body = @{
    text = "Test <script>alert('xss')</script> injection"
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body

$response.Content | ConvertFrom-Json
```

- [ ] Request succeeds (200)
- [ ] Script tags are escaped/removed
- [ ] Analysis completes normally
- [ ] No XSS vulnerability

### **4. Malicious Pattern Test:**
```powershell
$body = @{
    text = "'; DROP TABLE users; --"
} | ConvertTo-Json

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
      -Method POST `
      -ContentType "application/json" `
      -Body $body -ErrorAction Stop
    Write-Host "Status: 200 or error with detail"
} catch {
    Write-Host "Status: $($_.Exception.Response.StatusCode.Value)"
}
```

- [ ] Either returns 400 with malicious pattern message
- [ ] Or proceeds normally (pattern detected in analysis)

---

## 📊 LOGGING VERIFICATION

### **Check Terminal Logs Are JSON:**
Look at backend terminal for log entries:

- [ ] Logs start with `{`
- [ ] Logs contain `"event"` field
- [ ] Logs contain `"timestamp"` field
- [ ] Can parse as JSON: `| ConvertFrom-Json`

### **Verify No PII in Logs:**
Search logs for:
- [ ] NO raw user text from requests
- [ ] NO API keys visible
- [ ] NO passwords in logs
- [ ] Instead see: `text_hash`, `text_length`

### **Check Request Tracing:**
- [ ] Every request has `"request_id"` in logs
- [ ] Same `request_id` appears in multiple logs
- [ ] Can trace request through entire system

### **Check Performance Logging:**
- [ ] Logs contain `"duration_ms"` or `"processing_time_ms"`
- [ ] Values are reasonable (50-2000ms)
- [ ] Can identify slow requests

---

## 🌐 FRONTEND VERIFICATION (Optional)

### **Start Streamlit:**
```powershell
streamlit run frontend/streamlit_app.py
```

- [ ] Opens at http://localhost:8501
- [ ] All examples load
- [ ] Can paste custom message
- [ ] Analysis works
- [ ] Displays risk level and scores
- [ ] Shows new `request_id` field (if UI updated)
- [ ] Shows `processing_time_ms` (if UI updated)

---

## ⚙️ CONFIGURATION VERIFICATION

### **Check `.env` File:**
```powershell
cat backend\.env
```

- [ ] File exists
- [ ] Contains `ENVIRONMENT=development` (or staging/production)
- [ ] If set: `OPENAI_API_KEY=sk-proj-...`
- [ ] Contains rate limit settings (optional)

### **Verify Configuration Loading:**
Check logs for:
- [ ] `"event": "environment_validation"`
- [ ] No errors in validation
- [ ] `degraded_mode: false` if LLM key set
- [ ] `degraded_mode: true` if no LLM key (expected)

---

## 🚀 PRODUCTION SETTINGS TEST

### **Set Production Mode:**
```powershell
# In .env, change:
ENVIRONMENT=production
LOG_LEVEL=INFO
```

### **Restart Backend and Verify:**
- [ ] No `/docs` endpoint (curl returns 404)
- [ ] `/redoc` not available
- [ ] API still works
- [ ] Logs are still JSON
- [ ] Errors less verbose (no details in prod)

### **Restore Development Mode:**
```powershell
# In .env, change back:
ENVIRONMENT=development
```

---

## 📈 PERFORMANCE VERIFICATION

### **Measure Response Time:**
```powershell
$times = @()
1..10 | ForEach-Object {
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    Invoke-WebRequest http://localhost:8000/health | Out-Null
    $sw.Stop()
    $times += $sw.ElapsedMilliseconds
}
$avg = ($times | Measure-Object -Average).Average
Write-Host "Average response time: $avg ms"
```

- [ ] Average response time under 200ms
- [ ] Min time: 10-50ms
- [ ] Max time: 200-500ms
- [ ] No timeouts

### **Check Processing Time in Response:**
```powershell
$response = Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
  -Method POST `
  -ContentType "application/json" `
  -Body (@{text="Test message"} | ConvertTo-Json)
  
$json = $response.Content | ConvertFrom-Json
Write-Host "Processing time: $($json.processing_time_ms) ms"
```

- [ ] `processing_time_ms` is between 50-2000
- [ ] Typically 100-500ms (depends on LLM)

---

## 🔄 UPGRADE ARTIFACTS VERIFICATION

### **Check All New Files Exist:**
- [ ] `backend/app/config.py`
- [ ] `backend/app/logging_config.py`
- [ ] `backend/app/middleware.py`
- [ ] `backend/app/security.py`
- [ ] `backend/requirements-dev.txt`
- [ ] `frontend/requirements.txt`
- [ ] `PRODUCTION_READY.md`
- [ ] `PRODUCTION_GUIDE.md`
- [ ] `UPGRADE_INSTRUCTIONS.md`
- [ ] `PRODUCTION_CHANGES.md`
- [ ] `CHANGE_LOG.md`
- [ ] `setup_production.ps1`

### **Check Modified Files:**
- [ ] `backend/requirements.txt` (contains slowapi, structlog)
- [ ] `backend/.env.example` (contains new variables)
- [ ] `backend/app/main.py` (450+ lines)
- [ ] `backend/app/services/llm_service.py` (has logging)

---

## 🧪 FULL INTEGRATION TEST

### **Complete Test Flow:**
```powershell
# 1. Start fresh
cd backend
.\venv\Scripts\Activate.ps1

# 2. Start server (in new terminal)
python -m uvicorn app.main:app --reload

# 3. Test health
curl http://localhost:8000/health

# 4. Test readiness
curl http://localhost:8000/ready

# 5. Test analysis
curl -X POST http://localhost:8000/v1/analyze `
  -H "Content-Type: application/json" `
  -d '{"text":"Test fraud message"}'

# 6. Check logs
# (View in backend terminal)

# 7. Test rate limiting
# (Send 25 requests)

# 8. Test frontend (optional)
streamlit run frontend/streamlit_app.py
```

**Pass Criteria:**
- [ ] All endpoints respond correctly
- [ ] Logs are JSON formatted
- [ ] Rate limiting works
- [ ] No errors in terminal
- [ ] Response includes new fields

---

## ✅ FINAL VERIFICATION

### **All Tests Passed?**
- [ ] Startup verification: ✅
- [ ] Health endpoint: ✅
- [ ] Readiness endpoint: ✅
- [ ] Analysis endpoint: ✅
- [ ] Security features: ✅
- [ ] Logging format: ✅
- [ ] Performance: ✅
- [ ] Configuration: ✅
- [ ] Production mode: ✅
- [ ] File artifacts: ✅

### **Ready for Production?**
- [ ] All checks above passed
- [ ] Documentation reviewed
- [ ] Configuration understood
- [ ] Monitoring plan ready
- [ ] Rollback plan ready

---

## 🎯 SIGN-OFF

**Date:** _______________  
**Verified By:** _______________  
**Status:** 
- [ ] Development Ready
- [ ] Staging Ready
- [ ] Production Ready

---

## 📞 IF SOMETHING FAILS

**Check:**
1. `UPGRADE_INSTRUCTIONS.md` - Troubleshooting section
2. `PRODUCTION_GUIDE.md` - Feature documentation
3. Backend terminal output - Check for errors
4. `.env` file - Verify configuration
5. Code comments - Understanding "why"

---

**Verification Complete!** 🎉

You're ready to deploy to production.

---

**Next Steps:**
1. Deploy to staging environment
2. Monitor logs and alerts
3. Test full user flow
4. Deploy to production
5. Setup monitoring
6. Configure alerts

**Questions?** Review the documentation files - they have detailed explanations and examples.
