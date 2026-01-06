# API Response Schema v2.0 - UI-Optimized

## Overview
Updated `/v1/analyze` response to fully support timeline-based UI with separate rule/AI scoring and detection mode indicators.

---

## Response Schema

```json
{
  // Core Risk Assessment
  "overall_risk_score": 88,           // 0-100, weighted combination
  "risk_level": "HIGH",               // "LOW" | "MEDIUM" | "HIGH"
  
  // Component Scores
  "rules_score": 85,                  // 0-100, rule-based score
  "ai_score": 92,                     // 0-100 | null, AI/LLM score
  
  // Detection Mode
  "mode": "RULES_PLUS_AI",            // "RULES_ONLY" | "RULES_PLUS_AI"
  
  // Timeline of Red Flags (Ordered)
  "timeline": [
    {
      "step_number": 1,
      "indicator": "RBI/Government Impersonation",
      "evidence": "I am from RBI. Your account is suspended",
      "severity": "high",             // "low" | "medium" | "high"
      "explanation": "Detected impersonation_authority pattern",
      "rule_id": "rule_rbi_impersonation",
      "source": "rules"               // "rules" | "ai"
    },
    {
      "step_number": 2,
      "indicator": "Urgency/Time Pressure",
      "evidence": "within 10 minutes",
      "severity": "medium",
      "explanation": "Detected urgency pattern",
      "rule_id": "rule_urgency_pressure",
      "source": "rules"
    },
    {
      "step_number": 3,
      "indicator": "Payment Request",
      "evidence": "Pay Rs 999 via UPI",
      "severity": "high",
      "explanation": "Detected payment_request pattern",
      "rule_id": "rule_payment_request",
      "source": "rules"
    },
    {
      "step_number": 4,
      "indicator": "Authority Impersonation + Urgency Combo",
      "evidence": "(AI-detected pattern)",
      "severity": "medium",
      "explanation": "Identified through AI reasoning",
      "rule_id": null,
      "source": "ai"
    }
  ],
  
  // Summary Indicators
  "detected_indicators": [
    "RBI/Government Impersonation",
    "Urgency/Time Pressure",
    "Payment Request",
    "Authority Impersonation + Urgency Combo"
  ],
  
  // Explanations
  "explanation": "⚠️ HIGH RISK - This message shows strong signs of fraud. Detected: RBI/Government Impersonation, Urgency/Time Pressure, Payment Request. Classic authority impersonation scam combining government identity with urgent payment demand.",
  
  "recommended_action": "🛑 DO NOT PROCEED. Do not send money or share any information • Block and report this sender immediately • Verify through official channels only (bank helpline, official website)",
  
  // AI Analysis (if available)
  "ai_reasoning": "Classic authority impersonation scam combining government identity with urgent payment demand.",
  "ai_indicators": [
    "Authority Impersonation + Urgency Combo",
    "Unsolicited Payment Request",
    "Threat of Account Suspension"
  ],
  
  // Detailed Rule Matches
  "rule_matches": [
    {
      "rule_name": "RBI/Government Impersonation",
      "category": "impersonation_authority",
      "weight": 25,
      "evidence": "I am from RBI. Your account is suspended"
    },
    {
      "rule_name": "Urgency/Time Pressure",
      "category": "urgency",
      "weight": 20,
      "evidence": "within 10 minutes"
    },
    {
      "rule_name": "Payment Request",
      "category": "payment_request",
      "weight": 30,
      "evidence": "Pay Rs 999 via UPI"
    }
  ],
  
  // Confidence & Status
  "confidence": "high",                // "low" | "medium" | "high"
  "degraded": false,                   // true if LLM unavailable
  
  // Metadata
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "processing_time_ms": 847.23
}
```

---

## UI Mapping Guide

### Status Bar
```
Mode: RULES_PLUS_AI  →  "🤖 Rules + AI Detection Active"
Mode: RULES_ONLY     →  "🔧 Rules-Only Mode (AI Unavailable)"
degraded: false      →  "✅ All Systems Operational"
degraded: true       →  "⚠️ Degraded Mode - LLM Unavailable"
```

### Score Display
```
Overall Risk Score: {overall_risk_score}%
├─ Rule-Based Score: {rules_score}%
└─ AI Score: {ai_score}%  (or "N/A" if null)
```

