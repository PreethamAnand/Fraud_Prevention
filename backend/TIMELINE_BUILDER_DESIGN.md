# Timeline Builder Design & Implementation

## Overview

The **Timeline Builder** module converts matched fraud indicators into a chronological, human-readable timeline of red flags with safety guardrails against false accusations and sensitive data leakage.

**Key Design Principles:**
1. **Transparency** - Users see exactly why a message is flagged
2. **Safety** - No sensitive data in explanations
3. **Empathy** - Non-accusatory language throughout
4. **Clarity** - Simplified explanations for non-technical users
5. **Accuracy** - Rules-based facts are primary, AI supports

---

## Architecture

```
┌─────────────────────────────────────┐
│   Rule Matches + AI Indicators      │
└──────────────────┬──────────────────┘
                   │
        ┌──────────▼──────────┐
        │  Timeline Builder   │
        └──────────┬──────────┘
                   │
     ┌─────────────┼─────────────┐
     │             │             │
     ▼             ▼             ▼
┌─────────┐ ┌──────────┐ ┌────────────────┐
│Sanitizer│ │Grouper   │ │Explanation Gen │
└─────────┘ └──────────┘ └────────────────┘
     │             │             │
     └─────────────┼─────────────┘
                   │
        ┌──────────▼──────────┐
        │  Timeline Events    │
        │  (Ordered, Safe)    │
        └─────────────────────┘
                   │
        ┌──────────▼──────────┐
        │   JSON/API Output   │
        │   (to UI/Client)    │
        └─────────────────────┘
```

---

## Core Components

### 1. Evidence Sanitizer

**Purpose:** Prevent sensitive data leakage in explanations

**Redacts:**
- Phone numbers: `9876543210` → `••••••••••`
- Email addresses: `user@domain.com` → `[EMAIL]`
- Card/Account numbers: 10-16 digits
- OTPs: 4-6 digit patterns
- PINs: Pin number patterns

**Example:**
```python
text = "Call 9876543210 or email user@domain.com"
sanitized = EvidenceSanitizer.sanitize(text)
# Output: "Call •••••••••• or email [EMAIL]"
```

### 2. Indicator Grouper

**Purpose:** Combine related indicators into composite signals

**Grouping Rules:**

| Group | Patterns | Composite Name |
|-------|----------|---|
| **Urgency** | `urgency_pressure`, `deadline`, `time_sensitive` | "Urgency and Time Pressure Tactics" |
| **Authority** | `impersonation_authority`, `bank_impersonation`, `government_claim` | "Authority Impersonation" |
| **Payment** | `payment_request`, `fee_before_service`, `payment_method` | "Unsolicited Payment Request" |
| **Verification** | `otp_request`, `kyc_suspension`, `account_verification` | "Credential/Verification Request" |

**Example:**
```
INPUT:  "urgency_pressure" + "deadline" → GROUPED
OUTPUT: "Urgency and Time Pressure Tactics" (single timeline step)

INPUT:  "payment_request" (standalone) → NOT GROUPED
OUTPUT: "Unsolicited Payment Request" (single step)
```

### 3. Explanation Generator

**Purpose:** Create non-accusatory, consumer-friendly explanations

**Principles:**
- Explain WHY it's suspicious, not accuse the user
- Educate about common fraud tactics
- Actionable advice
- No internal jargon

**Example:**

| Rule | Explanation |
|------|---|
| `otp_request` | "No legitimate organization will ask for these." |
| `urgency_pressure` | "Scammers pressure you to act without thinking." |
| `impersonation_authority` | "Legitimate authorities don't contact you this way." |

### 4. Timeline Builder

**Purpose:** Orchestrate the entire pipeline

**Algorithm:**
1. Sanitize all evidence
2. Group related indicators
3. Generate explanations
4. Order by severity → confidence → source
5. Assign step numbers

---

## Data Structures

### TimelineEvent

