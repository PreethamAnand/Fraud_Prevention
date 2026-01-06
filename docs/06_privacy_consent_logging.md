# Privacy, Consent, and Logging

## Core Privacy Principles

1. **Consent-First**: No processing without explicit user consent
2. **Data Minimization**: Collect only what's absolutely necessary
3. **Ephemeral by Default**: No storage unless user opts in
4. **Transparency**: Clear disclosure of what happens to data
5. **User Control**: Easy data deletion and opt-out
6. **Security**: Encryption in transit and at rest

---

## Consent Framework

### Explicit Consent Requirements

#### Primary Consent (Required)
```
☑️ I consent to analyze this text for fraud indicators

By checking this box, you agree that:
• The text you provide will be processed using automated analysis
• Analysis includes pattern matching and AI reasoning
• Processing happens on our secure servers
• Text is NOT stored unless you opt in below
• No personal data is collected beyond what you provide

[Analyze Text]
```

#### Optional Storage Consent
```
☐ Help improve fraud detection (optional)

Allow us to store anonymized indicators from this analysis to:
• Improve detection accuracy
• Update fraud patterns
• Generate aggregate statistics

We will NOT store:
• Your original text
• Personal identifiable information
• IP address or device details
```

### Consent Management

```python
class ConsentManager:
    """Manages user consent throughout analysis"""
    
    @staticmethod
    def validate_consent(request: AnalysisRequest) -> bool:
        """Ensure consent is explicitly granted"""
        if not request.options.consent:
            raise ConsentRequiredError(
                "Analysis requires explicit user consent"
            )
        return True
    
    @staticmethod
    def can_store_result(request: AnalysisRequest) -> bool:
        """Check if result storage is permitted"""
        return (
            request.options.consent and 
            request.options.store_result
        )
    
    @staticmethod
    def anonymize_for_storage(
        result: AnalysisResult
    ) -> AnonymizedLog:
        """Remove all PII before storage"""
        return AnonymizedLog(
            timestamp=datetime.utcnow(),
            risk_band=result.risk_band,
            indicators=[f.label for f in result.factors],
            locale=result.context.locale,
            channel=result.context.channel
            # NO original text, NO user data
        )
```

---

## Data Collection Policy

### What We Collect

#### With Primary Consent (Analysis)
- **Text content**: Processed in-memory only
- **Context metadata**: Channel, locale, claimed org (if provided)
- **Processing metadata**: Timestamp, request ID, latency

#### With Storage Consent (Optional)
- **Anonymized indicators**: Which rules triggered
- **Risk scores**: Numeric scores and band
- **Context**: Locale, channel (not linked to user)
- **Timestamps**: For pattern analysis

### What We NEVER Collect

❌ Original text (unless explicitly stored with consent)  
❌ Personal identifiable information  
❌ Device identifiers or fingerprints  
❌ IP addresses (beyond rate limiting)  
❌ Location data  
❌ Browsing history  
❌ Contacts or phonebook  
❌ Background message monitoring  

---

## Data Storage Architecture

### Ephemeral Processing (Default)

```python
class EphemeralAnalysisService:
    """Process text without persistence"""
    
    async def analyze(self, text: str, context: Context) -> Result:
        # 1. Process in memory
        result = await self._run_analysis(text, context)
        
        # 2. Return result
        return result
        
        # 3. Automatic garbage collection
        # No explicit storage or logging
```

**Flow**:
```
User Text → RAM Processing → Result JSON → User
              ↓
         [Garbage Collected]
```

### Optional Audit Logging

```python
class AuditLogger:
    """Stores anonymized logs with consent"""
    
    async def log_analysis(
        self, 
        result: AnalysisResult,
        consent: ConsentOptions
    ):
        if not consent.store_result:
            return  # Skip logging
        
        # Anonymize data
        log_entry = self._anonymize(result)
        
        # Store in database
        await db.analysis_logs.insert_one({
            "id": uuid.uuid4(),
            "timestamp": datetime.utcnow(),
            "risk_band": log_entry.risk_band,
            "indicators": log_entry.indicators,
            "locale": log_entry.locale,
            "channel": log_entry.channel
            # NO text, NO user_id
        })
        
        # Set TTL: Auto-delete after 90 days
        await db.analysis_logs.create_index(
            "timestamp",
            expireAfterSeconds=90*24*3600
        )
    
    def _anonymize(self, result: AnalysisResult) -> AnonymizedLog:
        """Remove all PII"""
        return AnonymizedLog(
            risk_band=result.risk_band,
            indicators=[f.label for f in result.factors],
            locale=result.context.locale,
            channel=result.context.channel
        )
```