### Timeline Rendering
```
FOR each item in timeline (ordered by step_number):
  DISPLAY:
    Step {step_number}: {indicator}
    Severity: [●●●○○] {severity}
    Evidence: "{evidence}"
    Explanation: {explanation}
    Source: [rules] or [ai]
```

### Risk Level Color Coding
```
risk_level = "HIGH"   → Red background (#ff4444)
risk_level = "MEDIUM" → Orange background (#ff9800)
risk_level = "LOW"    → Green background (#4caf50)
```

---

## Detection Mode Logic

### RULES_PLUS_AI
- LLM service available and returned score
- Both `rules_score` and `ai_score` populated
- `ai_reasoning` and `ai_indicators` included
- Timeline contains mixed sources ("rules" + "ai")

### RULES_ONLY
- LLM service unavailable or disabled
- Only `rules_score` populated
- `ai_score` = null
- `ai_reasoning` = null
- Timeline contains only "rules" sources
- `degraded` = true

---

## Backward Compatibility Notes

### Breaking Changes from v1.0
1. **Renamed Fields:**
   - `risk_score` → `overall_risk_score`
   - `rule_score` → `rules_score`
   - `llm_score` → `ai_score`
   - `llm_reasoning` → `ai_reasoning`

2. **New Required Fields:**
   - `mode` (string)
   - `timeline` (array)
   - `ai_indicators` (array | null)

3. **Case Changes:**
   - `risk_level` now uppercase: "LOW", "MEDIUM", "HIGH" (was lowercase)

### Migration Guide for v1.0 Clients

```typescript
// Old v1.0 code:
const score = response.risk_score;
const ruleScore = response.rule_score;
const llmScore = response.llm_score;

// New v2.0 code:
const score = response.overall_risk_score;
const ruleScore = response.rules_score;
const aiScore = response.ai_score;
const mode = response.mode;  // NEW
const timeline = response.timeline;  // NEW

// Handle case change:
const riskLevel = response.risk_level.toLowerCase();
```

### Graceful Degradation
All clients MUST handle `ai_score = null` gracefully:
```javascript
// Display AI score only if available
if (response.ai_score !== null) {
  displayAIScore(response.ai_score);
} else {
  displayMessage("AI analysis unavailable");
}
```

---

## Example Responses

### High Risk - Rules + AI
```json
{
  "overall_risk_score": 88,
  "risk_level": "HIGH",
  "rules_score": 85,
  "ai_score": 92,
  "mode": "RULES_PLUS_AI",
  "timeline": [
    {"step_number": 1, "indicator": "RBI Impersonation", "severity": "high", "source": "rules"},
    {"step_number": 2, "indicator": "Urgency Pressure", "severity": "medium", "source": "rules"},
    {"step_number": 3, "indicator": "Payment Request", "severity": "high", "source": "rules"},
    {"step_number": 4, "indicator": "Authority + Urgency Combo", "severity": "medium", "source": "ai"}
  ],
  "detected_indicators": ["RBI Impersonation", "Urgency Pressure", "Payment Request"],
  "ai_reasoning": "Classic authority impersonation with urgent payment demand.",
  "ai_indicators": ["Authority + Urgency Combo", "Unsolicited Payment"],
  "degraded": false
}
```

### Medium Risk - Rules Only (Degraded)
```json
{
  "overall_risk_score": 45,
  "risk_level": "MEDIUM",
  "rules_score": 45,
  "ai_score": null,
  "mode": "RULES_ONLY",
  "timeline": [
    {"step_number": 1, "indicator": "Urgency Pressure", "severity": "medium", "source": "rules"},
    {"step_number": 2, "indicator": "Off-Platform Communication", "severity": "medium", "source": "rules"}
  ],
  "detected_indicators": ["Urgency Pressure", "Off-Platform Communication"],
  "ai_reasoning": null,
  "ai_indicators": null,
  "degraded": true
}
```

### Low Risk - Rules + AI
```json
{
  "overall_risk_score": 12,
  "risk_level": "LOW",
  "rules_score": 0,
  "ai_score": 5,
  "mode": "RULES_PLUS_AI",
  "timeline": [],
  "detected_indicators": [],
  "ai_reasoning": "Message appears legitimate with standard business communication patterns.",
  "ai_indicators": [],
  "degraded": false
}
```

