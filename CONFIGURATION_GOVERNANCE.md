# Configuration Governance System - Production Deployment Guide

## Overview

This guide describes the production-grade configuration governance system for the fraud detection platform, including versioning, rule metadata, explainability, validation, and hot-reload capabilities.

---

## 1. System Architecture

### Components

```
┌─────────────────────────────────────────────────────────────┐
│ Configuration Governance System                             │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │ config_governance.py       │ rules_engine.py   │          │
│  │ ├─ ConfigValidator         │ ├─ RuleMatch     │          │
│  │ ├─ ConfigLoader            │ ├─ match_rules() │          │
│  │ ├─ ConfigMigrator          │ └─ explanations  │          │
│  │ └─ Version Management      └──────────────────┘          │
│  └──────────────────┘                                        │
│                                                              │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │ rules.yaml (v2.0.0)        │ scoring.json (v2.0.0)       │
│  │ ├─ Governed rules          │ ├─ Weights      │          │
│  │ ├─ Metadata                │ ├─ Thresholds   │          │
│  │ ├─ Confidence scoring      │ └─ Calibration  │          │
│  │ └─ Explanations            └──────────────────┘          │
│  └──────────────────┘                                        │
│                                                              │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │ models.py        │         │ scoring_service.py          │
│  │ ├─ RiskFactor    │         │ ├─ Explainability│          │
│  │ ├─ (Enhanced)    │         │ ├─ Narrative Gen│          │
│  │ └─ Explainability│         │ └─ Action Rec.  │          │
│  └──────────────────┘         └──────────────────┘          │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Configuration Versioning

### Version Format

All configurations use **Semantic Versioning**: `MAJOR.MINOR.PATCH`

```yaml
version: "2.0.0"

metadata:
  created_at: "2025-01-01T00:00:00Z"
  updated_at: "2026-01-05T10:00:00Z"
  backward_compatible: true
  deprecated_in: null
```

### Versioning Strategy

| Version | Scenario | Example |
|---------|----------|---------|
| **MAJOR** | Breaking changes | v1.0.0 → v2.0.0 (rule ID format changes) |
| **MINOR** | New features, backward-compatible | v2.0.0 → v2.1.0 (new rules added) |
| **PATCH** | Bug fixes | v2.0.0 → v2.0.1 (regex fix) |

### Backward Compatibility

The system includes migration tools to upgrade old configs:

```python
from backend.app.config_governance import ConfigMigrator

# Migrate v1.0.0 → v2.0.0
old_config = load_yaml("rules_v1.yaml")
new_config = ConfigMigrator.migrate_rules_v1_to_v2(old_config)
```

---

## 3. Rule Governance Metadata

### Rule Structure (v2.0.0)

```yaml
rules:
  - rule_id: "guaranteed_returns"
    name: "Guaranteed Returns Promise"
    
    metadata:
      author: "fraud-team"
      created_at: "2025-01-01T00:00:00Z"
      updated_at: "2026-01-05T08:00:00Z"
      description: "Promises of fixed returns"
      severity: "critical"                    # critical, high, medium, low, info
      category: "guaranteed_returns"
      enabled: true                           # Can be toggled without restart
      review_status: "approved"               # draft, pending_review, approved, deprecated
      tags: ["investment", "scam"]
    
    patterns:
      - pattern: '\b(guarantee(d)?|assured)\s*(return|profit)\b'
        flags: "IGNORECASE"
        confidence: 0.95                      # Pattern confidence (0.0-1.0)
        examples:
          - "guaranteed returns of 20% monthly"
    
    base_weight: 35                           # Weight in scoring (0-100)
    confidence_multiplier: 0.95               # Confidence adjustment
    min_pattern_matches: 1                    # Patterns needed to trigger
    explanation_template: "Legitimate investments cannot guarantee returns. This promise of {matched_phrase} is a major fraud indicator."
