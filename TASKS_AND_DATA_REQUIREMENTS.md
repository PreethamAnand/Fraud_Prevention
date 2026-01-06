# Fraud Prevention System - Complete Task Breakdown & Data Requirements

## 🎯 Project Phases Overview

This document outlines all tasks, data requirements, and GPT extraction prompts needed to build the fraud prevention MVP.

---

## 📋 PHASE 1: DATA SOURCING & EXTRACTION (Weeks 1–2)

### **Task 1: Gather Real Fraud Examples**

**Objective:** Collect 50–200 real scam messages (anonymized, no PII)

**Data Sources:**
- Cyber crime forums (Reddit: r/scams, r/IndiaInvestments)
- Twitter/X hashtags: #scam, #fraudalert, #cybercrime
- News articles (search: "investment scam India 2024/2025")
- Personal contacts (family/friends who received scam messages)
- SEBI advisories: https://www.sebi.gov.in/enforcement/warnings.html
- RBI alerts: https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx
- Cybercrime portal reports
- WhatsApp forwards (common scam warnings)

**Data Structure Required:**
```json
{
  "id": "scam_001",
  "text": "[full message text - anonymized]",
  "channel": "whatsapp|telegram|sms|call|email",
  "claimed_org": "RBI|SEBI|Bank|Investment|Income Tax|Police|Other",
  "actual_scam_type": "Fake KYC|Guaranteed Returns|Impersonation|Fee Before Service|Crypto Scam|Loan Scam|Other",
  "red_flags": ["urgency", "payment_request", "impersonation", "secrecy"],
  "risk_level_ground_truth": "low|medium|high",
  "language": "english|hindi|hinglish|regional",
  "source": "reddit|twitter|news|personal|sebi|rbi|forum",
  "date_collected": "2025-01-05"
}
```

**GPT Extraction Prompt:**
```
I have collected raw scam messages. Extract and structure them into JSON format.

For each message, identify:
1. The communication channel (WhatsApp, SMS, call, email, etc.)
2. The organization being impersonated (if any)
3. The type of scam (fake KYC, guaranteed returns, impersonation, etc.)
4. Red flags present (urgency, secrecy, payment request, authority claim)
5. Risk level: low (suspicious), medium (likely scam), high (definite scam)
6. Language used

Raw messages:
---
[PASTE YOUR MESSAGES HERE - ONE PER LINE OR SEPARATED BY ---]
---

Output format: JSON array with structure above.
Ensure all text is anonymized (replace phone numbers with XXX, names with [NAME], etc.)
```

**Deliverable:** `data/raw_fraud_examples.json` (50–200 entries)

---

### **Task 2: Create Labeling Guidelines for Data Annotation**

**Objective:** Define clear criteria for labeling fraud indicators and risk levels

**Guidelines Document Structure:**

**Risk Level Definitions:**
- **High Risk:** Clear scam with 3+ red flags (impersonation + urgency + payment OR guaranteed returns + pressure + off-platform)
- **Medium Risk:** 2 red flags or 1 strong indicator with supporting evidence
- **Low Risk:** 1 red flag or ambiguous/suspicious language without clear fraud intent

**Indicator Taxonomy:**
1. **Guaranteed Returns** - Any promise of fixed/assured profit
2. **Urgency/Pressure** - Time-bound demands, "act now", "last chance"
3. **Secrecy** - "Don't tell anyone", "keep private", "off-record"
4. **Impersonation** - Claims to be from RBI/SEBI/bank/government
5. **Payment Request** - Asks for money, especially via UPI/gift card/crypto
6. **Off-Platform** - Moves conversation to WhatsApp/Telegram from official channels
7. **Fee-Before-Service** - Pay registration/processing fee before receiving service
8. **Unverifiable Claims** - SEBI reg numbers, fake licenses, impossible returns
9. **Poor Communication** - Grammar errors, urgent tone, unprofessional language
10. **Personal Information Request** - Asks for OTP, PIN, Aadhaar, account details

