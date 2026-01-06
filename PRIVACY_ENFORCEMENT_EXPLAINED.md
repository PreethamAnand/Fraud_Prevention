# Privacy Enforcement Explanation

## How Privacy Controls Work in the Fraud Detection System

**Author:** Backend Engineering Team  
**Date:** January 6, 2026  
**Compliance:** India DPDP Act 2023

---

## 🎯 Architecture Overview

The privacy system operates at **three enforcement layers**:

```
┌─────────────────────────────────────────────────────────────┐
│                      USER REQUEST                           │
│   { text: "...", options: { consent: true } }              │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│               LAYER 1: PYDANTIC VALIDATION                  │
│   AnalysisOptions.validate_consent_required()               │
│   → Reject if consent != true                               │
│   → Return 422 Validation Error                             │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│               LAYER 2: MIDDLEWARE CHECK                     │
│   validate_consent() in /v1/analyze                         │
│   → Double-check consent value                              │
│   → Return 403 Forbidden if invalid                         │
│   → Log consent decision                                    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│               LAYER 3: DATA MINIMIZATION                    │
│   → Hash text instead of storing                            │
│   → Sanitize evidence before logging                        │
│   → Mask URLs, OTPs, PINs in responses                      │
│   → Add privacy headers to response                         │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   PRIVACY-SAFE RESPONSE                     │
│   + X-Privacy-Mode header                                   │
│   + X-DPDP-Compliant: true                                  │
│   + Sanitized evidence                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔐 Layer 1: Pydantic Validation

**File:** `backend/app/models.py`  
**Purpose:** First line of defense - validate at model level

### Implementation

```python
class AnalysisOptions(BaseModel):
    """User options for analysis"""
    consent: bool = Field(
        ..., 
        description="REQUIRED: User explicitly consents to text analysis"
    )
    
    @field_validator('consent')
    @classmethod
    def validate_consent_required(cls, v: bool) -> bool:
        """Ensure consent is explicitly True"""
        if v is not True:
            raise ValueError(
                "Explicit consent is required. "
                "Set 'consent: true' to proceed."
            )
        return v
```

### What Happens

1. **User sends request** with `consent: false`
2. **Pydantic validator runs** before request reaches endpoint
3. **ValueError raised** with clear message
4. **FastAPI converts** to 422 Unprocessable Entity
5. **User sees error** in response body

### Example Flow

```python
# Request
POST /v1/analyze
{
  "text": "Test",
  "options": {
    "consent": false  # ❌ Invalid
  }
}

# Pydantic Validation
→ validate_consent_required() called
→ v is False
→ Raise ValueError

# FastAPI Response
422 Unprocessable Entity
{
  "detail": [
    {
      "type": "value_error",
      "loc": ["body", "options", "consent"],
      "msg": "Explicit consent is required. Set 'consent: true' to proceed."
    }
  ]
}
```

---

## 🛡️ Layer 2: Middleware Enforcement

**File:** `backend/app/main.py`  
**Purpose:** Second check - enforce at business logic level

### Implementation

```python
@app.post("/v1/analyze")
async def analyze_text(request: Request, body: AnalyzeRequest):
    """Analyze text with consent enforcement"""
    
    # STEP 0: CONSENT VALIDATION (CRITICAL)
    try:
        validate_consent(
            consent=body.options.consent,
            user_id=request_id
        )
    except ConsentError as e:
        logger.warning("consent_validation_failed", message=str(e))
        
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "consent_required",
                "message": str(e),
                "user_friendly_message": (
                    "🔒 Privacy First: We need your explicit consent..."
                ),
                "action_required": "Set 'options.consent: true'"
            }
        )
    
    # Continue with analysis...
```

### What Happens

1. **Request passes Pydantic** (consent was formally valid)
2. **Middleware double-checks** business logic
3. **validate_consent() called** from `privacy.py`
4. **If invalid:** Raise `ConsentError`
5. **Exception handler** returns 403 Forbidden
6. **User-friendly message** explains issue

### validate_consent() Function

```python
def validate_consent(consent: bool, user_id: Optional[str] = None) -> None:
    """
    Validate explicit user consent
    
    Raises:
        ConsentError: If consent is not explicitly True
    """
    if consent is not True:
        logger.warning(
            "consent_rejected",
            consent_value=consent,
            user_id=user_id
        )
        raise ConsentError(
            "Explicit consent required. We need your permission to analyze..."
        )
    
    logger.info("consent_granted", user_id=user_id)
```

### Example Flow

```python
# Even if consent somehow bypassed Pydantic...
body.options.consent = None  # Or any non-True value

# Middleware catches it
→ validate_consent(None, request_id)
→ consent is not True
→ Raise ConsentError