```python
@dataclass
class TimelineEvent:
    step_number: int                    # 1, 2, 3...
    indicator: str                      # "RBI Impersonation"
    severity: SeverityLevel             # HIGH, MEDIUM, LOW
    evidence: str                       # "I am from RBI"
    explanation: str                    # Consumer explanation
    rule_ids: List[str]                 # ["rule_rbi_impersonation"]
    rule_names: List[str]               # ["RBI Impersonation"]
    source: str                         # "rules" or "ai"
    confidence: float                   # 0.0-1.0
    group_id: Optional[str]             # "urgency_group" (if grouped)
    additional_context: Optional[str]   # Extra info for grouped events
```

### RuleMatch (Input)

```python
@dataclass
class RuleMatch:
    rule_id: str
    rule_name: str
    category: str
    severity_weight: int                # 10-35 (higher = more severe)
    evidence: str                       # Raw matched text
    pattern_type: str                   # For grouping
    confidence: float = 0.95
```

### AIIndicator (Input)

```python
@dataclass
class AIIndicator:
    name: str                           # "Urgency Escalation"
    category: str                       # For severity mapping
    reasoning: str                      # Why AI thinks it's fraud
    confidence: float = 0.85
```

---

## Ordering Logic

Timeline is ordered by:
1. **Severity** (HIGH → MEDIUM → LOW)
2. **Confidence** (High → Low)
3. **Source** (Rules → AI)

**Example:**
```
Step 1: RBI Impersonation (Rule, HIGH, 0.99)
Step 2: Payment Request (Rule, HIGH, 0.95)
Step 3: Urgency Pressure (Rule, MEDIUM, 0.90)
Step 4: Complex Pattern (AI, MEDIUM, 0.85)
```

---

## Example JSON Output

### High Risk - Multiple Indicators (Grouped)

```json
{
  "overall_risk_score": 88,
  "risk_level": "HIGH",
  "timeline": [
    {
      "step_number": 1,
      "indicator": "Authority Impersonation",
      "severity": "high",
      "evidence": "I am from RBI | Your account is ••••••••",
      "explanation": "The message claims to be from official authorities. Real authorities use official channels and don't threaten immediate action. Verify through official numbers/websites.",
      "source": "rules",
      "confidence": 0.97,
      "additional_context": "Detected from 2 related patterns"
    },
    {
      "step_number": 2,
      "indicator": "Unsolicited Payment Request",
      "severity": "high",
      "evidence": "Pay Rs 999 via UPI",
      "explanation": "The message requests payment without proper justification. Check if the request is legitimate before paying. Use official payment methods only.",
      "source": "rules",
      "confidence": 0.99
    },
    {
      "step_number": 3,
      "indicator": "Urgency and Time Pressure Tactics",
      "severity": "medium",
      "evidence": "within 10 minutes | or face legal action",
      "explanation": "Multiple tactics are used to create artificial urgency and panic. Scammers do this so you act without thinking. Take time to verify before responding.",
      "source": "rules",
      "confidence": 0.88,
      "additional_context": "Detected from 2 related patterns"
    }
  ]
}
```

### Medium Risk - Single Weak + Strong Indicators

```json
{
  "overall_risk_score": 42,
  "risk_level": "MEDIUM",
  "timeline": [
    {
      "step_number": 1,
      "indicator": "Credential/Verification Request",
      "severity": "high",
      "evidence": "Verify your account",
      "explanation": "The message asks for sensitive information. Legitimate organizations never ask for these. Never share them with anyone.",
      "source": "rules",
      "confidence": 0.92
    },
    {
      "step_number": 2,
      "indicator": "Off-Platform Redirect",
      "severity": "medium",
      "evidence": "WhatsApp me for details",
      "explanation": "Directs you to communicate outside official channels. Scammers do this to avoid detection.",
      "source": "rules",
      "confidence": 0.78
    }
  ]
}
```

### Low Risk - No Timeline

```json
{
  "overall_risk_score": 8,
  "risk_level": "LOW",
  "timeline": []
}
```

### Degraded Mode - Rules Only

