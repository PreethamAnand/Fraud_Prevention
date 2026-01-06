# Backend Implementation Notes - API v2.0 Update

## Summary of Changes

### 1. Response Model Updates (`backend/app/models.py`)

**Added:**
- `TimelineRedFlag` model for step-by-step red flag display

**Updated:**
- Enhanced `AnalyzeResponse` schema with timeline support

### 2. Main API Endpoint (`backend/app/main.py`)

**Added:**
- Timeline generation logic in `/v1/analyze` endpoint
- Detection mode determination (RULES_ONLY vs RULES_PLUS_AI)
- Severity mapping from rule weights

**Updated:**
- Response model to use new field names
- Risk level to uppercase format

### 3. Scoring Service (`backend/app/services/scoring_service.py`)

**No changes required** - Current implementation already provides:
- `rule_score` (normalized 0-100)
- `llm_score` (0-100 from LLM)
- `risk_level` classification
- Confidence determination
- Explanation and action generation

The endpoint layer handles transformation to new schema.

---

## Implementation Details

### Timeline Generation Algorithm

```python
# Located in: backend/app/main.py, analyze_text() function

# Step 1: Map rule weights to severity
severity_map = {
    30: "high",    # Guaranteed returns, Payment requests
    35: "high",    # OTP/PIN requests
    25: "high",    # Impersonation, KYC threats, Secrecy
    20: "medium",  # Urgency, Fees, Off-platform
    15: "medium"   # Cryptocurrency
}

# Step 2: Create timeline entries from rule matches
timeline = []
step_num = 1

for match in rule_matches:
    severity = severity_map.get(match.weight, "medium")
    
    timeline.append({
        "step_number": step_num,
        "indicator": match.rule_name,           # Human-readable name
        "evidence": match.evidence[:100],       # Truncate long text
        "severity": severity,
        "explanation": f"Detected {match.category} pattern",
        "rule_id": match.rule_id,
        "source": "rules"                       # Always "rules" for rule engine
    })
    step_num += 1

# Step 3: Add AI-detected indicators (unique only)
if llm_available and llm_result.get("key_indicators"):
    rule_names = [m.rule_name for m in rule_matches]
    
    for indicator in llm_result["key_indicators"][:3]:  # Top 3
        if indicator not in rule_names:  # Don't duplicate
            timeline.append({
                "step_number": step_num,
                "indicator": indicator,
                "evidence": "(AI-detected pattern)",
                "severity": "medium",
                "explanation": "Identified through AI reasoning",
                "rule_id": None,
                "source": "ai"
            })
            step_num += 1
```

### Detection Mode Logic

```python
# Located in: backend/app/main.py, analyze_text() function

# Determine if LLM was used
llm_available = llm_analyzer.is_available()

# Set mode based on LLM availability
detection_mode = "RULES_PLUS_AI" if llm_available else "RULES_ONLY"

# In response:
# - mode: detection_mode
# - ai_score: assessment.llm_score if llm_available else None
# - ai_reasoning: llm_result.get("risk_reasoning") if llm_available else None
# - ai_indicators: llm_result.get("key_indicators") if llm_available else None
# - degraded: not llm_available
```

### Response Field Mapping

```python
# Old field → New field mapping

AnalyzeResponse(
    # Core scores (RENAMED)
    overall_risk_score=assessment.risk_score,      # was: risk_score
    risk_level=assessment.risk_level.upper(),      # NOW UPPERCASE
    rules_score=assessment.rule_score,             # was: rule_score
    ai_score=assessment.llm_score if llm_available else None,  # was: llm_score
    
    # New fields (ADDED)
    mode=detection_mode,                           # NEW
    timeline=timeline,                             # NEW
    ai_indicators=llm_result.get("key_indicators") if llm_available else None,  # NEW
    
    # Existing fields (RENAMED)
    ai_reasoning=llm_result.get("risk_reasoning") if llm_available else None,  # was: llm_reasoning
    
    # Unchanged fields
    detected_indicators=assessment.detected_indicators,
    explanation=assessment.explanation,
    recommended_action=assessment.recommended_action,
    confidence=assessment.confidence,
    rule_matches=[...],
    degraded=not llm_available,
    request_id=request_id,
    processing_time_ms=round(processing_time_ms, 2)
)
```

