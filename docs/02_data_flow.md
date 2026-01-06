# Data Flow Diagram

## End-to-End Flow

```
┌────────────┐
│   USER     │
│  Pastes    │
│   Text     │
└─────┬──────┘
      │
      ▼
┌─────────────────────────────────────────────┐
│  1. CLIENT PREPROCESSING                    │
│  • User pastes chat/call text               │
│  • Optional: Client-side PII redaction      │
│  • User clicks "Analyze" with consent ✓     │
│  • Payload: { text, context, consent }      │
└─────┬───────────────────────────────────────┘
      │ POST /v1/analyze
      ▼
┌─────────────────────────────────────────────┐
│  2. API GATEWAY                             │
│  • Validate request schema                  │
│  • Check consent flag (reject if false)     │
│  • Rate limit check                         │
│  • Input size limit (10KB max)              │
└─────┬───────────────────────────────────────┘
      │ Forward to Analysis Service
      ▼
┌─────────────────────────────────────────────┐
│  3. PREPROCESSING                           │
│  • Language detection (langdetect)          │
│  • Text normalization (lowercase, trim)     │
│  • Tokenization (word boundaries)           │
│  • Extract metadata (word count, patterns)  │
└─────┬───────────────────────────────────────┘
      │
      ├──────────────────┬──────────────────┐
      ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  4a. RULES   │  │  4b. LLM     │  │  4c. CONTEXT │
│  ENGINE      │  │  REASONING   │  │  ENRICHMENT  │
│              │  │              │  │              │
│ • Run regex  │  │ • Build      │  │ • Parse      │
│   patterns   │  │   prompt     │  │   context    │
│ • Extract    │  │ • Send to    │  │   fields     │
│   indicators │  │   LLM API    │  │ • Registry   │
│ • Assign     │  │ • Parse JSON │  │   lookup     │
│   weights    │  │   response   │  │   (optional) │
│ • Collect    │  │ • Extract    │  │              │
│   evidence   │  │   reasoning  │  │              │
│              │  │ • Fallback   │  │              │
│ Output:      │  │   if error   │  │              │
│ rule_hits[]  │  │              │  │              │
│ rule_score   │  │ Output:      │  │              │
│              │  │ llm_score    │  │              │
│              │  │ llm_reasoning│  │              │
└──────┬───────┘  └──────┬───────┘  └──────┬───────┘
       │                 │                 │
       └────────┬────────┴─────────────────┘
                │
                ▼
┌─────────────────────────────────────────────┐
│  5. SCORING ENGINE                          │
│  • Combine rule_score & llm_score           │
│    final = (rule_score × 0.6) +             │
│            (llm_score × 0.4)                │
│  • Apply context modifiers                  │
│    (e.g., verified registry: -15)           │
│  • Map to risk band:                        │
│    0-29: Low, 30-59: Medium, 60+: High      │
│  • Select top 3-5 factors by weight         │
│  • Generate explanation summary             │
└─────┬───────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────┐
│  6. ADVICE GENERATION                       │
│  • Load template for risk band & locale     │
│  • Inject context-specific advice           │
│    (e.g., "Contact <bank> via official...")│
│  • Add action checklist                     │
│  • Append disclaimers                       │
└─────┬───────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────┐
│  7. RESPONSE ASSEMBLY                       │
│  • Build JSON response:                     │
│    { risk_band, risk_score, factors,        │
│      llm, advice, disclaimer, meta }        │
│  • Add latency metrics                      │
│  • Mark degraded flag if applicable         │
└─────┬───────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────┐
│  8. OPTIONAL AUDIT LOG                      │
│  • If consent=true & store_result=true:     │
│    - Redact PII from text                   │
│    - Store: indicators, score, timestamp    │
│    - Do NOT store original text             │
│  • Else: Discard all data                   │
└─────┬───────────────────────────────────────┘
      │ Response JSON
      ▼
┌─────────────────────────────────────────────┐
│  9. CLIENT DISPLAY                          │
│  • Render risk badge (color-coded)          │
│  • Highlight evidence spans in text         │
│  • Show top factors with explanations       │
│  • Display action checklist                 │
│  • Offer "Report Scam" button               │
└─────────────────────────────────────────────┘
      │
      ▼
┌─────────────┐
│    USER     │
│  Informed   │
│  Decision   │
└─────────────┘
```

## Detailed Step Breakdown

### Step 1: Client Preprocessing
**Input**: User-pasted text (chat log, call summary)  
**Actions**:
- User explicitly consents via checkbox
- Optional client-side PII masking (phone numbers, PAN, Aadhaar)
- Context fields filled (channel, claimed_org, locale)

**Output**: 
```json
{
  "text": "Hi, I am calling from SEBI...",
  "context": {
    "locale": "IN",
    "channel": "phone",
    "claimed_org": "SEBI"
  },
  "options": {
    "consent": true,
    "store_result": false
  }
}
```

### Step 2: API Gateway Validation
**Input**: HTTP POST request  
**Actions**:
- Schema validation (required fields present)
- Consent flag must be `true`
- Rate limit: 100 requests/day per IP (free tier)
- Text length ≤ 10KB
- Reject if validation fails (400/429 errors)

**Output**: Validated request forwarded to analysis service