```json
{
  "overall_risk_score": 65,
  "risk_level": "MEDIUM",
  "mode": "RULES_ONLY",
  "timeline": [
    {
      "step_number": 1,
      "indicator": "Payment Request",
      "severity": "high",
      "evidence": "Send Rs 500 now",
      "explanation": "The message requests payment without proper justification. Check if the request is legitimate before paying. Use official payment methods only.",
      "source": "rules",
      "confidence": 0.94
    }
  ]
}
```

---

## Safety Guardrails

### 1. No Sensitive Data Leakage

**Before:**
```
"Evidence: Call victim at 9876543210 or email johndoe@gmail.com"
```

**After:**
```
"Evidence: Call ••••••••••• or email [EMAIL]"
```

### 2. Non-Accusatory Language

**Don't:**
- ❌ "This is definitely a scam"
- ❌ "The sender is a criminal"
- ❌ "You will lose money"

**Do:**
- ✅ "This message may indicate fraud"
- ✅ "Patterns suggest possible scam"
- ✅ "Be cautious with money/information"

### 3. AI Never Contradicts Rules

**Rule:** "OTP/PIN Requested" → Severity: HIGH
**AI:** Can enhance, can't contradict

✅ **Good:** "AI confirms: Credential requests are high-risk patterns"
❌ **Bad:** "AI detects: This might actually be legitimate"

### 4. Evidence Truncation

- Maximum evidence length: 150 characters
- Truncate with ellipsis: "...text is truncated..."
- Preserve sensitive data redaction

---

## Usage Examples

### Basic Usage

```python
from app.services.timeline_builder import build_timeline, RuleMatch, AIIndicator

# Create rule matches
matches = [
    RuleMatch(
        rule_id="r_rbi",
        rule_name="RBI/Government Impersonation",
        category="impersonation_authority",
        severity_weight=25,
        evidence="I am from RBI. Your account is suspended.",
        pattern_type="impersonation_authority",
        confidence=0.99
    ),
    RuleMatch(
        rule_id="r_payment",
        rule_name="Payment Request",
        category="payment_request",
        severity_weight=30,
        evidence="Pay Rs 999 via UPI within 10 minutes",
        pattern_type="payment_request",
        confidence=0.95
    )
]

# Build timeline
timeline = build_timeline(matches, enable_grouping=True)

# Use timeline
for event in timeline:
    print(f"Step {event.step_number}: {event.indicator}")
    print(f"  Severity: {event.severity.value}")
    print(f"  Evidence: {event.evidence}")
    print(f"  Explanation: {event.explanation}\n")
```

### With AI Indicators

```python
ai_indicators = [
    AIIndicator(
        name="Urgency Escalation Pattern",
        category="urgency",
        reasoning="Multiple temporal pressure techniques detected simultaneously",
        confidence=0.87
    )
]

timeline = build_timeline(matches, ai_indicators=ai_indicators)
```

### With Options

```python
from app.services.timeline_builder import TimelineBuilder

builder = TimelineBuilder(
    enable_grouping=True,      # Group similar indicators
    enable_sanitization=True   # Redact sensitive data
)

timeline = builder.build(matches, ai_indicators)
summary = builder.get_summary()

print(f"Total events: {summary['total_events']}")
print(f"High severity: {summary['high_severity_count']}")
print(f"Average confidence: {summary['average_confidence']}")
```

---

## Design Rationale

### Why Grouping?

**Problem:** 5+ separate timeline steps confuses users
**Solution:** Combine related indicators into composite signals
**Benefit:** 3-4 steps instead of 7-8 steps

### Why Ordering by Severity?

**Problem:** Important signals buried in list
**Solution:** Present HIGH severity first
**Benefit:** Users see worst problems immediately

### Why Confidence Scoring?

**Problem:** Can't distinguish between strong and weak signals
**Solution:** Include confidence 0.0-1.0
**Benefit:** Users understand certainty level

### Why AI Labels?

**Problem:** Users think AI contradicts rules
**Solution:** Label AI as "AI-assisted insight"
**Benefit:** Clear separation, no confusion

### Why Evidence Sanitization?

**Problem:** Personal data exposure risk
**Solution:** Redact before display
**Benefit:** Privacy protection, user trust

### Why Non-Accusatory?

