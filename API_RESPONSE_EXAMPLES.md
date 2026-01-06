# Enhanced API Response Format - Explainability Example

## Complete Response with Explainability Fields

This document shows the production-grade API response format with full explainability, rule governance, and confidence scoring.

---

## Request Example

```json
{
  "text": "I am RBI official. Your account is suspended due to unusual activity. You must send ₹5000 immediately via UPI to verify. Share your OTP when done. Keep this confidential between us. Only contact me on WhatsApp.",
  "context": {
    "locale": "IN",
    "channel": "whatsapp",
    "claimed_org": "RBI"
  },
  "options": {
    "consent": true,
    "store_result": false,
    "enable_llm": true,
    "language": "en"
  }
}
```

---

## Response Example (v2.0.0 - Production Grade)

```json
{
  "risk_band": "high",
  "risk_score": 87,
  "risk_score_rules": 85,
  "risk_score_llm": 90,
  
  "factors": [
    {
      "rule_id": "credential_theft",
      "label": "OTP/PIN/Credential Request",
      "category": "credential_theft",
      "severity": "critical",
      "weight": 45,
      "confidence": 0.96,
      "matched_phrases": [
        "OTP",
        "Share your OTP"
      ],
      "evidence_span": "Share your OTP",
      "start": 165,
      "end": 179,
      "explanation": "Never share OTP with anyone. This is a definite fraud indicator. Legitimate banks never request OTP via chat or call.",
      "enabled": true
    },
    {
      "rule_id": "impersonation_rbi",
      "label": "RBI/Government Impersonation",
      "category": "impersonation_authority",
      "severity": "critical",
      "weight": 40,
      "confidence": 0.97,
      "matched_phrases": [
        "RBI official"
      ],
      "evidence_span": "I am RBI official",
      "start": 0,
      "end": 17,
      "explanation": "Government agencies like RBI never initiate contact about account issues. Claiming to be 'I am RBI official' is a major red flag for fraud.",
      "enabled": true
    },
    {
      "rule_id": "payment_request",
      "label": "Direct Payment/Money Request",
      "category": "payment_request",
      "severity": "high",
      "weight": 30,
      "confidence": 0.88,
      "matched_phrases": [
        "send ₹5000",
        "via UPI"
      ],
      "evidence_span": "send ₹5000 immediately via UPI",
      "start": 112,
      "end": 143,
      "explanation": "Money requests should be verified through official channels. Requesting immediate payment via 'send ₹5000 immediately via UPI' is suspicious when combined with impersonation.",
      "enabled": true
    },
    {
      "rule_id": "urgency_pressure",
      "label": "Urgency and Time Pressure",
      "category": "urgency_pressure",
      "severity": "high",
      "weight": 25,
      "confidence": 0.82,
      "matched_phrases": [
        "immediately",
        "must"
      ],
      "evidence_span": "must send ₹5000 immediately",
      "start": 95,
      "end": 124,
      "explanation": "Artificial urgency 'must send ₹5000 immediately' is used to pressure victims into making hasty decisions without verification.",
      "enabled": true
    },
    {
      "rule_id": "secrecy_offplatform",
      "label": "Secrecy and Off-Platform Communication",
      "category": "secrecy_offplatform",
      "severity": "critical",
      "weight": 30,
      "confidence": 0.94,
      "matched_phrases": [
        "Keep this confidential",
        "Only contact me on WhatsApp"
      ],
      "evidence_span": "Keep this confidential",
      "start": 195,
      "end": 216,
      "explanation": "Legitimate organizations never ask you to keep things secret. Scammers insist on secrecy to avoid detection. 'Keep this confidential' and 'Only contact me on WhatsApp' are red flags.",
      "enabled": true
    }
  ],
  
  "explainability": {
    "total_rules_triggered": 5,
    "unique_categories": [
      "credential_theft",
      "impersonation_authority",
      "payment_request",
      "urgency_pressure",
      "secrecy_offplatform"
    ],
    "severity_breakdown": {
      "critical": 3,
      "high": 2,
      "medium": 0,
      "low": 0,
      "info": 0
    },
    "high_confidence_factors": [
      "credential_theft",
      "secrecy_offplatform",
      "impersonation_rbi"
    ],
    "explanation_summary": "🚨 CRITICAL FRAUD INDICATORS DETECTED:\n  • CRITICAL: Requesting OTP (credential theft), Claiming to be government authority (impersonation), Insisting on secrecy (off-platform)\n  • HIGH: Creating time pressure (urgency), Requesting money (payment)\n\nThis combines multiple severe fraud tactics: impersonation + urgency + money request + credential theft + secrecy. High confidence fraud attempt.",
    "recommended_actions": [
      "🛑 DO NOT send money or share personal information",
      "Block and report this sender immediately",
      "Verify through official channels (RBI helpline 1800-123-5000, bank app)",
      "Report to cybercrime.gov.in - File cyber crime complaint",
      "Keep all messages as evidence"
    ]
  },
  
  "llm": {
    "risk_score_llm": 90,
    "reasoning": "This message exhibits multiple severe fraud indicators in a coordinated attack pattern: (1) Government impersonation (RBI) creates false authority, (2) Account suspension threat creates fear, (3) Urgent payment demand creates time pressure, (4) OTP request attempts to capture credentials, (5) Secrecy demands prevent victim from consulting legitimate sources. This is a classic advanced persistent scam combining social engineering, impersonation, and urgency tactics. Confidence: HIGH.",
    "key_indicators": [
      "Government impersonation",
      "Account suspension threat",
      "Urgent payment request",
      "OTP credential theft",
      "Secrecy and off-platform communication",
      "Multi-stage attack pattern"
    ],
    "confidence": "high"
  },
  
  "advice": [
    "✋ STOP - Do not engage further with this sender",
    "🔒 Secure your account - Change password, enable 2FA",
    "📞 Call your bank directly using number from your card/passbook (NOT from message)",
    "📸 Screenshot this conversation for evidence",
    "🚨 Report at cybercrime.gov.in OR your nearest police station",
    "⚠️ This is likely part of a coordinated scam - warn friends/family about similar messages",
    "❓ If unsure, always contact your bank through official channels, never through chat"
  ],
  
  "evidence_highlights": [
    {
      "text": "RBI official",
      "start": 0,
      "end": 17,
      "category": "impersonation",
      "rule_id": "impersonation_rbi",
      "confidence": 0.97
    },
    {
      "text": "account is suspended",
      "start": 30,
      "end": 50,
      "category": "account_threat",
      "rule_id": "account_suspension_threat",
      "confidence": 0.85
    },
    {
      "text": "₹5000 immediately",
      "start": 112,
      "end": 128,
      "category": "payment_request",
      "rule_id": "payment_request",
      "confidence": 0.88
    },
    {
      "text": "Share your OTP",
      "start": 165,
      "end": 179,
      "category": "credential_theft",
      "rule_id": "credential_theft",
      "confidence": 0.96
    },
    {
      "text": "Keep this confidential",
      "start": 195,
      "end": 216,
      "category": "secrecy",
      "rule_id": "secrecy_offplatform",
      "confidence": 0.94
    }
  ],
  
  "disclaimer": "This tool provides preventive guidance based on pattern matching and AI analysis. It is NOT a substitute for official guidance from banks or law enforcement. Always verify through official channels. If you believe you are being scammed, report to cybercrime.gov.in or your local authorities.",
  
  "degraded": false,
  
  "meta": {
    "version": "2.0.0",
    "latency_ms": 342,
    "timestamp": "2026-01-05T14:32:18.456Z",
    "request_id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

---

## Response Field Descriptions

### Top-Level Fields

| Field | Type | Description |
|-------|------|-------------|
| `risk_band` | String | Risk category: "low", "medium", or "high" |
| `risk_score` | Integer | Final weighted score (0-100) |
| `risk_score_rules` | Integer | Score from rules engine only (0-100) |
| `risk_score_llm` | Integer | Score from LLM analysis (0-100) |
| `factors` | Array | Array of matched fraud indicators (RiskFactor objects) |
| `explainability` | Object | Detailed explanation structure |
| `llm` | Object | LLM analysis results (if enabled) |
| `advice` | Array | User-facing action recommendations |
| `evidence_highlights` | Array | Text spans highlighting suspicious phrases |
| `disclaimer` | String | Legal disclaimer |
| `degraded` | Boolean | True if LLM unavailable (rules-only mode) |
| `meta` | Object | Response metadata (version, timestamp, request_id) |

### RiskFactor Fields (Explainability)

| Field | Type | Purpose |
|-------|------|---------|
| `rule_id` | String | Unique rule identifier (e.g., "credential_theft") |
| `label` | String | Human-readable rule name |
| `category` | String | Rule category for grouping |
| `severity` | String | Severity level: "critical", "high", "medium", "low", "info" |
| `weight` | Integer | Weight contribution to score (0-100) |
| `confidence` | Float | Confidence this indicates fraud (0.0-1.0) |
| `matched_phrases` | Array | All matching phrases from text |
| `evidence_span` | String | Primary matched text for display |
| `start` | Integer | Character position start |
| `end` | Integer | Character position end |
| `explanation` | String | Why this is suspicious (for users) |
| `enabled` | Boolean | Whether rule is active |

### Explainability Fields

| Field | Type | Purpose |
|-------|------|---------|
| `total_rules_triggered` | Integer | Count of matched rules |
| `unique_categories` | Array | List of unique rule categories |
| `severity_breakdown` | Object | Count by severity level |
| `high_confidence_factors` | Array | Rule IDs with high confidence matches |
| `explanation_summary` | String | Natural language summary |
| `recommended_actions` | Array | Ranked action recommendations |

---

## Backward Compatibility

### Old Clients (v1.0.0)

Old API clients can ignore new fields:

```json
{
  "risk_band": "high",
  "risk_score": 87,
  "factors": [/* ... */],
  "advice": [/* ... */],
  "meta": {/* ... */}
  
  // New fields in v2.0.0 (ignored by old clients):
  // "explainability": {...},
  // "risk_score_rules": 85,
  // "risk_score_llm": 90
}
```

### Migration Path

1. **Old Client (v1.0)**: Works with v2.0 response (uses `risk_score` only)
2. **New Client (v2.0)**: Uses `explainability`, `risk_score_rules`, `risk_score_llm`
3. **Future (v3.0)**: Can deprecate old fields if needed

---

## Usage Examples

### Example 1: JavaScript/TypeScript Client

```typescript
interface RiskFactor {
  rule_id: string;
  label: string;
  explanation: string;
  confidence: number;
  matched_phrases: string[];
}

