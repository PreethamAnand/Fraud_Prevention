# Timeline Builder - Practical Examples

## Example 1: High Risk RBI Scam

### Input

```python
from app.services.timeline_builder import build_timeline, RuleMatch

matches = [
    RuleMatch(
        rule_id="rule_rbi_impersonation",
        rule_name="RBI/Government Impersonation",
        category="impersonation_authority",
        severity_weight=25,
        evidence="I am from RBI. Your account is suspended.",
        pattern_type="impersonation_authority",
        confidence=0.99
    ),
    RuleMatch(
        rule_id="rule_urgency",
        rule_name="Urgency/Time Pressure",
        category="urgency_pressure",
        severity_weight=20,
        evidence="within 10 minutes",
        pattern_type="urgency_pressure",
        confidence=0.88
    ),
    RuleMatch(
        rule_id="rule_deadline",
        rule_name="Deadline Threat",
        category="deadline",
        severity_weight=20,
        evidence="or face legal action",
        pattern_type="deadline",
        confidence=0.90
    ),
    RuleMatch(
        rule_id="rule_payment",
        rule_name="Payment Request",
        category="payment_request",
        severity_weight=30,
        evidence="Pay Rs 999 via UPI",
        pattern_type="payment_request",
        confidence=0.95
    )
]

timeline = build_timeline(matches, enable_grouping=True)
```

### Output

```json
[
  {
    "step_number": 1,
    "indicator": "Authority Impersonation",
    "severity": "high",
    "evidence": "I am from RBI. Your account is ••••••••",
    "explanation": "The message claims to be from official authorities. Real authorities use official channels and don't threaten immediate action. Verify through official numbers/websites.",
    "source": "rules",
    "confidence": 0.99,
    "additional_context": "Detected from 2 related patterns"
  },
  {
    "step_number": 2,
    "indicator": "Unsolicited Payment Request",
    "severity": "high",
    "evidence": "Pay Rs 999 via UPI",
    "explanation": "The message requests payment without proper justification. Check if the request is legitimate before paying. Use official payment methods only.",
    "source": "rules",
    "confidence": 0.95
  },
  {
    "step_number": 3,
    "indicator": "Urgency and Time Pressure Tactics",
    "severity": "medium",
    "evidence": "within 10 minutes | or face legal action",
    "explanation": "Multiple tactics are used to create artificial urgency and panic. Scammers do this so you act without thinking. Take time to verify before responding.",
    "source": "rules",
    "confidence": 0.89,
    "additional_context": "Detected from 2 related patterns"
  }
]
```

### UI Display

```
🚨 HIGH RISK DETECTED

Step 1: Authority Impersonation
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Severity: 🔴 HIGH (99% confident)
Evidence: "I am from RBI. Your account is ••••••••"
Explanation: The message claims to be from official authorities. Real authorities use official channels and don't threaten immediate action. Verify through official numbers/websites.
Note: Detected from 2 related patterns

Step 2: Unsolicited Payment Request
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Severity: 🔴 HIGH (95% confident)
Evidence: "Pay Rs 999 via UPI"
Explanation: The message requests payment without proper justification. Check if the request is legitimate before paying. Use official payment methods only.

Step 3: Urgency and Time Pressure Tactics
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Severity: 🟡 MEDIUM (89% confident)
Evidence: "within 10 minutes | or face legal action"
Explanation: Multiple tactics are used to create artificial urgency and panic. Scammers do this so you act without thinking. Take time to verify before responding.
Note: Detected from 2 related patterns

⚠️ RECOMMENDATION: DO NOT RESPOND. Block and report this sender immediately.
```

---

## Example 2: Investment Scam with AI

### Input

```python
from app.services.timeline_builder import build_timeline, RuleMatch, AIIndicator

matches = [
    RuleMatch(
        rule_id="rule_guaranteed_returns",
        rule_name="Guaranteed Returns",
        category="guaranteed_returns",
        severity_weight=30,
        evidence="Guaranteed 50% returns in 30 days",
        pattern_type="guaranteed_returns",
        confidence=0.98
    ),
    RuleMatch(
        rule_id="rule_urgency_spots",
        rule_name="Limited Spots",
        category="urgency_pressure",
        severity_weight=20,
        evidence="only 2 spots left",
        pattern_type="urgency_pressure",
        confidence=0.85
    ),
    RuleMatch(
        rule_id="rule_offplatform",
        rule_name="Off-Platform Communication",
        category="off_platform",
        severity_weight=20,
        evidence="WhatsApp me your bank details",
        pattern_type="off_platform",
        confidence=0.92
    )
]

ai_indicators = [
    AIIndicator(
        name="Classic Investment Scam Pattern",
        category="investment_fraud",
        reasoning="Combines unrealistic returns, artificial scarcity, and credential harvesting - signature of ponzi/MLM scheme",
        confidence=0.91
    )
]

timeline = build_timeline(matches, ai_indicators, enable_grouping=True)
```