---

## Rules Engine Integration

### Current Rules Engine Output
The `FraudRulesEngine.evaluate()` method returns:
```python
(
    rule_matches: List[RuleMatch],  # All matched rules
    raw_score: int                   # Sum of weights
)

# RuleMatch structure:
@dataclass
class RuleMatch:
    rule_id: str
    rule_name: str
    category: str
    weight: int
    evidence: str
    full_match: str
```

### Timeline Integration
Timeline consumes `rule_matches` directly:
- `rule_name` → `indicator`
- `evidence` → `evidence` (truncated to 100 chars)
- `weight` → mapped to `severity` via severity_map
- `category` → used in `explanation`
- `rule_id` → passed through
- `source` → hardcoded as "rules"

**No changes needed to rules engine** - Current output is sufficient.

---

## LLM Service Integration

### Current LLM Service Output
The `LLMFraudAnalyzer.analyze()` method returns:
```python
{
    "risk_score_llm": int,           # 0-100 score
    "risk_reasoning": str,           # 1-2 sentence explanation
    "key_indicators": List[str],     # List of detected patterns
    "action_advice": List[str]       # Recommended actions
}
```

### Timeline Integration
Timeline extracts unique AI indicators:
```python
# Only add indicators NOT already detected by rules
rule_names = [m.rule_name for m in rule_matches]

for indicator in llm_result["key_indicators"][:3]:
    if indicator not in rule_names:
        timeline.append({
            "indicator": indicator,
            "source": "ai",
            ...
        })
```

**No changes needed to LLM service** - Current output is sufficient.

---

## Scoring Service Integration

### Current Scoring Service Output
The `ScoringService.assess()` method returns:
```python
RiskAssessment(
    risk_level: str,              # "low", "medium", "high"
    risk_score: int,              # 0-100 final score
    rule_score: int,              # 0-100 normalized
    llm_score: int,               # 0-100 from LLM
    detected_indicators: List[str],
    explanation: str,
    recommended_action: str,
    confidence: str               # "low", "medium", "high"
)
```

### Response Mapping
The endpoint transforms `RiskAssessment` to `AnalyzeResponse`:
- `risk_score` → `overall_risk_score`
- `risk_level` → uppercase → `risk_level`
- `rule_score` → `rules_score`
- `llm_score` → `ai_score`
- Other fields pass through unchanged

**No changes needed to scoring service** - Transformation happens at endpoint layer.

---

## Error Handling

### Graceful Degradation
```python
# LLM unavailable scenario
if not llm_analyzer.is_available():
    # Response will have:
    # - mode = "RULES_ONLY"
    # - ai_score = None
    # - ai_reasoning = None
    # - ai_indicators = None
    # - degraded = True
    # - timeline contains only "rules" sources
```

### Validation
- All fields validated by Pydantic models
- Timeline severity checked: "low" | "medium" | "high"
- Timeline source checked: "rules" | "ai"
- Risk level uppercase: "LOW" | "MEDIUM" | "HIGH"

---

## Testing

### Manual Testing
```bash
# 1. Start backend (if not running)
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 2. Run comprehensive test script
python test_new_api.py
```

### Expected Test Results

**Test Case 1: High Risk - RBI Scam**
- `overall_risk_score`: 85-95
- `risk_level`: "HIGH"
- `mode`: "RULES_PLUS_AI"
- `timeline`: 3-4 items (RBI impersonation, urgency, payment, AI combo)
- `degraded`: False

**Test Case 2: High Risk - Investment Scam**
- `overall_risk_score`: 75-85
- `risk_level`: "HIGH"
- `mode`: "RULES_PLUS_AI"
- `timeline`: 3-4 items (guaranteed returns, urgency, off-platform, AI combo)

**Test Case 3: Medium Risk - Suspicious**
- `overall_risk_score`: 40-55
- `risk_level`: "MEDIUM"
- `timeline`: 2-3 items

**Test Case 4: Low Risk - Legitimate**
- `overall_risk_score`: 5-15
- `risk_level`: "LOW"
- `timeline`: 0-1 items