```

### Metadata Fields

| Field | Type | Purpose | Example |
|-------|------|---------|---------|
| `author` | String | Rule owner/maintainer | "fraud-team" |
| `created_at` | ISO8601 | When rule was created | "2025-01-01T00:00:00Z" |
| `updated_at` | ISO8601 | Last modification | "2026-01-05T08:00:00Z" |
| `severity` | Enum | Risk level | "critical", "high" |
| `category` | Enum | Rule classification | "guaranteed_returns" |
| `enabled` | Boolean | Active/inactive flag | true/false |
| `review_status` | String | Governance status | "approved" |
| `tags` | List | Searchable tags | ["investment", "india"] |

---

## 4. Rule Confidence Scoring

Each rule contributes to the final score based on **confidence-weighted scoring**:

```
Rule Score = base_weight × pattern_confidence × confidence_multiplier × 0.0-1.0
```

### Confidence Levels

| Level | Pattern Match | Confidence | Real-World Example |
|-------|---------------|------------|-------------------|
| **Critical** | "OTP", "CVV", credentials | 0.98-0.99 | "share your OTP" |
| **High** | Government impersonation | 0.90-0.95 | "I am from RBI" |
| **Medium** | Payment requests | 0.70-0.80 | "pay now" |
| **Low** | Generic indicators | 0.50-0.70 | "verify account" |

### Example Calculation

```
Rule: "OTP/Credential Request"
  base_weight = 45
  pattern_confidence = 0.98
  confidence_multiplier = 0.99
  
  Score = 45 × 0.98 × 0.99 = 43.6 → 44 (rounded)
```

---

## 5. Explainability Layer

### Enhanced Rule Matches

Each matched rule now includes:

```python
@dataclass
class RuleMatch:
    rule_id: str                           # "credential_theft"
    rule_name: str                         # "OTP/PIN/Credential Request"
    weight: int                            # 45
    severity: str                          # "critical"
    category: str                          # "credential_theft"
    confidence: float                      # 0.96 (0.0-1.0)
    evidence: str                          # "share your OTP"
    matched_phrases: List[str]             # ["OTP", "share"]
    start_pos: int                         # 18 (char position)
    end_pos: int                           # 25
    explanation: str                       # "Never share OTP with anyone..."
    enabled: bool                          # True
```

### API Response with Explainability

```json
{
  "risk_band": "high",
  "risk_score": 85,
  "risk_score_rules": 80,
  "risk_score_llm": 90,
  
  "factors": [
    {
      "rule_id": "credential_theft",
      "label": "OTP/PIN/Credential Request",
      "category": "credential_theft",
      "severity": "critical",
      "weight": 45,
      "confidence": 0.96,
      "matched_phrases": ["OTP", "share"],
      "evidence_span": "share your OTP",
      "start": 18,
      "end": 25,
      "explanation": "Never share OTP with anyone. This is a definite fraud indicator.",
      "enabled": true
    }
  ],
  
  "explainability": {
    "total_rules_triggered": 3,
    "unique_categories": ["credential_theft", "urgency_pressure", "impersonation"],
    "severity_breakdown": {
      "critical": 1,
      "high": 2,
      "medium": 0,
      "low": 0,
      "info": 0
    },
    "high_confidence_factors": ["credential_theft", "impersonation_rbi"],
    "explanation_summary": "CRITICAL FRAUD INDICATORS: Requesting OTP (credential theft) + Claiming to be government authority (impersonation) + Creating time pressure (urgency)",
    "recommended_actions": [
      "🛑 DO NOT send money or share personal information",
      "Block and report this sender immediately",
      "Verify through official channels (bank helpline, website)",
      "Report to cybercrime.gov.in"
    ]
  }
}
```

---

## 6. Configuration Validation

### Validation Process

```python
from backend.app.config_governance import ConfigValidator

# Validate rules.yaml
is_valid, errors = ConfigValidator.validate_rule_version(rules_config)
if not is_valid:
    for error in errors:
        print(f"❌ {error}")
else:
    print("✅ Configuration valid")
```

### Validation Checks

#### Rules Validation

- ✅ Semantic version format (e.g., "2.0.0")
- ✅ Metadata section with `created_at`
- ✅ Rules array is non-empty
- ✅ Each rule has required fields: `rule_id`, `name`, `metadata`, `patterns`, `base_weight`
- ✅ `rule_id` format: lowercase alphanumeric + underscore
- ✅ `base_weight` is integer 0-100
- ✅ Patterns array is non-empty
- ✅ Regex patterns compile without errors (fail-fast)

#### Scoring Validation

- ✅ Version format (semantic)
- ✅ Weights sum to ~1.0 (e.g., 0.6 + 0.4)
- ✅ Threshold ranges are valid (min < max)
- ✅ Confidence scores are 0.0-1.0

### Fail-Fast Principle

Configuration validation happens at **startup**, not runtime:

```python
def __init__(self, config_dir: Path):
    self.config_dir = Path(config_dir)
    self._load_all_configs()  # Validates here - fails if invalid
    logger.info(f"Configuration loaded - Rules v{self.rules_version}")