# HTTP Exception Handler
→ Catch ConsentError
→ Return 403 Forbidden
→ Include user-friendly message
```

---

## 🔒 Layer 3: Data Minimization

**File:** `backend/app/privacy.py`  
**Purpose:** Never store/log raw text or PII

### 3.1 Text Hashing

```python
def hash_text(text: str, algorithm: str = "sha256") -> str:
    """
    Create cryptographic hash of input text
    Used for deduplication without storing raw text
    """
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

# Usage
text = "Secret user message"
hash_value = hash_text(text)
# hash_value: "a3f5d8c..."  (64 hex chars)

# Store hash, NOT raw text
record = {
    "text_hash": hash_value,      # ✅ Safe
    "text_length": len(text),     # ✅ Safe
    # "text": text               # ❌ NEVER do this
}
```

### 3.2 Evidence Sanitization

```python
def sanitize_for_logging(text: str) -> str:
    """
    Mask sensitive patterns before logging or returning
    """
    sanitized = text
    
    # Mask URLs
    sanitized = mask_url(sanitized)
    # "Visit http://phishing.com" → "Visit [URL_REDACTED]"
    
    # Mask OTPs
    sanitized = mask_otp(sanitized)
    # "OTP: 123456" → "OTP: [OTP_REDACTED]"
    
    # Mask financial data
    sanitized = mask_financial_data(sanitized)
    # "Card: 1234 5678 9012 3456" → "Card: [CARD_REDACTED]"
    
    return sanitized
```

### 3.3 Privacy-Safe Logging

```python
# ❌ BAD: Never do this
logger.info("analysis_started", user_text=body.text)

# ✅ GOOD: Log hash only
log_analysis_request(
    request_id=request_id,
    text=body.text,  # Will be hashed internally
    consent=body.options.consent,
    detection_mode="STANDARD"
)

# What gets logged:
{
    "event": "analysis_request_received",
    "request_id": "550e8400-e29b-41d4-a716-446655440000",
    "text_hash": "a3f5d8c...",  # First 16 chars of hash
    "text_length": 45,
    "consent_granted": true,
    "privacy_safe": true
}
```

### 3.4 Analysis Record Creation

```python
def create_analysis_record(
    text: str,              # Raw text (will be hashed)
    detected_indicators: List[str],
    risk_score: float,
    risk_level: str,
    detection_mode: str,
    user_consent: bool
) -> Dict[str, Any]:
    """
    Create privacy-safe record
    DOES NOT STORE RAW TEXT
    """
    text_hash = hash_text(text)  # Hash immediately
    
    return {
        "text_hash": text_hash,                    # ✅ Hash
        "text_length": len(text),                  # ✅ Length
        "detected_indicators": detected_indicators, # ✅ IDs only
        "risk_score": risk_score,                  # ✅ Score
        "risk_level": risk_level,                  # ✅ Level
        "timestamp": datetime.utcnow().isoformat(),
        "consent_granted": user_consent,
        "privacy_compliant": True
    }
    # Note: 'text' is never in the record!
```

---

## 📊 Request Flow Example

### Scenario: User analyzes suspicious message

**Step 1: User sends request**

```json
POST /v1/analyze
{
  "text": "I am from RBI. Pay Rs 999 to http://fake-rbi.com. OTP: 123456",
  "options": {
    "consent": true,
    "store_result": false
  }
}
```

**Step 2: Pydantic validation**

```python
# AnalysisOptions model
consent = true  # ✅ Valid
→ Pass validation
```

**Step 3: Middleware consent check**

```python
# In /v1/analyze endpoint
validate_consent(consent=True, user_id="req-123")
→ Consent granted
→ Log: "consent_granted", user_id="req-123"
```

**Step 4: Privacy-safe logging**

```python
log_analysis_request(
    request_id="req-123",
    text="I am from RBI...",  # Will be hashed
    consent=True,
    detection_mode="STANDARD"
)

# Logged output:
{
    "event": "analysis_request_received",
    "request_id": "req-123",
    "text_hash": "8f3a2c1b",        # ✅ Hash only
    "text_length": 62,
    "consent_granted": true,
    "timestamp": "2026-01-06T10:30:00Z"
}
```

**Step 5: Rule evaluation**

```python
# Rules engine processes text
rule_matches = rules_engine.evaluate(body.text)

# Sanitize evidence before storing
for match in rule_matches:
    match.evidence = sanitize_for_logging(match.evidence)
    # "Pay to http://fake-rbi.com" → "Pay to [URL_REDACTED]"
    # "OTP: 123456" → "OTP: [OTP_REDACTED]"
```

**Step 6: Build timeline**

```python
timeline = []
for match in rule_matches:
    timeline.append({
        "step_number": step_num,
        "indicator": match.rule_name,
        "evidence": sanitize_for_logging(match.evidence[:100]),  # ✅ Sanitized
        "severity": "high",
        "source": "rules"
    })
```

**Step 7: Add privacy headers**

```python
privacy_headers = get_privacy_headers(
    detection_mode="RULES_PLUS_AI",
    consent_granted=True,
    audit_mode=False
)