### Output

```json
[
  {
    "step_number": 1,
    "indicator": "Guaranteed Returns",
    "severity": "high",
    "evidence": "Guaranteed 50% returns in 30 days",
    "explanation": "Promises guaranteed or exceptionally high returns. No investment can guarantee returns.",
    "source": "rules",
    "confidence": 0.98
  },
  {
    "step_number": 2,
    "indicator": "Urgency and Time Pressure Tactics",
    "severity": "medium",
    "evidence": "only 2 spots left",
    "explanation": "Multiple tactics are used to create artificial urgency and panic. Scammers do this so you act without thinking. Take time to verify before responding.",
    "source": "rules",
    "confidence": 0.85,
    "additional_context": "Detected from 1 related pattern"
  },
  {
    "step_number": 3,
    "indicator": "Off-Platform Communication (AI-assisted)",
    "severity": "medium",
    "evidence": "WhatsApp me your bank details",
    "explanation": "AI-assisted insight: Sophisticated approach to avoid detection and maintain operational security. (This is additional pattern analysis; rule-based detections are primary indicators.)",
    "source": "ai",
    "confidence": 0.92,
    "additional_context": "AI-detected pattern - supports rule-based findings"
  },
  {
    "step_number": 4,
    "indicator": "Classic Investment Scam Pattern (AI-assisted)",
    "severity": "high",
    "evidence": "(Pattern analysis - no specific text)",
    "explanation": "AI-assisted insight: Combines unrealistic returns, artificial scarcity, and credential harvesting - signature of ponzi/MLM scheme. (This is additional pattern analysis; rule-based detections are primary indicators.)",
    "source": "ai",
    "confidence": 0.91
  }
]
```

---

## Example 3: Medium Risk Cryptic Message

### Input

```python
from app.services.timeline_builder import build_timeline, RuleMatch

matches = [
    RuleMatch(
        rule_id="rule_otp",
        rule_name="OTP/PIN Request",
        category="otp_request",
        severity_weight=35,
        evidence="Enter your 6-digit OTP",
        pattern_type="otp_request",
        confidence=0.96
    )
]

timeline = build_timeline(matches, enable_grouping=True, enable_sanitization=True)
```

### Output

```json
[
  {
    "step_number": 1,
    "indicator": "Credential/Verification Request",
    "severity": "high",
    "evidence": "Enter your 6-digit OTP",
    "explanation": "The message asks for sensitive information. Legitimate organizations never ask for these. Never share them with anyone.",
    "source": "rules",
    "confidence": 0.96
  }
]
```

---

## Example 4: Low Risk Legitimate Message

### Input

```python
from app.services.timeline_builder import build_timeline

# No matches - all rules passed
timeline = build_timeline([], enable_grouping=True)
```

### Output

```json
[]
```

### UI Display

```
✓ LOW RISK
━━━━━━━━━━━━━━━━━━━━━━━

Timeline: No red flags detected

Recommendation: Appears legitimate, but remain cautious.
Always verify financial requests through official channels.
```

---

## Example 5: Degraded Mode (LLM Unavailable)

### Input

```python
from app.services.timeline_builder import build_timeline, RuleMatch

matches = [
    RuleMatch(
        rule_id="rule_kyc",
        rule_name="KYC Suspension Threat",
        category="kyc_suspension",
        severity_weight=25,
        evidence="Your KYC is suspended. Update it now",
        pattern_type="kyc_suspension",
        confidence=0.94
    ),
    RuleMatch(
        rule_id="rule_urgent",
        rule_name="Urgency",
        category="urgency_pressure",
        severity_weight=20,
        evidence="immediately",
        pattern_type="urgency_pressure",
        confidence=0.80
    )
]

# Note: No AI indicators (LLM unavailable)
timeline = build_timeline(matches, enable_grouping=True)

# Equivalent to mode="RULES_ONLY" in API response
```