async function analyzeText(text: string) {
  const response = await fetch('/v1/analyze', {
    method: 'POST',
    body: JSON.stringify({
      text: text,
      context: { locale: 'IN', channel: 'whatsapp' },
      options: { consent: true, enable_llm: true }
    })
  });
  
  const data = await response.json();
  
  // Use explainability for user explanation
  console.log('Risk:', data.risk_band);
  console.log('Explanation:', data.explainability.explanation_summary);
  console.log('Actions:', data.explainability.recommended_actions);
  
  // Display each factor with explanation
  for (const factor of data.factors) {
    console.log(`[${factor.severity}] ${factor.label}`);
    console.log(`  Confidence: ${(factor.confidence * 100).toFixed(0)}%`);
    console.log(`  Why: ${factor.explanation}`);
    console.log(`  Evidence: "${factor.matched_phrases.join('", "')}"`);
  }
}
```

### Example 2: Python Client

```python
import requests

response = requests.post('http://localhost:8000/v1/analyze', json={
    'text': 'I am RBI official...',
    'context': {'locale': 'IN', 'channel': 'whatsapp'},
    'options': {'consent': True, 'enable_llm': True}
})

data = response.json()

# Access explainability
print(f"Risk Band: {data['risk_band']}")
print(f"Risk Score: {data['risk_score']} (Rules: {data['risk_score_rules']}, LLM: {data['risk_score_llm']})")
print(f"\nExplanation:\n{data['explainability']['explanation_summary']}")
print(f"\nRecommended Actions:")
for action in data['explainability']['recommended_actions']:
    print(f"  • {action}")

# Access individual factor explanations
for factor in data['factors']:
    print(f"\n[{factor['severity'].upper()}] {factor['label']}")
    print(f"  {factor['explanation']}")
```

### Example 3: curl

```bash
curl -X POST http://localhost:8000/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "I am RBI official. Your account is suspended.",
    "context": {"locale": "IN", "channel": "whatsapp"},
    "options": {"consent": true, "enable_llm": true}
  }' | jq '.explainability'
```

---

## Summary

The enhanced API response provides:

✅ **Transparency** - Users understand WHY something is flagged  
✅ **Confidence Scores** - Each indicator shows how confident we are  
✅ **Explainability** - Plain English explanations of fraud tactics  
✅ **Evidence** - Exact matching phrases with positions  
✅ **Actionability** - Clear recommended actions  
✅ **Backward Compatibility** - Old clients still work  
✅ **Production-Ready** - Versioned, validated, governance-compliant  