**GPT Prompt for Guidelines Refinement:**
```
Review these labeling guidelines for fraud detection and suggest improvements:

Current Guidelines:
[PASTE ABOVE GUIDELINES]

Consider:
1. Are the risk level thresholds clear and actionable?
2. Are there missing fraud indicators common in India?
3. Should we add regional language patterns (Hindi, etc.)?
4. How should we handle edge cases (legitimate urgent messages vs. scams)?
5. Should we add severity weights to each indicator?

Output: Improved labeling guidelines with examples for each category.
```

**Deliverable:** `docs/LABELING_GUIDELINES.md`

---

### **Task 3: Extract and Structure Fraud Indicators from Examples**

**Objective:** Identify common patterns, keywords, and phrases from collected scam examples

**Pattern Extraction Sheet Structure:**
```json
{
  "scam_category": "Fake KYC Suspension",
  "description": "Scams claiming user's KYC is suspended/expired and demanding immediate payment",
  "examples": [
    "Your KYC is suspended. Pay 999 to reactivate",
    "Urgent: KYC verification pending. Complete now to avoid account freeze"
  ],
  "common_phrases": ["KYC suspend", "verify immediately", "account freeze", "reactivate now"],
  "common_keywords": ["kyc", "suspend", "freeze", "verify", "reactivate", "urgent"],
  "organizations_impersonated": ["RBI", "Income Tax", "Bank of India", "SBI", "HDFC"],
  "payment_methods": ["UPI", "Gift card", "Bank transfer", "Paytm", "PhonePe"],
  "urgency_indicators": ["within 24 hours", "immediately", "today only", "last chance"],
  "secrecy_indicators": ["don't tell", "keep confidential", "only on WhatsApp"],
  "typical_amounts": ["499", "999", "1500", "5000"],
  "language_variants": {
    "english": ["KYC suspended", "verify now"],
    "hindi": ["केवाईसी रोक दिया", "तुरंत वेरिफाई करें"],
    "hinglish": ["aapka KYC suspend ho gaya", "turant verify karo"]
  },
  "regex_patterns": [
    "\\b(kyc|KYC)\\s+(suspend|block|freeze|expire)\\w*\\b",
    "\\b(verify|complete|update)\\s+(kyc|KYC)\\s+(now|immediately|today)\\b"
  ]
}
```

**GPT Extraction Prompt:**
```
Analyze these scam messages and extract fraud patterns.

Instructions:
1. Group similar messages by scam type
2. For each group, extract:
   - Common phrases (exact or near-exact matches)
   - Keywords (important single words)
   - Organizations mentioned
   - Payment methods requested
   - Urgency language patterns
   - Secrecy/privacy instructions
   - Typical amounts mentioned
3. Create regex patterns to detect each phrase/keyword
4. Include language variants (English, Hindi, Hinglish)

Scam Messages:
---
[PASTE 50-100 LABELED MESSAGES GROUPED BY TYPE]
---

Output: JSON array with pattern extraction for each scam category (structure above)
```

**Deliverable:** `data/fraud_patterns.json` (15–25 scam categories)

---

### **Task 4: Build Rule Validation and Testing Harness**

**Objective:** Create a test dataset with ground truth labels for rule evaluation

**Test Case Structure:**
```json
{
  "test_id": "test_001",
  "category": "unit_test|integration_test|edge_case",
  "input_text": "Hi, I am calling from RBI. Your account will be frozen in 1 hour. Pay 999 via UPI to 9876543210 immediately. Don't inform your bank about this.",
  "context": {
    "channel": "call",
    "claimed_org": "RBI",
    "language": "english"
  },
  "expected_output": {
    "risk_band": "high",
    "risk_score_range": [80, 100],
    "expected_factors": ["impersonation", "urgency", "payment_request", "secrecy"],
    "should_match_rules": [
      "impersonation_rbi",
      "urgency_time_pressure",
      "payment_upi",
      "secrecy_dont_inform"
    ]
  },
  "human_reasoning": "Clear impersonation (RBI doesn't call individuals), extreme urgency (1 hour), payment via UPI to personal number, instruction to hide from bank = definite scam",
  "notes": "Classic authority impersonation scam"
}
```