### Step 3: Preprocessing
**Input**: Raw text string  
**Actions**:
- Detect language (`en`, `hi`, etc.)
- Normalize: lowercase, trim whitespace, remove excessive punctuation
- Tokenize into words/sentences
- Extract metadata: word count, sentence count, URL count

**Output**: 
```python
{
  "normalized_text": "hi i am calling from sebi...",
  "tokens": ["hi", "i", "am", "calling", ...],
  "metadata": {
    "language": "en",
    "word_count": 42,
    "url_count": 1
  }
}
```

### Step 4a: Rules Engine
**Input**: Normalized text + tokens  
**Actions**:
- Execute regex patterns from `rules.yaml`
- For each match: extract span, label, weight
- Accumulate rule hits and calculate subtotal

**Example Rule Hit**:
```python
{
  "label": "urgency",
  "pattern": "within 10 minutes",
  "weight": 20,
  "evidence_span": "Pay within 10 minutes",
  "start_idx": 52,
  "end_idx": 73
}
```

**Output**: 
```python
{
  "rule_hits": [
    {"label": "urgency", "weight": 20, ...},
    {"label": "impersonation", "weight": 25, ...}
  ],
  "rule_score": 75
}
```

### Step 4b: LLM Reasoning
**Input**: Text + rule evidence summary  
**Actions**:
- Build structured prompt with fraud indicators glossary
- Call LLM API with JSON function schema
- Parse response; retry if malformed
- Fallback to rules-only if API fails

**Prompt Structure**:
```
System: You are a fraud detection assistant. Analyze for scam indicators.
User: Text: "..."
      Evidence: urgency, impersonation detected
      Task: Classify risk (0-100) and explain reasoning.
```

**Output**: 
```python
{
  "llm_score": 85,
  "llm_reasoning": "Authority impersonation + urgency + payment request match known scam patterns.",
  "key_indicators": ["impersonation", "urgency", "payment_request"]
}
```

### Step 4c: Context Enrichment (Optional)
**Input**: Claimed org, registration ID  
**Actions**:
- If `claimed_org` present: check domain/signature
- If `provided_reg_id` present: validate via SEBI/RBI API (future)
- Apply negative weight for verified entities

**Output**: Modifier adjustments (e.g., `-15` for verified)

### Step 5: Scoring Engine
**Input**: Rule score, LLM score, modifiers  
**Formula**:
```
final_score = (rule_score × 0.6) + (llm_score × 0.4) + modifiers
risk_band = 
  if final_score < 30: "low"
  elif final_score < 60: "medium"
  else: "high"
```

**Output**: 
```python
{
  "risk_score": 79,
  "risk_band": "high",
  "top_factors": [
    {"label": "impersonation", "weight": 25, "evidence": "from SEBI"},
    {"label": "urgency", "weight": 20, "evidence": "within 10 minutes"}
  ]
}
```

### Step 6: Advice Generation
**Input**: Risk band, context, locale  
**Actions**:
- Load template from `advice.en-IN.json`
- Inject variables (bank name, official contact)
- Add action items specific to risk level

**Output**:
```python
{
  "advice": [
    "Do not pay or share personal information.",
    "SEBI never calls individuals for payments.",
    "Verify at official SEBI portal: sebi.gov.in",
    "Report to cybercrime.gov.in"
  ]
}
```

### Step 7: Response Assembly
**Input**: All analysis outputs  
**Output**: Complete API response JSON (see API contract in docs)

### Step 8: Optional Audit Log
**Input**: User consent + store flag  
**Actions**:
- If both true: redact and store anonymized metadata
- If false: discard all data post-response
- Never store original text

**Stored Record** (example):
```json
{
  "id": "uuid",
  "timestamp": "2025-12-30T10:23:45Z",
  "risk_band": "high",
  "indicators": ["impersonation", "urgency"],
  "locale": "IN",
  "channel": "phone"
}
```

### Step 9: Client Display
**Input**: API response JSON  
**Actions**:
- Render risk badge with color (red=high, yellow=medium, green=low)
- Highlight evidence spans in original text
- Display advice as checklist
- Provide "Copy Advice" and "Report" buttons

## Latency Budget

| Step | Target Latency | Notes |
|------|---------------|-------|
| 1. Client preprocessing | < 10ms | Client-side |
| 2. API Gateway | < 50ms | Validation + routing |
| 3. Preprocessing | < 100ms | Tokenization |
| 4a. Rules Engine | < 200ms | Regex matching |
| 4b. LLM Reasoning | < 1000ms | API call (dominant) |
| 4c. Context Enrichment | < 150ms | Optional registry check |
| 5. Scoring | < 50ms | Math operations |
| 6. Advice Generation | < 50ms | Template rendering |
| 7. Response Assembly | < 10ms | JSON serialization |
| **Total (p95)** | **< 1500ms** | With LLM caching |

## Error Handling Flow

```
Error at any step → Log error → Return degraded response
                         ↓
                  If LLM fails → Use rules-only mode
                         ↓
                  Set "degraded": true flag
                         ↓
                  Return partial result with disclaimer
```

## Data Privacy Flow

```
User Text → [Consent Check] → Analysis → [Store Check] → Response
                ↓ NO                          ↓ NO
            Reject 400                     Discard All Data
```

**Key Principle**: No data leaves user device without explicit consent; no data persists without explicit storage consent.