```

---

## 7. Hot Reload (Optional)

### Enable Runtime Rule Updates Without Restart

```python
# Via API endpoint (optional)
from backend.app.config_governance import ConfigLoader

config_loader = ConfigLoader(Path("./config"))

# Reload configurations from disk
success, messages = config_loader.reload()
if success:
    print("✅ Configuration reloaded")
else:
    print(f"❌ Reload failed: {messages[0]}")

# Toggle specific rules
rules_engine.enable_rule("credential_theft")
rules_engine.disable_rule("lottery_prize_claim")
```

### API Endpoint for Hot Reload

```python
@app.post("/v1/admin/reload-config")
async def reload_config(admin_key: str) -> Dict:
    """Reload configuration from disk (admin only)"""
    # Verify admin credentials
    success, messages = config_loader.reload()
    return {
        "success": success,
        "messages": messages,
        "config_version": config_loader.rules_version
    }

# Usage:
# POST /v1/admin/reload-config?admin_key=secret
# Response: {"success": true, "messages": ["Configuration reloaded"], ...}
```

---

## 8. Database Schema Migration

If migrating from v1.0.0 to v2.0.0:

```python
from backend.app.config_governance import ConfigMigrator
import yaml

# Load old config
with open("config/rules_v1.0.0.yaml") as f:
    old_config = yaml.safe_load(f)

# Migrate
new_config = ConfigMigrator.migrate_rules_v1_to_v2(old_config)

# Validate new config
is_valid, errors = ConfigValidator.validate_rule_version(new_config)

# Save new version
with open("config/rules.yaml", "w") as f:
    yaml.dump(new_config, f)
```

### Migration Changes

**v1.0.0 → v2.0.0:**
- ❌ Remove: Simple `category` and `weight` per rule
- ✅ Add: `metadata` section with governance info
- ✅ Add: `patterns` array with individual confidence scores
- ✅ Add: `enabled` flag for rule activation
- ✅ Add: `explanation_template` for explainability
- ✅ Add: `confidence_multiplier` for fine-tuning

---

## 9. Deployment Checklist

### Before Going Live

- [ ] **Validate Configurations**
  ```bash
  python -c "from backend.app.config_governance import ConfigValidator, ConfigLoader; \
    ConfigLoader(Path('./config'))"
  ```

- [ ] **Review Rule Metadata**
  - All rules have `author` assigned
  - All rules have `review_status` = "approved"
  - Severity levels are appropriate

- [ ] **Test Scoring**
  ```bash
  python backend/test_system.py
  # Verify all 4 test scenarios pass with new explainability
  ```

- [ ] **Verify API Response Format**
  - Rules have `explanation` field
  - Response includes `explainability` section
  - `risk_score_rules` vs `risk_score_llm` separated

- [ ] **Check Backward Compatibility**
  - Old API clients still work (new fields are optional)
  - Confidence scores don't break existing clients

- [ ] **Enable Hot Reload (Optional)**
  - Set `ENABLE_CONFIG_RELOAD=true`
  - Test `/admin/reload-config` endpoint
  - Verify admin authentication works

---

## 10. Production Best Practices

### Rules Management

1. **Use Version Control**
   ```bash
   git commit config/rules.yaml config/scoring.json
   ```

2. **Document Changes**
   ```yaml
   metadata:
     updated_at: "2026-01-05T10:00:00Z"
     # Document WHY this change was made
     change_notes: "Increased OTP weight to 45 based on evaluation metrics"
   ```

3. **Review Before Deployment**
   - Have a second person approve rule changes
   - Set `review_status: "pending_review"` initially
   - Change to "approved" only after review

4. **Monitor Rule Performance**
   ```python
   # Log rule matching statistics
   rule_summary = rules_engine.get_rule_summary()
   logger.info(f"Active rules: {rule_summary['enabled_rules']}")
   ```

### Scoring Calibration

```json
{
  "calibration": {
    "description": "Scores calibrated on evaluation dataset",
    "dataset_size": 500,
    "precision_high_band": 0.92,
    "recall_high_band": 0.88,
    "false_positive_rate": 0.05,
    "last_calibrated": "2025-12-30"
  }
}
```

Update `calibration` section when:
- Adding new rules
- Changing weights significantly
- Quarterly performance reviews

### Monitoring & Alerts

```python
# Track rule trigger frequencies
rule_stats = {
    rule_id: count
    for rule_id, count in Counter(
        [m.rule_id for m in matched_rules]
    ).items()
}