**Test Dataset Breakdown:**
- **Unit Tests (50 cases):** Test individual rules in isolation
- **Integration Tests (30 cases):** Test multiple rules firing together
- **Edge Cases (20 cases):** Legitimate urgent messages, borderline cases
- **False Positive Tests (10 cases):** Messages that should NOT trigger high risk
- **Multilingual Tests (10 cases):** Hindi/Hinglish variants

**GPT Generation Prompt:**
```
Create a comprehensive test dataset for fraud detection rules.

For each test case, provide:
1. Input message (realistic scam or legitimate message)
2. Expected risk level (low/medium/high)
3. Expected fraud indicators that should trigger
4. Expected score range
5. Human reasoning for the classification
6. Specific rules that should match

Include these categories:
- 10 High-risk scams (obvious fraud, 3+ indicators)
- 10 Medium-risk cases (2 indicators or suspicious)
- 10 Low-risk cases (1 indicator or ambiguous)
- 10 False positives (legitimate urgent messages that look suspicious)
- 10 Edge cases (borderline, needs human judgment)

Output: JSON array with test case structure above (50 total cases)
```

**Deliverable:** `tests/data/test_cases.json` (100+ test cases)

---

## 📋 PHASE 2: RULE ENGINEERING (Weeks 2–3)

### **Task 5: Build Regex Patterns & Keyword Lists**

**Objective:** Convert identified fraud patterns into machine-readable rules

**Rule Configuration Structure:**
```yaml
rules:
  - id: guarantee_returns_001
    name: "Guaranteed Returns Detection"
    description: "Detects promises of guaranteed/assured profits"
    enabled: true
    weight: 30
    category: "investment_scam"
    pattern_type: "regex"
    pattern: "\\b(guarantee(d)?|assured|no[-\\s]?risk|\\d+%\\s*(daily|weekly|monthly)\\s*(return|profit))\\b"
    case_sensitive: false
    language: "english"
    examples:
      positive:
        - "guaranteed 10% returns"
        - "assured profit"
        - "no risk investment"
        - "15% daily returns"
      negative:
        - "we cannot guarantee delivery"
        - "no guarantee on third-party products"
    confidence: "high"
    
  - id: urgency_time_001
    name: "Time Pressure Detection"
    description: "Detects urgency and time-bound pressure tactics"
    enabled: true
    weight: 20
    category: "pressure_tactic"
    pattern_type: "regex"
    pattern: "\\b(urgent|immediately|act\\s+now|within\\s+\\d+\\s+(minute|hour|min|hr)s?|last\\s+chance|today\\s+only)\\b"
    case_sensitive: false
    language: "english"
    examples:
      positive:
        - "act now within 10 minutes"
        - "urgent action required"
        - "last chance today"
      negative:
        - "your urgent care appointment"
        - "immediate family member"
```

**GPT Pattern Generation Prompt:**
```
Create regex patterns and keyword lists for fraud detection.

For each fraud indicator category, generate:
1. Regex pattern that matches fraud language
2. At least 5 positive examples (should match)
3. At least 3 negative examples (should NOT match)
4. Suggested weight (1-50 based on severity)
5. Notes on edge cases

Indicator categories to cover:
- Guaranteed returns (investment scams)
- Urgency/time pressure
- Secrecy requests
- Authority impersonation (RBI, SEBI, banks)
- Payment requests (UPI, gift cards, crypto)
- Off-platform communication
- Fee-before-service
- Account suspension/KYC threats
- OTP/PIN/password requests
- Unverifiable registration numbers

For each category:
- Create English patterns
- Suggest Hindi/Hinglish variants
- Consider common misspellings and variations

Output: YAML file with all rules (20-30 rules total)
```

**Deliverable:** `config/rules.yaml` (20-30 comprehensive rules)

---

### **Task 6: Implement Rules Engine in Backend**

**Objective:** Code the rule evaluation logic in Python

**Implementation Tasks:**
1. ✅ Load rules from `config/rules.yaml`
2. ✅ Compile regex patterns for performance
3. ✅ Implement text preprocessing (lowercase, normalize whitespace)
4. ✅ Create rule matcher that extracts evidence spans
5. ✅ Handle multilingual text (language detection)
6. ✅ Return matched rules with evidence and weights

**File to Create:** `backend/app/services/rules_engine.py`