**Test Case 5: High Risk - Rules Only**
- `overall_risk_score`: 80-90
- `mode`: "RULES_ONLY"
- `ai_score`: None
- `degraded`: True
- `timeline`: 3 items (all source="rules")

---

## Deployment Checklist

- [x] Updated `TimelineRedFlag` model in `models.py`
- [x] Updated `AnalyzeResponse` model in `main.py`
- [x] Added timeline generation logic in `/v1/analyze` endpoint
- [x] Added severity mapping logic
- [x] Added detection mode determination
- [x] Field renaming (risk_score → overall_risk_score, etc.)
- [x] Uppercase risk_level transformation
- [x] Created API_RESPONSE_SCHEMA.md documentation
- [x] Created test_new_api.py test script
- [ ] Run test_new_api.py to validate all test cases
- [ ] Update frontend to consume new API schema
- [ ] Update any API clients (if external)

---

## Backward Compatibility

### Breaking Changes
1. Field renames (risk_score → overall_risk_score, etc.)
2. Case change (risk_level lowercase → uppercase)
3. New required fields (mode, timeline)

### Migration Path
**Option 1:** Version the API
- Keep `/v1/analyze` with old schema
- Create `/v2/analyze` with new schema
- Deprecate v1 after transition period

**Option 2:** Force upgrade
- Update all clients simultaneously
- Backend already implements v2
- Requires frontend update

**Recommendation:** Option 2 (force upgrade) since this is MVP and frontend is under your control.

---

## Performance Considerations

### Timeline Generation
- **Cost:** O(n + m) where n = rule_matches, m = ai_indicators
- **Memory:** Minimal - small list of dicts
- **Processing time:** <1ms additional overhead

### Evidence Truncation
- Truncates evidence to 100 chars to prevent large responses
- Adjust if needed: `match.evidence[:100]` → `match.evidence[:200]`

### AI Indicator Limit
- Limited to top 3 unique AI indicators: `[:3]`
- Prevents timeline from becoming too long
- Adjust if needed

---

## Future Enhancements

### Potential Additions
1. **Timeline Timestamps:** Add detection timestamp per step
2. **Confidence per Step:** Per-indicator confidence scores
3. **Grouping:** Group related indicators (e.g., "Authority Impersonation Bundle")
4. **Weighted Timeline:** Sort by severity instead of detection order
5. **Evidence Highlighting:** Return character positions for UI highlighting

### Example Enhanced Timeline Item
```json
{
  "step_number": 1,
  "indicator": "RBI Impersonation",
  "evidence": "I am from RBI",
  "severity": "high",
  "explanation": "Detected impersonation_authority pattern",
  "rule_id": "rule_rbi_impersonation",
  "source": "rules",
  "confidence": 0.95,               // NEW
  "timestamp": "2025-01-06T10:23:45Z",  // NEW
  "evidence_positions": [            // NEW
    {"start": 7, "end": 15}
  ],
  "related_steps": [2, 3]            // NEW - grouped indicators
}
```

---

## Troubleshooting

### Issue: Timeline is empty for high-risk messages
**Cause:** No rule matches despite high score
**Fix:** Check rules engine output, ensure rule_matches populated

### Issue: AI indicators missing
**Cause:** LLM service not returning key_indicators
**Fix:** Check LLM service response, ensure proper JSON parsing

### Issue: Severity all "medium"
**Cause:** Rule weight not in severity_map
**Fix:** Add weight to severity_map or set default

### Issue: Duplicate indicators in timeline
**Cause:** AI indicators already detected by rules
**Fix:** Already handled - code checks `if indicator not in rule_names`

### Issue: Field name errors
**Cause:** Using old field names (risk_score instead of overall_risk_score)
**Fix:** Update all code to use new field names from schema

---

## Contact & Support

For questions about the new API schema:
1. Review `API_RESPONSE_SCHEMA.md` for complete schema documentation
2. Run `test_new_api.py` for validation
3. Check backend logs for detailed error messages
4. Review this document for implementation details

Last Updated: January 6, 2026
Schema Version: 2.0