---

## Timeline Generation Logic

```python
# Pseudocode for timeline generation
timeline = []
step = 1

# Add all rule matches
for rule_match in rule_matches:
    severity = map_weight_to_severity(rule_match.weight)
    timeline.append({
        "step_number": step,
        "indicator": rule_match.rule_name,
        "evidence": truncate(rule_match.evidence, 100),
        "severity": severity,
        "explanation": f"Detected {rule_match.category} pattern",
        "rule_id": rule_match.rule_id,
        "source": "rules"
    })
    step += 1

# Add AI-unique indicators (not already in rules)
if llm_available:
    for ai_indicator in ai_indicators[:3]:
        if ai_indicator not in rule_names:
            timeline.append({
                "step_number": step,
                "indicator": ai_indicator,
                "evidence": "(AI-detected pattern)",
                "severity": "medium",
                "explanation": "Identified through AI reasoning",
                "rule_id": null,
                "source": "ai"
            })
            step += 1

# Timeline is ordered by step_number (sequential detection order)
```

---

## Severity Mapping

```python
# Map rule weights to severity levels
SEVERITY_MAP = {
    35: "high",      # OTP/PIN requests
    30: "high",      # Guaranteed returns, Payment requests
    25: "high",      # RBI/Gov impersonation, Bank impersonation, KYC threats, Secrecy
    20: "medium",    # Urgency, Fees, Off-platform
    15: "medium",    # Cryptocurrency
    10: "low"        # Lottery (if added)
}
```

---

## Status Indicators for UI

```typescript
// Status badge logic
function getStatusBadge(response) {
  const badges = [];
  
  // Mode badge
  if (response.mode === "RULES_PLUS_AI") {
    badges.push({ label: "🤖 AI Active", color: "blue" });
  } else {
    badges.push({ label: "🔧 Rules Only", color: "orange" });
  }
  
  // System status
  if (!response.degraded) {
    badges.push({ label: "✅ Live", color: "green" });
  } else {
    badges.push({ label: "⚠️ Degraded", color: "yellow" });
  }
  
  // Security
  badges.push({ label: "🔒 Secure", color: "green" });
  
  // LLM status
  if (response.ai_score !== null) {
    badges.push({ label: "LLM: Available", color: "green" });
  } else {
    badges.push({ label: "LLM: Optional", color: "gray" });
  }
  
  return badges;
}
```

---

## Testing the New Schema

```bash
# Test with High Risk example
curl -X POST http://localhost:8000/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "I am from RBI. Your account is suspended. Pay Rs 999 via UPI within 10 minutes.",
    "options": {
      "consent": true,
      "enable_llm": true
    }
  }' | jq '.'

# Expected output fields:
# ✓ overall_risk_score: 85-95
# ✓ risk_level: "HIGH"
# ✓ rules_score: 80-90
# ✓ ai_score: 85-95 (or null if LLM unavailable)
# ✓ mode: "RULES_PLUS_AI" or "RULES_ONLY"
# ✓ timeline: [3-4 items with step_number, severity, source]
# ✓ ai_reasoning: present if mode=RULES_PLUS_AI
```

---

## Summary of Changes

### Added
- `overall_risk_score` (renamed from `risk_score`)
- `rules_score` (renamed from `rule_score`)
- `ai_score` (renamed from `llm_score`, nullable)
- `mode` ("RULES_ONLY" | "RULES_PLUS_AI")
- `timeline` (ordered array of red flags)
- `ai_reasoning` (renamed from `llm_reasoning`)
- `ai_indicators` (new field)

### Modified
- `risk_level` now uppercase ("LOW", "MEDIUM", "HIGH")
- Timeline generation logic for step-by-step display
- Severity mapping from rule weights

### Removed
- No fields removed, only renamed for clarity

### Backward Compatibility
- Old field names removed - v1.0 clients must update
- Case sensitivity change in `risk_level`
- New required fields may break strict schema validators
- **Recommendation:** Implement v2 with version prefix `/v2/analyze` if supporting v1 clients