**Key Functions:**
```python
def load_rules(config_path: str) -> List[Rule]
def preprocess_text(text: str) -> str
def detect_language(text: str) -> str
def match_rule(text: str, rule: Rule) -> Optional[RuleMatch]
def evaluate_all_rules(text: str, rules: List[Rule]) -> List[RuleMatch]
def calculate_rule_score(matches: List[RuleMatch]) -> int
```

**No GPT needed** - this is pure implementation based on existing rules.

**Deliverable:** Working rules engine with unit tests

---

### **Task 7: Build Scoring Aggregation Logic**

**Objective:** Combine rule scores and LLM scores into final risk assessment

**Scoring Configuration:**
```json
{
  "scoring_config": {
    "version": "1.0",
    "weights": {
      "rules_engine": 0.6,
      "llm_reasoning": 0.4
    },
    "thresholds": {
      "low_max": 29,
      "medium_min": 30,
      "medium_max": 59,
      "high_min": 60
    },
    "modifiers": {
      "verified_organization": -15,
      "official_domain_match": -10,
      "transparent_documentation": -10
    },
    "rule_weights": {
      "guarantee_returns": 30,
      "urgency_time": 20,
      "secrecy": 25,
      "impersonation": 25,
      "payment_request": 30,
      "off_platform": 20,
      "fee_before_service": 20,
      "high_return_scheme": 15,
      "suspicious_links": 10,
      "otp_request": 35
    },
    "calibration": {
      "max_raw_score": 200,
      "normalized_scale": 100,
      "saturation_point": 150
    }
  }
}
```

**Scoring Formula:**
```
Raw Rule Score = Σ(matched_rule.weight)
Normalized Rule Score = min(100, (Raw Rule Score / saturation_point) * 100)
Final Score = (Rule Score * 0.6) + (LLM Score * 0.4)
Risk Band = "low" if Score < 30, "medium" if 30-59, "high" if ≥60
```

**Implementation:** `backend/app/services/scoring_service.py`

**No GPT needed** - mathematical aggregation logic.

**Deliverable:** `config/scoring.json` + scoring service implementation

---

### **Task 8: Integrate LLM API (OpenAI/Anthropic)**

**Objective:** Connect to LLM for advanced reasoning and classification

**Few-Shot Example Structure:**
```json
{
  "few_shot_examples": [
    {
      "role": "user",
      "content": "Analyze this message for fraud:\n\n'Hi, I am calling from RBI. Your KYC is suspended. Pay 999 to reactivate within 1 hour. Keep this confidential.'"
    },
    {
      "role": "assistant",
      "content": "{\"risk_score_llm\": 95, \"risk_reasoning\": \"Multiple high-risk indicators: RBI impersonation (RBI doesn't call individuals about KYC), immediate payment demand, time pressure (1 hour), instruction to keep confidential (hiding from legitimate channels), payment to personal account. This is a classic authority impersonation scam.\", \"key_indicators\": [\"impersonation\", \"payment_request\", \"urgency\", \"secrecy\"], \"action_advice\": [\"Do not pay any amount\", \"Contact your bank via official helpline\", \"Report to cybercrime.gov.in\", \"Block the caller number\"]}"
    }
  ]
}
```

**GPT Prompt for Few-Shot Creation:**
```
Create 8-10 few-shot examples for training an LLM fraud classifier.

Each example should demonstrate:
1. Clear reasoning about WHY the message is/isn't a scam
2. Risk score (0-100) with justification
3. Key indicators identified
4. Actionable advice for the user

Include variety:
- 4 high-risk scams (score 80-100)
- 2 medium-risk suspicious messages (score 40-70)
- 2 low-risk legitimate messages (score 0-30)
- 2 edge cases requiring nuanced judgment

For each, show how the AI should:
- Identify fraud patterns
- Explain reasoning in 1-2 sentences
- Extract key indicators
- Generate user-friendly advice

Output: JSON array with few-shot examples in message format (user + assistant pairs)
```