### Output

```json
[
  {
    "step_number": 1,
    "indicator": "Credential/Verification Request",
    "severity": "high",
    "evidence": "Your KYC is suspended. Update it now",
    "explanation": "The message asks for sensitive information like OTP or PIN. Legitimate organizations never ask for these. Never share them with anyone.",
    "source": "rules",
    "confidence": 0.94
  },
  {
    "step_number": 2,
    "indicator": "Urgency and Time Pressure Tactics",
    "severity": "medium",
    "evidence": "immediately",
    "explanation": "Multiple tactics are used to create artificial urgency and panic. Scammers do this so you act without thinking. Take time to verify before responding.",
    "source": "rules",
    "confidence": 0.80,
    "additional_context": "Detected from 1 related pattern"
  }
]
```

### UI Status

```
⚠️ DEGRADED MODE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Status: Rule-based detection only
        (AI analysis unavailable)

Timeline of Red Flags: 2 detected
```

---

## Example 6: Sensitive Data Sanitization

### Before Sanitization

```
Text: "Call Preetham at 9876543210 or email preetham@example.com with your account number 5432109876543210"
```

### After Sanitization

```
Text: "Call •••••••••• at ••••••••••• or email •••••••••••••••••••••••••• with your account number •••••••••••••••••"
```

### In Timeline

```json
{
  "step_number": 1,
  "indicator": "Contact Information Leak",
  "severity": "high",
  "evidence": "Call ••••••••••• or email •••••••••••••••••••••••••••",
  "explanation": "The message requests personal contact information or account details. Never share these with anyone claiming to be from a bank or authority.",
  "source": "rules",
  "confidence": 0.97
}
```

---

## Example 7: Grouping Effectiveness

### Without Grouping

```
Timeline Items: 7
├─ Step 1: RBI Impersonation (HIGH, 0.99)
├─ Step 2: Bank Impersonation (HIGH, 0.95)
├─ Step 3: Account Suspension (MEDIUM, 0.90)
├─ Step 4: Urgency (MEDIUM, 0.88)
├─ Step 5: Time Limit (MEDIUM, 0.85)
├─ Step 6: Payment Request (HIGH, 0.92)
└─ Step 7: Account Verification (MEDIUM, 0.80)
```

### With Grouping

```
Timeline Items: 4
├─ Step 1: Authority Impersonation (HIGH, 0.97)
│   └─ Detected from 2 related patterns
├─ Step 2: Unsolicited Payment Request (HIGH, 0.92)
├─ Step 3: Urgency and Time Pressure Tactics (MEDIUM, 0.87)
│   └─ Detected from 2 related patterns
└─ Step 4: Credential/Verification Request (MEDIUM, 0.80)
```

**Reduction: 7 → 4 items (-43%)**

---

## Example 8: Confidence-Based Ordering

### Raw Detection Order

```
Rule 1: Payment Request (weight=30, confidence=0.90)
Rule 2: OTP Request (weight=35, confidence=0.99)
Rule 3: Urgency (weight=20, confidence=0.70)
```

### Ordered Timeline

```
Step 1: OTP Request (HIGH severity, 0.99 confidence)
Step 2: Payment Request (HIGH severity, 0.90 confidence)
Step 3: Urgency (MEDIUM severity, 0.70 confidence)
```

**Reason: Severity (HIGH > MEDIUM) → Confidence (0.99 > 0.90 > 0.70)**

---

## Example 9: Multiple Weak Indicators

### Input

```python
matches = [
    RuleMatch(
        rule_id="r1",
        rule_name="Unusual Capitalization",
        category="linguistic_anomaly",
        severity_weight=10,
        evidence="IMMEDIATE ACTION REQUIRED",
        pattern_type="linguistic",
        confidence=0.45
    ),
    RuleMatch(
        rule_id="r2",
        rule_name="Unknown Sender",
        category="sender_unknown",
        severity_weight=10,
        evidence="Sent by unknown contact",
        pattern_type="sender",
        confidence=0.50
    )
]

timeline = build_timeline(matches, enable_grouping=True)
```

### Output