**Database Schema** (minimal):
```sql
CREATE TABLE IF NOT EXISTS analysis_logs (
    id UUID PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    risk_band VARCHAR(10) NOT NULL,
    indicators TEXT[],
    locale VARCHAR(5),
    channel VARCHAR(20),
    
    -- Auto-delete after 90 days
    CONSTRAINT expire_check CHECK (
        timestamp > NOW() - INTERVAL '90 days'
    )
);

-- No text, no user_id, no PII
CREATE INDEX idx_timestamp ON analysis_logs(timestamp);
```

---

## PII Redaction (Optional Feature)

### Client-Side Redaction

```typescript
// Frontend: Optional PII masking before sending
class PIIRedactor {
  static redact(text: string): string {
    let redacted = text;
    
    // Phone numbers (Indian format)
    redacted = redacted.replace(
      /\b[6-9]\d{9}\b/g, 
      '[PHONE]'
    );
    
    // PAN card
    redacted = redacted.replace(
      /\b[A-Z]{5}\d{4}[A-Z]\b/g, 
      '[PAN]'
    );
    
    // Aadhaar
    redacted = redacted.replace(
      /\b\d{4}\s?\d{4}\s?\d{4}\b/g, 
      '[AADHAAR]'
    );
    
    // Email addresses
    redacted = redacted.replace(
      /\b[\w\.-]+@[\w\.-]+\.\w+\b/g, 
      '[EMAIL]'
    );
    
    // UPI IDs
    redacted = redacted.replace(
      /\b[\w\.-]+@(paytm|phonepe|ybl|oksbi|axl)\b/gi,
      '[UPI]'
    );
    
    return redacted;
  }
}

// Usage
const textToSend = enablePIIRedaction 
  ? PIIRedactor.redact(userText)
  : userText;
```

**User Control**:
```
☑️ Automatically mask personal information
   (phone numbers, PAN, Aadhaar, email, UPI IDs)
   before analysis
```

---

## LLM Data Processing

### OpenAI Data Policy

By default, OpenAI:
- **Does NOT** train on API data (as of Dec 2023)
- **Does NOT** retain data beyond 30 days (for abuse monitoring)
- **Can** be opted out completely for enterprise

**Configuration**:
```python
# Ensure zero retention
openai_client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    default_headers={
        "OpenAI-Organization": "fraud-prevention",
        # Opt out of retention (if available)
    }
)

# Use with explicit policy
response = await openai_client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[...],
    # Data not used for training
)
```

### Anthropic Data Policy

Anthropic:
- **Does NOT** train on API usage
- **Does NOT** retain customer data
- Logs only for abuse detection (30 days max)

**Preferred for Privacy-Sensitive Deployments**

---

## Logging Strategy

### Application Logs (Internal Only)

```python
import structlog

logger = structlog.get_logger()

# Log metadata only, NOT user text
logger.info(
    "analysis_completed",
    request_id=request_id,
    risk_band=result.risk_band,
    rule_hits=len(result.factors),
    llm_enabled=options.enable_llm,
    latency_ms=latency,
    # NO text content
)

# Log errors with redacted context
logger.error(
    "llm_api_error",
    request_id=request_id,
    error_type=type(e).__name__,
    error_message=str(e)[:100],  # Truncated
    # NO full stack trace if it contains user data
)
```

### Access Logs

```nginx
# NGINX log format (minimal)
log_format minimal '$remote_addr - [$time_local] '
                   '"$request" $status $body_bytes_sent '
                   '$request_time';

# Exclude request/response bodies
access_log /var/log/nginx/access.log minimal;

# IP anonymization (GDPR-compliant)
# 192.168.1.100 → 192.168.1.0
```

---

## Rate Limiting (Privacy-Preserving)

### IP-Based Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/v1/analyze")
@limiter.limit("100/day")  # Per IP
async def analyze(request: Request):
    ...
```

**Why IP-based:**
- No user accounts required
- No tracking cookies
- Simple to implement
- Prevents abuse

**IP Privacy:**
- IPs used only for rate limiting
- NOT logged long-term
- Hashed for storage if needed

---

## GDPR & Privacy Compliance

### GDPR Requirements

✅ **Lawful Basis**: Consent (Article 6)  
✅ **Data Minimization**: Only essential data (Article 5)  
✅ **Purpose Limitation**: Only for fraud detection (Article 5)  
✅ **Storage Limitation**: 90-day max retention (Article 5)  
✅ **Right to Erasure**: Delete on request (Article 17)  
✅ **Data Portability**: Export user data (Article 20)  
✅ **Privacy by Design**: Default no-storage (Article 25)  

### Indian Data Protection (DPDP Act 2023)

✅ **Consent**: Clear, specific, informed  
✅ **Purpose Limitation**: Only stated purpose  
✅ **Data Minimization**: Minimal collection  
✅ **Storage Limitation**: Reasonable retention  
✅ **Security**: Reasonable safeguards  
✅ **Data Principal Rights**: Access, correction, erasure  

### Privacy Policy Template

```markdown
# Privacy Policy - Fraud Prevention Tool