**LLM Prompt Template:**
```python
SYSTEM_PROMPT = """You are a fraud detection expert specializing in Indian financial scams.
Analyze messages for investment scams, impersonation, KYC frauds, and other financial threats.

Guidelines:
- Focus on patterns: guaranteed returns, urgency, secrecy, impersonation, payment requests
- Consider Indian context: RBI, SEBI, UPI, Aadhaar, PAN, etc.
- Explain your reasoning clearly
- Provide actionable advice
- Output strict JSON format

Output JSON schema:
{
  "risk_score_llm": <0-100>,
  "risk_reasoning": "<1-2 sentence explanation>",
  "key_indicators": ["<list of indicators>"],
  "action_advice": ["<actionable steps>"]
}"""

USER_PROMPT = """Analyze this message for fraud:

Message: "{text}"

Context:
- Channel: {channel}
- Claimed Organization: {claimed_org}
- Rule Engine Findings: {rule_summary}

Provide fraud assessment in JSON format."""
```

**Implementation:** `backend/app/services/llm_service.py`

**Deliverable:** LLM integration with fallback to rules-only mode

---

## 📋 PHASE 3: EVALUATION & TESTING (Week 3–4)

### **Task 9: Create Evaluation Dataset and Metrics**

**Objective:** Measure system accuracy, precision, recall, and performance

**Evaluation Dataset:**
- **Size:** 100+ labeled test cases
- **Stratification:**
  - 40% High-risk scams
  - 30% Medium-risk suspicious
  - 20% Low-risk legitimate
  - 10% Edge cases
- **Diversity:** Multiple scam types, languages, channels

**Metrics to Track:**
```json
{
  "model": "rules_only|llm_only|combined",
  "dataset": "test_set_v1",
  "total_cases": 100,
  "confusion_matrix": {
    "true_positive": 38,
    "false_positive": 2,
    "true_negative": 55,
    "false_negative": 5
  },
  "metrics": {
    "accuracy": 0.93,
    "precision": 0.95,
    "recall": 0.88,
    "f1_score": 0.915,
    "specificity": 0.965
  },
  "performance": {
    "avg_latency_ms": 450,
    "p95_latency_ms": 850,
    "p99_latency_ms": 1200
  },
  "by_risk_band": {
    "high": {"precision": 0.97, "recall": 0.92},
    "medium": {"precision": 0.85, "recall": 0.78},
    "low": {"precision": 0.96, "recall": 0.95}
  }
}
```

**GPT Analysis Prompt:**
```
Analyze these fraud detection evaluation results and provide recommendations:

Results:
[PASTE METRICS JSON]

Answer:
1. Which approach performs best (rules, LLM, or combined)?
2. Where are the false positives coming from? (Which cases are incorrectly flagged?)
3. Where are the false negatives? (Which scams are we missing?)
4. Should we adjust thresholds (30/60 cutoffs for low/medium/high)?
5. Which rules have low precision and should be refined?
6. Are there new patterns we should add?
7. Is latency acceptable (<1.5s p95)?

Provide:
- Summary of strengths and weaknesses
- 5 specific actionable improvements
- Suggested rule/weight adjustments
- New patterns to add
```

**Deliverable:** `tests/evaluation_report.json` + `tests/recommendations.md`

---

## 📋 PHASE 4: FRONTEND & DEPLOYMENT (Week 4+)

### **Task 10: Build React/Frontend UI**

**Objective:** Create user-friendly web interface for fraud detection

**Key Pages/Components:**
1. **Home/Input Page:**
   - Text area to paste message
   - Context inputs (channel, organization)
   - Consent checkbox
   - "Analyze" button

2. **Results Page:**
   - Risk badge (High/Medium/Low with color coding)
   - Risk score (numeric with explanation)
   - Factors card (list of indicators with evidence)
   - Advice card (actionable steps)
   - "Re-check" and "Report Scam" buttons

3. **About Page:**
   - How it works
   - Examples of scams
   - Privacy policy
   - Disclaimer

**Tech Stack:**
- React 18+ or Next.js 14+
- Tailwind CSS for styling
- Axios/fetch for API calls
- React Query for state management
- Recharts for visualization (optional)

**No GPT needed** - standard React development

**Deliverable:** Working frontend at `frontend/` directory

---

### **Task 11: Deploy Backend to Cloud (Optional MVP)**

**Objective:** Host API on cloud infrastructure

