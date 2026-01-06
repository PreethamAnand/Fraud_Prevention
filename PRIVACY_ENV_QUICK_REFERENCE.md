# Privacy Environment Variables - Quick Reference

## Required for Privacy Compliance

Add these to your `.env` file:

```bash
# ============================================
# PRIVACY CONTROLS (DPDP Act 2023)
# ============================================

# Privacy Audit Mode
# Set to 'true' for maximum privacy (offline, rules-only, zero persistence)
# Default: false
PRIVACY_AUDIT_MODE=false

# Data Persistence
# Set to 'true' to allow storing anonymized analysis records
# When true, only stores: text hash, indicators, scores, timestamp
# When false, nothing is stored (ephemeral analysis only)
# Default: false
ENABLE_PERSISTENCE=false

# Hash Algorithm
# Algorithm for hashing user text
# Options: sha256, sha1, md5
# Recommended: sha256 (most secure)
# Default: sha256
HASH_ALGORITHM=sha256


# ============================================
# EXISTING ENVIRONMENT VARIABLES
# ============================================

# Application Environment
ENVIRONMENT=development           # development, staging, production

# LLM Configuration
ENABLE_LLM_REASONING=true        # Enable AI-powered analysis
LLM_PROVIDER=openai              # openai or anthropic
OPENAI_API_KEY=your-key-here     # Required if LLM_PROVIDER=openai
ANTHROPIC_API_KEY=your-key-here  # Required if LLM_PROVIDER=anthropic

# CORS Configuration
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8501

# Rate Limiting
RATE_LIMIT_PER_DAY=100
RATE_LIMIT_PER_MINUTE=20

# Request Size
MAX_REQUEST_SIZE_KB=100

# Logging
LOG_LEVEL=INFO                   # DEBUG, INFO, WARNING, ERROR

# Optional Features
ENABLE_CACHING=false             # Requires REDIS_URL
ENABLE_AUDIT_LOGGING=false       # Requires DATABASE_URL

# Optional Services
REDIS_URL=                       # For caching (optional)
DATABASE_URL=                    # For audit logging (optional)
```

---

## Privacy Mode Combinations

### 🔒 Maximum Privacy (Recommended for Sensitive Data)

```bash
PRIVACY_AUDIT_MODE=true
ENABLE_PERSISTENCE=false
ENABLE_LLM_REASONING=false
```

**Result:**
- ✅ Rules-only detection (no external API calls)
- ✅ Zero data persistence
- ✅ No network dependencies
- ✅ Completely offline analysis

---

### 🔐 Standard Privacy (Recommended for Production)

```bash
PRIVACY_AUDIT_MODE=false
ENABLE_PERSISTENCE=false
ENABLE_LLM_REASONING=true
```

**Result:**
- ✅ Rules + AI detection
- ✅ No data persistence (ephemeral)
- ✅ Consent required per request
- ✅ Privacy-safe logging

---

### 📊 Analytics Mode (Optional, Requires Consent)

```bash
PRIVACY_AUDIT_MODE=false
ENABLE_PERSISTENCE=true
ENABLE_LLM_REASONING=true
```

**Result:**
- ✅ Rules + AI detection
- ✅ Anonymized record storage (hash + metadata only)
- ✅ Consent required per request
- ✅ Never stores raw text

---

## Privacy Header Meanings

| Header | Possible Values | Meaning |
|--------|----------------|---------|
| `X-Privacy-Mode` | `audit`, `standard`, `consent-only` | Active privacy mode |
| `X-Detection-Mode` | `RULES_ONLY`, `RULES_PLUS_AI` | Detection method used |
| `X-Data-Retention` | `none`, `anonymized` | Data retention policy |
| `X-Consent-Required` | `true` | Consent is mandatory |
| `X-Consent-Granted` | `true`, `false` | Request consent status |
| `X-DPDP-Compliant` | `true` | DPDP Act compliance |

---

## Testing Privacy Configuration

### Check Current Privacy Mode

```bash
curl http://localhost:8000/v1/privacy | jq
```

### Test with Privacy Audit Mode

```bash
# Enable audit mode
export PRIVACY_AUDIT_MODE=true

# Restart backend
python -m uvicorn app.main:app --reload

# Test
curl http://localhost:8000/v1/privacy | jq '.audit_mode'

# Expected:
{
  "audit_mode_enabled": true,
  "persistence_disabled": true,
  "offline_analysis": true,
  "rules_only_mode": true,
  "data_retention": "none"
}
```

### Test Consent Rejection

```bash
curl -X POST http://localhost:8000/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Test",
    "options": {"consent": false}
  }' | jq

# Expected: 403 Forbidden
```

---

## Quick Setup Commands

### Development (Local Testing)

```bash
# Create .env
cat > .env << 'EOF'
ENVIRONMENT=development
PRIVACY_AUDIT_MODE=false
ENABLE_PERSISTENCE=false
ENABLE_LLM_REASONING=true
OPENAI_API_KEY=your-key-here
LOG_LEVEL=DEBUG
EOF

# Start backend
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

### Production (Maximum Privacy)

```bash
# Create .env
cat > .env << 'EOF'
ENVIRONMENT=production
PRIVACY_AUDIT_MODE=true
ENABLE_PERSISTENCE=false
ENABLE_LLM_REASONING=false
LOG_LEVEL=INFO
ALLOWED_ORIGINS=https://your-domain.com
EOF

# Start backend
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## Privacy Checklist

Before deploying:

- [ ] `PRIVACY_AUDIT_MODE` set based on security requirements
- [ ] `ENABLE_PERSISTENCE=false` unless analytics needed
- [ ] `HASH_ALGORITHM=sha256` (default, most secure)
- [ ] `.env` file not committed to git
- [ ] Privacy headers tested with `test_privacy.py`
- [ ] Consent rejection tested (should return 403)
- [ ] Evidence sanitization verified (URLs/OTPs masked)
- [ ] Logs checked for PII leakage

---

**Quick Reference Version:** 1.0  
**Last Updated:** January 6, 2026