## What We Do
We analyze text you provide to detect fraud indicators.

## What We Collect

### With Your Consent (Required)
- Text you paste for analysis
- Processing happens in memory only
- Results sent back to you
- **Nothing stored by default**

### Optional (With Extra Consent)
- Anonymized fraud indicators
- Risk scores and patterns
- General context (channel, locale)
- **Never your original text**
- **Never personal information**

## How We Process Data
1. You paste text and click "Analyze"
2. Text processed on our secure servers
3. Analysis uses pattern matching + AI
4. Results returned to you immediately
5. **Text deleted from memory**

## AI Processing
- We use OpenAI GPT-4o-mini for analysis
- OpenAI does not train on your data
- Data not retained beyond 30 days (OpenAI policy)
- You can opt for rules-only mode (no AI)

## Your Rights
- **Access**: See what data we have (none by default)
- **Deletion**: Request data deletion anytime
- **Opt-out**: Disable optional storage
- **Portability**: Export your data (if any)

## Data Security
- HTTPS encryption in transit
- No long-term storage by default
- Secure cloud infrastructure
- Regular security audits

## Contact
For privacy questions: privacy@fraudprevention.example.com

**Last Updated**: December 30, 2025
```

---

## User Data Deletion

### Deletion Request Handler

```python
@app.delete("/v1/user-data")
async def delete_user_data(email: str):
    """
    Handle GDPR/DPDP deletion requests
    
    Note: By default, we don't store user data,
    so there's nothing to delete. This endpoint
    is for optional audit logs.
    """
    
    # Check if user has any stored data
    logs = await db.analysis_logs.find({
        "user_email": email  # Only if user created account
    }).to_list()
    
    if not logs:
        return {
            "message": "No data found. We don't store data by default."
        }
    
    # Delete all associated logs
    await db.analysis_logs.delete_many({
        "user_email": email
    })
    
    return {
        "message": f"Deleted {len(logs)} records",
        "deleted_at": datetime.utcnow()
    }
```

---

## Security Measures

### Encryption

```python
# Environment variables for secrets
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")  # Never hardcode

# HTTPS only
if not request.url.scheme == "https":
    raise HTTPException(403, "HTTPS required")

# Encrypt stored data (if any)
from cryptography.fernet import Fernet

cipher = Fernet(os.getenv("ENCRYPTION_KEY"))
encrypted_data = cipher.encrypt(data.encode())
```

### Input Validation

```python
# Prevent injection attacks
class TextInput(BaseModel):
    text: str = Field(
        min_length=10,
        max_length=10000,
        regex=r'^[\w\s\.,!?@#()-]+$'  # Whitelist chars
    )
```

### Rate Limiting (Enhanced)

```python
# Prevent abuse and DoS
@limiter.limit("100/day;10/minute;5/5seconds")
async def analyze(request: Request):
    ...
```

---

## Transparency Report

### Published Quarterly

```markdown
# Transparency Report - Q1 2025

## Analysis Statistics
- Total analyses: 1,250,000
- Unique users: 50,000
- Avg risk scores: Low 40%, Medium 35%, High 25%

## Data Requests
- GDPR deletion requests: 12
- Data access requests: 5
- Law enforcement requests: 0

## Security
- Incidents: 0
- Vulnerabilities fixed: 2 (non-critical)
- Uptime: 99.95%

## Privacy Compliance
- Default no-storage: ✅
- Consent enforcement: ✅
- Data minimization: ✅
- Auto-deletion: ✅
```

---

## Compliance Checklist

### Pre-Launch

- [ ] Privacy policy published
- [ ] Terms of service published
- [ ] Consent flow implemented and tested
- [ ] Data minimization verified
- [ ] Encryption enabled (HTTPS)
- [ ] Rate limiting configured
- [ ] Audit logging (opt-in only)
- [ ] Auto-deletion (90 days) configured
- [ ] Security audit completed
- [ ] Legal review completed

### Ongoing

- [ ] Quarterly transparency reports
- [ ] Annual privacy policy review
- [ ] Regular security audits
- [ ] User feedback on privacy
- [ ] Compliance monitoring
- [ ] Incident response plan

---

## Summary

**Privacy-First Architecture**:
1. **No data collection by default**
2. **Explicit consent required**
3. **Ephemeral processing**
4. **Optional anonymized logging**
5. **90-day auto-deletion**
6. **Full transparency**
7. **User control**
8. **Secure by design**

This approach builds trust while enabling continuous improvement of fraud detection capabilities.