**Deployment Options:**
1. **Fly.io** - Simple Docker deployment, free tier
2. **Railway** - GitHub integration, auto-deploy
3. **AWS ECS/Fargate** - Production-grade
4. **Azure Container Apps** - Enterprise option
5. **Google Cloud Run** - Serverless containers

**Deployment Checklist:**
- ✅ Dockerize FastAPI app
- ✅ Set environment variables
- ✅ Configure CORS for frontend domain
- ✅ Add rate limiting
- ✅ Set up logging (optional: Sentry)
- ✅ Configure SSL/HTTPS
- ✅ Test API endpoints

**No GPT needed** - standard DevOps

**Deliverable:** Live API endpoint + deployment docs

---

## 📊 DATA REQUIREMENTS SUMMARY

| Data Type | Quantity | Source | Format | Priority |
|-----------|----------|--------|--------|----------|
| **Raw scam messages** | 50–200 | Reddit, Twitter, news, personal | Plain text + metadata | 🔴 High |
| **Labeled test cases** | 100+ | Manual labeling | JSON with ground truth | 🔴 High |
| **Fraud patterns** | 20–30 categories | Extracted from examples | JSON pattern sheets | 🔴 High |
| **Regex rules** | 20–30 rules | Derived from patterns | YAML config | 🟡 Medium |
| **Few-shot LLM examples** | 8–10 | Hand-curated | JSON messages | 🟡 Medium |
| **User advice templates** | 20–30 | Written content | JSON (EN + Hindi) | 🟡 Medium |
| **Official resources** | Links + facts | SEBI, RBI, cybercrime.gov.in | Markdown | 🟢 Low |
| **Edge case tests** | 20–30 | Synthetic generation | JSON test cases | 🟢 Low |

---

## 🚀 QUICK START WORKFLOW

### **Week 1: Data Collection**
1. ✅ Spend 2-3 hours collecting scam messages from Reddit/Twitter
2. ✅ Use GPT to structure them into JSON (Task 1 prompt)
3. ✅ Manually verify 10% of GPT output for accuracy
4. ✅ Save to `data/raw_fraud_examples.json`

### **Week 2: Pattern Extraction**
1. ✅ Use GPT to extract patterns from collected data (Task 3 prompt)
2. ✅ Use GPT to generate regex rules (Task 5 prompt)
3. ✅ Manually review and refine rules
4. ✅ Save to `config/rules.yaml`

### **Week 3: Implementation**
1. ✅ Implement rules engine (coding task, no GPT)
2. ✅ Integrate LLM API with few-shot examples (Task 8 prompt)
3. ✅ Build scoring aggregation
4. ✅ Test on evaluation dataset

### **Week 4: Evaluation & Polish**
1. ✅ Run evaluation metrics
2. ✅ Use GPT to analyze results (Task 9 prompt)
3. ✅ Refine rules based on recommendations
4. ✅ Deploy MVP and test end-to-end

---

## 📝 NEXT IMMEDIATE STEPS

**RIGHT NOW - Do This First:**

1. **Create a simple CSV** to collect your first 20 scam messages:
   ```csv
   id,text,channel,claimed_org,scam_type,risk
   scam_001,"Your KYC suspended. Pay 999 now",whatsapp,RBI,fake_kyc,high
   scam_002,"Guaranteed 15% daily returns...",telegram,Investment,guaranteed_returns,high
   ...
   ```

2. **Open ChatGPT/Claude** and use this prompt:
   ```
   Convert this CSV of scam messages into structured JSON.
   For each message, extract fraud indicators and patterns.
   
   [PASTE YOUR CSV]
   
   Output: JSON array with full structure including red_flags, patterns detected, etc.
   ```

3. **Save the output** to `data/raw_fraud_examples.json`

4. **Share it with me** - I'll validate and help build the next phase

---

## ❓ SUPPORT & QUESTIONS

If you get stuck on any task:
1. Refer to the specific GPT prompt template
2. Start small (10-20 examples) before scaling
3. Validate GPT outputs manually - don't trust blindly
4. Ask me to review extracted patterns before implementation

**Ready to start? Begin with Task 1: Collect your first 20 scam messages! 🚀**
