# API v2.0 Update - Quick Summary

## ✅ Changes Completed

### 1. Updated Response Schema
**File:** `backend/app/models.py`
- Added `TimelineRedFlag` model for step-by-step red flag display

**File:** `backend/app/main.py`
- Updated `AnalyzeResponse` with:
  - `overall_risk_score` (renamed from risk_score)
  - `rules_score` (renamed from rule_score)
  - `ai_score` (renamed from llm_score, nullable)
  - `mode` ("RULES_ONLY" | "RULES_PLUS_AI")
  - `timeline` (ordered list of red flags)
  - `ai_reasoning` (renamed from llm_reasoning)
  - `ai_indicators` (new field)
  - `risk_level` now uppercase ("LOW", "MEDIUM", "HIGH")

### 2. Timeline Generation
**Location:** `backend/app/main.py`, `/v1/analyze` endpoint

**Logic:**
- Step 1: Add all rule matches with severity mapping
- Step 2: Add unique AI-detected indicators (not in rules)
- Step 3: Order by step_number (sequential detection)

**Severity Mapping:**
```python
{
    35: "high",   # OTP/PIN requests
    30: "high",   # Guaranteed returns, Payment requests
    25: "high",   # Impersonation, KYC threats, Secrecy
    20: "medium", # Urgency, Fees, Off-platform
    15: "medium"  # Cryptocurrency
}
```

### 3. Detection Mode
- **RULES_PLUS_AI:** LLM available and returned score
- **RULES_ONLY:** LLM unavailable (degraded mode)

### 4. Documentation Created
- ✅ `API_RESPONSE_SCHEMA.md` - Complete schema with examples
- ✅ `IMPLEMENTATION_NOTES.md` - Technical implementation details
- ✅ `test_new_api.py` - Comprehensive test script

---

## 🚀 Next Steps

### 1. Test the Updated API

**Option A: Use Test Script (Recommended)**
```bash
# In backend terminal (or new terminal)
cd backend
python test_new_api.py
```

**Option B: Manual Test with curl**
```bash
curl -X POST http://localhost:8000/v1/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "I am from RBI. Your account is suspended. Pay Rs 999 via UPI within 10 minutes.",
    "options": {
      "consent": true,
      "enable_llm": true
    }
  }' | jq '.'
```

**Expected Response:**
```json
{
  "overall_risk_score": 88,
  "risk_level": "HIGH",
  "rules_score": 85,
  "ai_score": 92,
  "mode": "RULES_PLUS_AI",
  "timeline": [
    {
      "step_number": 1,
      "indicator": "RBI/Government Impersonation",
      "evidence": "I am from RBI. Your account is suspended",
      "severity": "high",
      "explanation": "Detected impersonation_authority pattern",
      "rule_id": "rule_rbi_impersonation",
      "source": "rules"
    },
    ...
  ],
  "detected_indicators": [...],
  "ai_reasoning": "Classic authority impersonation...",
  "degraded": false,
  ...
}
```

### 2. Restart Backend (If Auto-Reload Failed)

If test shows old schema (missing timeline, mode, etc.):
```bash
# Press Ctrl+C in backend terminal
# Then restart:
cd backend
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Update Frontend (Streamlit UI)

**File to Update:** `frontend/streamlit_app.py`

**Changes Needed:**
```python
# Update API response handling
response_data = response.json()

# New field names (UPDATED)
overall_score = response_data["overall_risk_score"]  # was: risk_score
risk_level = response_data["risk_level"]             # now uppercase
rules_score = response_data["rules_score"]           # was: rule_score
ai_score = response_data.get("ai_score")             # was: llm_score
mode = response_data["mode"]                         # NEW
timeline = response_data["timeline"]                 # NEW

# Display mode
st.info(f"🤖 Mode: {mode}")

# Display scores
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Overall Risk", f"{overall_score}%")
with col2:
    st.metric("Rules Score", f"{rules_score}%")
with col3:
    if ai_score is not None:
        st.metric("AI Score", f"{ai_score}%")
    else:
        st.metric("AI Score", "N/A")