```json
[
  {
    "step_number": 1,
    "indicator": "Unknown Sender",
    "severity": "low",
    "evidence": "Sent by unknown contact",
    "explanation": "This pattern is associated with fraudulent messages.",
    "source": "rules",
    "confidence": 0.50
  },
  {
    "step_number": 2,
    "indicator": "Unusual Capitalization",
    "severity": "low",
    "evidence": "IMMEDIATE ACTION REQUIRED",
    "explanation": "This pattern is associated with fraudulent messages.",
    "source": "rules",
    "confidence": 0.45
  }
]
```

**Note:** Low confidence indicators are still shown but at bottom of timeline

---

## Example 10: API Integration Response

### HTTP Request

```bash
POST /v1/analyze
Content-Type: application/json

{
  "text": "I am from RBI. Your account is suspended. Pay Rs 999 via UPI within 10 minutes.",
  "options": {
    "consent": true,
    "enable_llm": true,
    "store_result": false
  }
}
```

### HTTP Response

```json
{
  "overall_risk_score": 87,
  "risk_level": "HIGH",
  "rules_score": 85,
  "ai_score": 90,
  "mode": "RULES_PLUS_AI",
  "timeline": [
    {
      "step_number": 1,
      "indicator": "Authority Impersonation",
      "severity": "high",
      "evidence": "I am from RBI. Your account is ••••••••",
      "explanation": "The message claims to be from official authorities. Real authorities use official channels and don't threaten immediate action. Verify through official numbers/websites.",
      "source": "rules",
      "confidence": 0.99,
      "additional_context": "Detected from 2 related patterns"
    },
    {
      "step_number": 2,
      "indicator": "Unsolicited Payment Request",
      "severity": "high",
      "evidence": "Pay Rs 999 via UPI",
      "explanation": "The message requests payment without proper justification. Check if the request is legitimate before paying. Use official payment methods only.",
      "source": "rules",
      "confidence": 0.95
    },
    {
      "step_number": 3,
      "indicator": "Urgency and Time Pressure Tactics",
      "severity": "medium",
      "evidence": "within 10 minutes",
      "explanation": "Multiple tactics are used to create artificial urgency and panic. Scammers do this so you act without thinking. Take time to verify before responding.",
      "source": "rules",
      "confidence": 0.88,
      "additional_context": "Detected from 2 related patterns"
    }
  ],
  "detected_indicators": [
    "Authority Impersonation",
    "Unsolicited Payment Request",
    "Urgency and Time Pressure Tactics"
  ],
  "explanation": "⚠️ HIGH RISK - Multiple critical fraud indicators detected...",
  "recommended_action": "🛑 DO NOT PROCEED. Do not send money...",
  "confidence": "high",
  "degraded": false,
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "processing_time_ms": 243.45
}
```

---

## Explanation Gallery

### OTP/PIN Request

```
❌ "NO legitimate organization will ask for these."
```

### Urgency Tactics

```
❌ "Scammers pressure you to act without thinking."
```

### Authority Impersonation

```
❌ "Legitimate authorities don't contact you this way."
```

### Payment Request

```
❌ "Verify legitimacy through official channels first."
```

### Guaranteed Returns

```
❌ "No investment can guarantee returns."
```

### Lottery Scam

```
❌ "You can't win what you didn't enter."
```

### KYC Suspension

```
❌ "Used to panic you into sharing sensitive information."
```

### Off-Platform Communication

```
❌ "Scammers do this to avoid detection."
```

---

## Consumer-Friendly Language Examples

### ❌ Bad Examples

- "This message exhibits characteristics of a fraudulent communication"
- "Your cognitive biases are being exploited"
- "This is a phishing/smishing attack vector"
- "You are targeted for financial exploitation"

### ✅ Good Examples

- "This message may indicate fraud"
- "Be careful - this could be a scam"
- "Scammers use this tactic to bypass your natural caution"
- "Protect yourself by verifying through official channels"

---

## Summary

**Timeline Builder provides:**
1. ✅ Clear, step-by-step fraud indicator visualization
2. ✅ Safe evidence display (sensitive data redacted)
3. ✅ Grouped related indicators (fewer, bigger signals)
4. ✅ Non-accusatory, educational explanations
5. ✅ Separate rule-based and AI-assisted insights
6. ✅ Confidence transparency (0-100%)
7. ✅ Graceful degradation (works without AI)
8. ✅ Comprehensive test coverage

**Ready for production deployment!**

---

**Examples Version:** 1.0.0
**Last Updated:** January 6, 2026
