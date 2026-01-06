# 🔄 Production Upgrade Instructions

## Quick Upgrade (5 minutes)

Follow these steps to upgrade your local MVP to the production-hardened version.

---

## Step 1: Update Dependencies

### **Backend:**
```powershell
cd backend

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Upgrade to new dependencies
pip install -r requirements.txt --upgrade

# Optional: Install dev dependencies
pip install -r requirements-dev.txt
```

### **Frontend:**
```powershell
cd frontend

# Install streamlit if needed
pip install -r requirements.txt
```

---

## Step 2: Update Environment Configuration

```powershell
cd backend

# Backup current .env
Copy-Item .env .env.backup

# Compare with new template
code .env.example

# Add new required variables to your .env:
# - LOG_LEVEL=DEBUG
# - MAX_REQUEST_SIZE_KB=100
# - RATE_LIMIT_PER_MINUTE=20
```

### **Minimum Required Variables:**
```env
ENVIRONMENT=development
OPENAI_API_KEY=sk-proj-your-key-here
ALLOWED_ORIGINS=http://localhost:8501
RATE_LIMIT_PER_MINUTE=20
MAX_REQUEST_SIZE_KB=100
```

---

## Step 3: Test the Upgrade

### **Start Backend:**
```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

**Expected Output:**
```json
{
  "event": "application_starting",
  "version": "1.0.0",
  "environment": "development"
}
{
  "event": "llm_service_initialized",
  "provider": "openai"
}
{
  "event": "services_initialized",
  "rules_count": 12
}
{
  "event": "application_ready",
  "message": "Fraud Prevention API is ready to accept requests"
}
```

### **Test Health Endpoints:**
```powershell
# Health check
Invoke-WebRequest http://localhost:8000/health | ConvertFrom-Json

# Readiness check
Invoke-WebRequest http://localhost:8000/ready | ConvertFrom-Json
```

### **Test Analysis Endpoint:**
```powershell
$body = @{
    text = "Urgent! Pay Rs.999 via UPI immediately or account will be blocked."
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body | Select-Object -ExpandProperty Content | ConvertFrom-Json
```

**Expected:** Should return risk analysis with `request_id` and `processing_time_ms` fields.

---

## Step 4: Verify New Features

### **1. Rate Limiting:**
```powershell
# Send 25 requests quickly (should get rate limited)
1..25 | ForEach-Object {
    Invoke-WebRequest -Uri "http://localhost:8000/health" -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 100
}
```

**Expected:** Some requests return 429 (Too Many Requests)

### **2. Request Size Limiting:**
```powershell
# Try to send a huge request
$bigText = "A" * 200000  # 200KB
$body = @{ text = $bigText } | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body -ErrorAction SilentlyContinue
```

**Expected:** 413 (Request Entity Too Large)

### **3. Input Sanitization:**
```powershell
# Try malicious input
$body = @{
    text = "Test <script>alert('xss')</script> injection"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/v1/analyze" `
  -Method POST `
  -ContentType "application/json" `
  -Body $body | ConvertFrom-Json
```

**Expected:** Script tags removed/escaped, analysis proceeds

### **4. Structured Logging:**
Check terminal output - should see JSON logs:
```json
{
  "event": "request_received",
  "method": "POST",
  "path": "/v1/analyze",
  "client_ip": "127.0.0.1"
}
```

---

## Step 5: Update Frontend (Optional)

The Streamlit frontend should work without changes, but you can update to see new response fields:

```python
# In streamlit_app.py, after getting response:
st.metric("Request ID", response["request_id"])
st.metric("Processing Time", f"{response['processing_time_ms']:.2f} ms")
```

---

## Troubleshooting

### **Import Errors:**
```
ImportError: cannot import name 'get_logger' from 'app.logging_config'
```

**Fix:**
```powershell
pip install structlog python-json-logger --upgrade
```

### **SlowAPI Not Found:**
```
ModuleNotFoundError: No module named 'slowapi'
```

**Fix:**
```powershell
pip install slowapi
```

### **Rate Limiting Not Working:**
- Check `REDIS_URL` in `.env` (use `memory://` for local testing)
- Restart backend after changing `.env`

### **Logs Not JSON Format:**
- Check `ENVIRONMENT` variable
- Try: `ENVIRONMENT=production python -m uvicorn app.main:app`

---

## Rollback (If Needed)

### **Restore Old Version:**
```powershell
cd backend

# Restore old .env
Copy-Item .env.backup .env

# Reinstall old dependencies (if you have backup)
pip install fastapi==0.109.0 uvicorn==0.27.0 pydantic==2.5.0

# Restart
python -m uvicorn app.main:app --reload
```

---

## Verification Checklist

- [ ] Backend starts without errors
- [ ] `/health` endpoint returns full status
- [ ] `/ready` endpoint returns 200
- [ ] `/v1/analyze` works and includes `request_id`
- [ ] Logs are JSON formatted
- [ ] Rate limiting triggers after 20 requests/minute
- [ ] Large requests (>100KB) are rejected
- [ ] Frontend connects and works
- [ ] No PII in logs (check for raw user text)

---

## Next Steps After Upgrade

1. **Review logs** - Ensure JSON format and no sensitive data
2. **Test all features** - Run through example scenarios
3. **Read PRODUCTION_GUIDE.md** - Understand all new features
4. **Configure monitoring** - Setup log aggregation
5. **Plan deployment** - Review Docker/Kubernetes configs

---

## Questions?

Check:
- `PRODUCTION_GUIDE.md` - Full production documentation
- `backend/app/config.py` - Environment validation
- `backend/app/logging_config.py` - Logging setup
- `backend/app/middleware.py` - Security middleware

Your MVP is now production-ready! 🚀