# Display timeline
st.subheader("🚩 Timeline of Red Flags")
for item in timeline:
    severity_color = {
        "high": "🔴",
        "medium": "🟡",
        "low": "🟢"
    }
    source_icon = {
        "rules": "📏",
        "ai": "🤖"
    }
    
    st.write(f"{item['step_number']}. {severity_color[item['severity']]} **{item['indicator']}**")
    st.caption(f"   Evidence: \"{item['evidence']}\"")
    st.caption(f"   {source_icon[item['source']]} Source: {item['source']}")
```

---

## 📋 Test Checklist

- [ ] Backend auto-reloaded with new code
- [ ] Run `test_new_api.py` - all 5 test cases pass
- [ ] Test Case 1: High Risk RBI Scam shows timeline with 3-4 steps
- [ ] Test Case 2: High Risk Investment shows mode="RULES_PLUS_AI"
- [ ] Test Case 3: Medium Risk shows mixed severity levels
- [ ] Test Case 4: Low Risk shows empty/minimal timeline
- [ ] Test Case 5: Rules Only mode shows ai_score=null, degraded=true
- [ ] Verify timeline ordered by step_number
- [ ] Verify risk_level is uppercase ("HIGH", "MEDIUM", "LOW")
- [ ] Update frontend to consume new schema
- [ ] Test frontend displays timeline correctly

---

## 🔧 Troubleshooting

### Backend Not Reloading
**Symptom:** Test still returns old field names (risk_score instead of overall_risk_score)

**Fix:**
```bash
# Restart backend manually
Ctrl+C in backend terminal
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Pydantic Validation Errors
**Symptom:** 500 error with Pydantic validation message

**Cause:** Missing required field in response
**Fix:** Check IMPLEMENTATION_NOTES.md, ensure all required fields populated

### Timeline Empty for High Risk
**Symptom:** timeline=[] but risk_level="HIGH"

**Cause:** rule_matches not being passed correctly
**Fix:** Check rules_engine.evaluate() returns matches

### AI Score Always Null
**Symptom:** ai_score=null even when OpenAI configured

**Cause:** LLM service failing silently
**Check:** Backend logs for LLM errors, verify API key in .env

---

## 📚 Documentation Files

1. **API_RESPONSE_SCHEMA.md** - Full API schema documentation
   - Complete JSON schema
   - UI mapping guide
   - Example responses
   - Backward compatibility notes

2. **IMPLEMENTATION_NOTES.md** - Technical implementation
   - Timeline generation algorithm
   - Detection mode logic
   - Rules/LLM integration
   - Testing guide
   - Troubleshooting

3. **test_new_api.py** - Automated test script
   - 5 comprehensive test cases
   - Schema validation
   - Timeline validation
   - Formatted output display

---

## 🎯 Success Criteria

✅ Backend compiles without errors
✅ `/v1/analyze` endpoint returns new schema
✅ Timeline populated with step-by-step red flags
✅ Mode correctly shows RULES_ONLY or RULES_PLUS_AI
✅ Rules score and AI score separate
✅ Risk level uppercase
✅ All 5 test cases pass
✅ Frontend updated to display timeline
✅ UI shows mode indicator
✅ Graceful degradation when LLM unavailable

---

## 💡 Key Improvements

1. **Timeline Visualization:** Step-by-step fraud indicators make detection transparent
2. **Mode Indicator:** Users know if AI is active or rules-only
3. **Separate Scores:** See contribution of rules vs AI separately
4. **Source Attribution:** Each indicator tagged as "rules" or "ai"
5. **Severity Levels:** Visual priority (high/medium/low)
6. **Graceful Degradation:** System works even when LLM unavailable

---

## 🔗 Related Files

- `backend/app/main.py` - Main API endpoint (updated)
- `backend/app/models.py` - Response models (updated)
- `backend/app/services/scoring_service.py` - Scoring logic (unchanged)
- `backend/app/services/rules_engine.py` - Rules engine (unchanged)
- `backend/app/services/llm_service.py` - LLM service (unchanged)
- `frontend/streamlit_app.py` - Web UI (needs update)

---

**Status:** ✅ Backend updated, ready for testing
**Next Action:** Run `test_new_api.py` to validate new schema
**Version:** API v2.0
**Date:** January 6, 2026