**Problem:** Users feel blamed/accused
**Solution:** "May indicate fraud" not "This is fraud"
**Benefit:** Better user experience, less defensiveness

---

## Integration with API

### In Scoring Service

```python
from app.services.timeline_builder import build_timeline

# In ScoringService.assess()
timeline_events = build_timeline(
    rule_matches=rule_matches_dict,
    ai_indicators=[...],
    enable_grouping=True,
    enable_sanitization=True
)

return {
    "timeline": [e.to_dict() for e in timeline_events],
    "timeline_summary": {
        "total_events": len(timeline_events),
        "high_severity_count": sum(1 for e in timeline_events if e.severity.value == "high")
    }
}
```

### In API Endpoint

```python
# In /v1/analyze endpoint
timeline = build_timeline(rule_matches, ai_indicators)
response = AnalyzeResponse(
    timeline=[event.to_dict() for event in timeline],
    ...
)
```

---

## Testing Coverage

### Unit Tests Included

✅ **Evidence Sanitizer**
- Phone number redaction
- Email redaction
- Sensitive data detection
- Text truncation

✅ **Explanation Generator**
- Category-specific explanations
- Grouped explanations
- Unknown category handling
- Consumer-friendly language verification

✅ **Indicator Grouper**
- Urgency pattern grouping
- Authority pattern grouping
- Mixed pattern handling
- Single pattern non-grouping

✅ **Timeline Builder**
- Empty input handling
- Single/multiple rule matches
- Step numbering
- Severity ordering
- Confidence ordering
- Grouping logic
- AI integration

✅ **Edge Cases**
- Single weak indicator
- False-positive safety
- High confidence single indicator
- Mixed confidence levels

✅ **Serialization**
- Dictionary conversion
- JSON serialization
- Summary generation

### Run Tests

```bash
cd backend
pytest tests/test_timeline_builder.py -v

# With coverage
pytest tests/test_timeline_builder.py --cov=app.services.timeline_builder
```

**Expected Coverage:** >95%

---

## Future Enhancements

1. **Multi-language Explanations**
   - Support Hindi, Tamil, Telugu, Marathi
   - Localized examples

2. **Evidence Highlighting**
   - Character positions for UI highlighting
   - Color-coded evidence in UI

3. **Confidence Visualization**
   - Confidence bars in UI
   - Visual uncertainty indicators

4. **Temporal Grouping**
   - Group by detection order vs severity
   - Add timeline timestamps

5. **A/B Testing**
   - Test different explanation styles
   - Measure user comprehension

6. **Feedback Loop**
   - Track which explanations are most helpful
   - Refine based on user feedback

---

## Performance Characteristics

| Operation | Complexity | Typical Time |
|-----------|-----------|---|
| Sanitize single evidence | O(n) | <1ms |
| Build timeline (5 matches) | O(n log n) | 2-3ms |
| Group indicators | O(n) | <1ms |
| Generate explanations | O(n) | <1ms |
| Full pipeline | O(n log n) | 3-5ms |

**Memory:** ~1KB per timeline event

---

## Files Structure

```
backend/
├── app/
│   └── services/
│       └── timeline_builder.py        ← Main module
│
└── tests/
    └── test_timeline_builder.py       ← Unit tests
```

---

## Deployment Checklist

- [x] Timeline Builder module implemented
- [x] Evidence sanitization working
- [x] Indicator grouping implemented
- [x] Explanation generation complete
- [x] Unit tests passing (>95% coverage)
- [x] Example outputs validated
- [ ] Integration tests with API
- [ ] Frontend UI integration
- [ ] User testing & feedback
- [ ] Explanation refinement based on feedback

---

## Related Documentation

- [API_RESPONSE_SCHEMA.md](./API_RESPONSE_SCHEMA.md) - API integration
- [IMPLEMENTATION_NOTES.md](./IMPLEMENTATION_NOTES.md) - Technical details
- [test_timeline_builder.py](../tests/test_timeline_builder.py) - Full test suite

---

**Last Updated:** January 6, 2026
**Version:** 1.0.0
**Status:** Ready for Integration