# Alert if unexpected patterns
if rule_stats.get("credential_theft", 0) > 100:
    logger.warning("Unusual spike in credential theft attempts")
```

---

## 11. Example: Adding a New Rule

### Step 1: Define the Rule

```yaml
- rule_id: "wire_transfer_rush"
  name: "Wire Transfer Time Pressure"
  
  metadata:
    author: "john.doe@fraud-team.com"
    created_at: "2026-01-10T14:00:00Z"
    description: "Urgent wire transfer requests"
    severity: "high"
    category: "urgency_pressure"
    enabled: true
    review_status: "pending_review"  # Not live yet
    tags: ["banking", "urgency", "wire"]
  
  patterns:
    - pattern: '\b(wire\s+transfer|swift|urgency|immediate|today)\b'
      flags: "IGNORECASE"
      confidence: 0.85
      examples:
        - "wire transfer today"
        - "urgent wire needed"
  
  base_weight: 28
  confidence_multiplier: 0.88
  min_pattern_matches: 2  # Require 2 patterns to match
  explanation_template: "Urgency combined with wire transfer requests like '{matched_phrase}' is suspicious"
```

### Step 2: Validate

```python
validator = ConfigValidator()
is_valid, errors = validator.validate_rule_version(updated_config)
assert is_valid, f"Validation failed: {errors}"
```

### Step 3: Review & Deploy

```python
# Update review_status after approval
rule["metadata"]["review_status"] = "approved"
rule["metadata"]["updated_at"] = datetime.now().isoformat()

# Commit to git
# Deploy to production
# Update version number if multiple changes
```

---

## 12. Troubleshooting

### Invalid Regex Pattern Error

```
Error: "Invalid regex pattern '\\b(guarantee...)': unbalanced parenthesis"
```

**Solution:** Escape backslashes in YAML:
```yaml
pattern: '\b(guarantee(d)?|assured)'  # ✅ Correct
pattern: '\b(guarantee(d)?|assured'   # ❌ Unbalanced
```

### Configuration Load Failure

```
FileNotFoundError: rules.yaml not found at config/rules.yaml
```

**Solution:** Check config directory:
```bash
ls -la config/
# Should show: rules.yaml, scoring.json
```

### Regex Compilation Error in Production

```
Regex error in rule guaranteed_returns: ...
```

**Solution:** Test regex before deploying:
```python
import re
pattern = r'\b(guarantee(d)?|assured)\b'
re.compile(pattern)  # Throws error if invalid
```

---

## 13. FAQ

**Q: Can I disable a rule without restarting the server?**  
A: Yes! Set `enabled: false` in rules.yaml and hot-reload, or use the API endpoint if hot-reload is enabled.

**Q: How do I know if my rule is too aggressive?**  
A: Track false positive rate. Use A/B testing with `review_status: "pending_review"` first.

**Q: What if a pattern matches incorrectly?**  
A: Refine the regex pattern. Use online regex testers (regex101.com) to verify before deploying.

**Q: Can I revert to a previous version?**  
A: Yes! Keep versioned backups in git. Use `ConfigMigrator` to migrate between versions.

---

## 14. References

- **Configuration Files**: `config/rules.yaml`, `config/scoring.json`
- **Core Module**: `backend/app/config_governance.py`
- **Rules Engine**: `backend/app/services/rules_engine.py`
- **Scoring Service**: `backend/app/services/scoring_service.py`
- **API Models**: `backend/app/models.py`