# Headers:
{
    "X-Privacy-Mode": "standard",
    "X-Detection-Mode": "RULES_PLUS_AI",
    "X-Consent-Required": "true",
    "X-Consent-Granted": "true",
    "X-DPDP-Compliant": "true",
    "X-Data-Retention": "none"
}
```

**Step 8: Return response**

```json
HTTP/1.1 200 OK
X-Privacy-Mode: standard
X-Detection-Mode: RULES_PLUS_AI
X-DPDP-Compliant: true

{
  "overall_risk_score": 85,
  "risk_level": "HIGH",
  "mode": "RULES_PLUS_AI",
  "timeline": [
    {
      "step_number": 1,
      "indicator": "impersonation_authority",
      "evidence": "I am from RBI",
      "severity": "high"
    },
    {
      "step_number": 2,
      "indicator": "suspicious_url",
      "evidence": "[URL_REDACTED]",  // ✅ Sanitized
      "severity": "medium"
    }
  ]
}
```

---

## 🔄 Privacy Audit Mode

**Purpose:** Maximum privacy for sensitive environments

### Configuration

```bash
# .env
PRIVACY_AUDIT_MODE=true
ENABLE_PERSISTENCE=false
```

### Behavior Changes

| Feature | Standard Mode | Audit Mode |
|---------|--------------|------------|
| **LLM Analysis** | Optional | ❌ Disabled |
| **Data Storage** | Optional (with consent) | ❌ Disabled |
| **Network Calls** | Allowed | Minimized |
| **Detection Mode** | RULES_PLUS_AI | RULES_ONLY |
| **Logging** | Hash + metadata | Hash only |

### Code Flow

```python
# Check audit mode
audit_mode_info = check_audit_mode()
in_audit_mode = audit_mode_info["audit_mode_enabled"]

# Force rules-only in audit mode
if in_audit_mode:
    logger.info("audit_mode_active", message="LLM disabled")
    llm_available = False  # Force rules-only
else:
    llm_available = llm_analyzer.is_available()

# Block persistence in audit mode
if body.options.store_result and in_audit_mode:
    logger.warning("storage_blocked_audit_mode")
    # Don't create analysis record
```

---

## 📝 Logging Examples

### ❌ BAD: Privacy-Violating Logs

```python
# NEVER do this:
logger.info("analysis", user_text="Secret message")
logger.debug("matched", evidence="OTP: 123456")
logger.info("url_found", url="http://phishing.com")
```

### ✅ GOOD: Privacy-Safe Logs

```python
# Always do this:
logger.info(
    "analysis_request_received",
    request_id="req-123",
    text_hash="8f3a2c1b",     # Hash only
    text_length=62,
    consent_granted=True
)

logger.info(
    "analysis_completed",
    request_id="req-123",
    risk_level="HIGH",
    risk_score=85,
    indicators_detected=3,    # Count, not content
    detection_mode="RULES_ONLY"
)
```

---

## 🧪 Testing Privacy

### Test 1: Consent Rejection

```bash
curl -X POST http://localhost:8000/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Test",
    "options": {"consent": false}
  }'

# Expected: 403 Forbidden
# Response includes user-friendly error message
```

### Test 2: Evidence Sanitization

```python
from app.privacy import sanitize_for_logging

text = "Visit http://phishing.com. OTP: 123456"
sanitized = sanitize_for_logging(text)

assert "[URL_REDACTED]" in sanitized
assert "http://phishing.com" not in sanitized
assert "[OTP_REDACTED]" in sanitized
assert "123456" not in sanitized
```

### Test 3: Privacy Headers

```python
response = requests.post("/v1/analyze", json={...})

assert "X-Privacy-Mode" in response.headers
assert "X-DPDP-Compliant" in response.headers
assert response.headers["X-Consent-Required"] == "true"
```

---

## 🎯 Summary

### Privacy Enforcement Points

1. **Pydantic Validation** - Model-level checks (422 if invalid)
2. **Middleware Check** - Business logic enforcement (403 if invalid)
3. **Data Minimization** - Hash instead of raw text storage
4. **Evidence Sanitization** - Mask URLs, OTPs, PINs before return
5. **Privacy-Safe Logging** - Only hash and metadata in logs
6. **Privacy Headers** - Transparent communication in responses
7. **Audit Mode** - Optional zero-persistence mode

### Compliance Guarantees

✅ **Explicit Consent** - Required for every analysis  
✅ **Data Minimization** - SHA-256 hash instead of raw text  
✅ **PII Protection** - URLs, OTPs, PINs masked  
✅ **Transparency** - Privacy headers in responses  
✅ **Audit Mode** - Zero persistence option  
✅ **DPDP Act 2023** - Fully compliant  

---

**Document Version:** 1.0  
**Last Updated:** January 6, 2026  
**Compliance:** DPDP Act 2023 ✅
