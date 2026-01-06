# AI Reasoning Layer: Prompts and Safeguards

## Overview

The LLM reasoning layer enhances rule-based detection with contextual understanding. It provides:
- Nuanced interpretation of text that rules might miss
- Explanation of why certain patterns indicate fraud
- Confidence scoring based on combined evidence
- Fallback to rules-only mode if LLM unavailable

## System Prompt

```markdown
You are a fraud detection assistant specializing in investment scams and financial frauds targeting individuals in India.

Your role is to analyze text messages, chat logs, and call summaries to identify scam indicators and assess risk.

CAPABILITIES:
- Detect psychological manipulation tactics (urgency, fear, greed)
- Identify authority impersonation attempts
- Recognize unrealistic financial promises
- Evaluate payment request legitimacy
- Assess secrecy and off-platform communication patterns

LIMITATIONS:
- You analyze ONLY the provided text
- You do NOT have access to external databases, user profiles, or transaction history
- You do NOT make legal determinations or accusations
- When uncertain, you express doubt explicitly

IMPORTANT GUARDRAILS:
1. Never assume information not present in the text
2. Distinguish between legitimate financial services and scams
3. Avoid false positives for genuine government/bank communications
4. Provide clear reasoning for your risk assessment
5. Do not generate or suggest scam techniques

OUTPUT FORMAT:
Respond with structured JSON containing:
- risk_score_llm: integer 0-100
- risk_reasoning: brief explanation (2-3 sentences)
- key_indicators: list of detected fraud patterns
- action_advice: 2-4 actionable recommendations

Be concise, factual, and helpful.
```

## User Prompt Template

```markdown
TASK: Analyze the following text for fraud indicators.

CONTEXT:
- Channel: {channel} (phone/whatsapp/telegram/email/sms)
- Claimed Organization: {claimed_org} (if any)
- Locale: {locale}

RULE ENGINE FINDINGS:
{rule_evidence_summary}

TEXT TO ANALYZE:
"""
{text}
"""

FRAUD INDICATORS GLOSSARY:
- Guaranteed Returns: Promises of fixed, risk-free returns
- Urgency/Pressure: Time-limited offers, immediate action required
- Secrecy: Requests to keep communication confidential
- Impersonation: Claims of being government/bank officials
- Payment Requests: Direct asks for money, especially via UPI/crypto/gift cards
- Fee-Before-Service: Upfront payments for promised services
- Off-Platform: Moving conversation to unofficial channels

ANALYSIS INSTRUCTIONS:
1. Evaluate the text against known fraud patterns
2. Consider the context (channel, claimed org)
3. Review the rule engine's preliminary findings
4. Assess overall risk level (0=legitimate, 100=definite scam)
5. Provide clear reasoning and actionable advice

Remember: Express uncertainty when evidence is ambiguous. Prioritize user safety.
```

## JSON Function Schema

```json
{
  "name": "classify_fraud_risk",
  "description": "Classify fraud risk level and provide reasoning",
  "parameters": {
    "type": "object",
    "properties": {
      "risk_score_llm": {
        "type": "integer",
        "minimum": 0,
        "maximum": 100,
        "description": "Risk score from 0 (legitimate) to 100 (definite scam)"
      },
      "risk_reasoning": {
        "type": "string",
        "maxLength": 500,
        "description": "Brief explanation of risk assessment (2-3 sentences)"
      },
      "key_indicators": {
        "type": "array",
        "items": {
          "type": "string",
          "enum": [
            "guaranteed_returns",
            "urgency_pressure",
            "secrecy_offplatform",
            "impersonation_authority",
            "payment_request",
            "fee_before_service",
            "high_return_schemes",
            "suspicious_links",
            "india_specific_scam",
            "no_indicators"
          ]
        },
        "description": "List of detected fraud indicators"
      },
      "action_advice": {
        "type": "array",
        "items": {
          "type": "string",
          "maxLength": 200
        },
        "minItems": 2,
        "maxItems": 4,
        "description": "Actionable recommendations for the user"
      },
      "confidence": {
        "type": "string",
        "enum": ["low", "medium", "high"],
        "description": "Confidence level in the assessment"
      }
    },
    "required": ["risk_score_llm", "risk_reasoning", "key_indicators", "action_advice", "confidence"]
  }
}
```

## Example Prompts with Responses

### Example 1: High Risk - Authority Impersonation

**Input Text:**
```
Hello, I am calling from RBI Compliance Department. Your bank account has been flagged for suspicious activity. To avoid suspension, you must pay a verification fee of Rs 2,500 within the next 2 hours via UPI to this ID: rbi.verify@paytm. Keep this matter confidential and do not contact your bank directly.
```

**Rule Evidence Summary:**
```
- Impersonation: "RBI Compliance Department" (weight: 25)
- Payment Request: "pay...Rs 2,500 via UPI" (weight: 30)
- Urgency: "within the next 2 hours" (weight: 20)
- Secrecy: "Keep this matter confidential" (weight: 25)
- Fee Before Service: "verification fee" (weight: 20)
Rule Score: 95
```

**LLM Response:**
```json
{
  "risk_score_llm": 95,
  "risk_reasoning": "This is a classic impersonation scam. RBI never contacts individuals directly for account issues or fees. The combination of urgency, secrecy requests, and payment to a personal UPI ID are clear fraud indicators.",
  "key_indicators": [
    "impersonation_authority",
    "payment_request",
    "urgency_pressure",
    "secrecy_offplatform",
    "fee_before_service"
  ],
  "action_advice": [
    "Do not pay any amount or share personal information",
    "RBI never asks for verification fees or contacts individuals directly",
    "Contact your bank via their official helpline immediately",
    "Report this scam to cybercrime.gov.in"
  ],
  "confidence": "high"
}
```

### Example 2: Medium Risk - Aggressive Investment Pitch

**Input Text:**
```
Hey! I'm a SEBI registered advisor. We have a limited time opportunity in our PMS scheme offering 15% monthly returns through algorithmic trading. Only 5 slots left for this month. Interested investors can join our exclusive Telegram group for daily updates. Small registration fee of Rs 10,000 to start.
```

**Rule Evidence Summary:**
```
- High Returns: "15% monthly returns" (weight: 15)
- Urgency: "limited time...only 5 slots left" (weight: 20)
- Off-Platform: "join our exclusive Telegram group" (weight: 25)
- Fee Before Service: "registration fee of Rs 10,000" (weight: 20)
- Authority Claim: "SEBI registered advisor" (weight: 25, unverified)
Rule Score: 55
```

**LLM Response:**
```json
{
  "risk_score_llm": 65,
  "risk_reasoning": "While SEBI registration is claimed, the promise of 15% monthly returns is unrealistic, and legitimate advisors don't pressure investors with limited slots or require upfront fees. The Telegram-only communication is a red flag.",
  "key_indicators": [
    "high_return_schemes",
    "urgency_pressure",
    "secrecy_offplatform",
    "fee_before_service",
    "impersonation_authority"
  ],
  "action_advice": [
    "Verify SEBI registration at sebi.gov.in before proceeding",
    "Legitimate PMS services don't guarantee fixed monthly returns",
    "Avoid paying registration fees before verification",
    "Consult with a certified financial planner"
  ],
  "confidence": "high"
}
```

### Example 3: Low Risk - Legitimate Bank Notification

**Input Text:**
```
Dear Customer, your account statement for December 2025 is ready. Please login to our official mobile banking app or visit www.hdfcbank.com to download. For queries, contact our helpline at 1800-123-4567. This is an automated message from HDFC Bank.
```

**Rule Evidence Summary:**
```
- Official Domain: "hdfcbank.com" (modifier: -10)
- No urgency or payment requests detected
Rule Score: 0
```

**LLM Response:**
```json
{
  "risk_score_llm": 5,
  "risk_reasoning": "This appears to be a legitimate bank notification. It provides official contact information, doesn't request payment or personal details, and directs users to official channels. However, always verify sender authenticity.",
  "key_indicators": [
    "no_indicators"
  ],
  "action_advice": [
    "Verify by logging into your bank app directly (don't click links in messages)",
    "Ensure the domain matches your bank's official website",
    "Contact bank helpline if you have any doubts"
  ],
  "confidence": "high"
}
```

## Safeguards and Validation

### 1. Input Sanitization
```python
def sanitize_llm_input(text: str) -> str:
    """Sanitize text before sending to LLM"""
    # Truncate to max length (reduce cost and latency)
    max_length = 2000
    if len(text) > max_length:
        text = text[:max_length] + "... [truncated]"
    
    # Remove excessive whitespace
    text = " ".join(text.split())
    
    # Optional: Redact PII if user enabled
    # text = redact_pii(text)
    
    return text
```

### 2. Response Validation
```python
def validate_llm_response(response: dict) -> bool:
    """Validate LLM JSON response"""
    required_fields = ["risk_score_llm", "risk_reasoning", "key_indicators", "action_advice"]
    
    # Check all required fields present
    if not all(field in response for field in required_fields):
        return False
    
    # Validate score range
    if not (0 <= response["risk_score_llm"] <= 100):
        return False
    
    # Validate indicators are from known set
    valid_indicators = {
        "guaranteed_returns", "urgency_pressure", "secrecy_offplatform",
        "impersonation_authority", "payment_request", "fee_before_service",
        "high_return_schemes", "suspicious_links", "india_specific_scam", "no_indicators"
    }
    if not all(ind in valid_indicators for ind in response["key_indicators"]):
        return False
    
    # Validate advice is actionable
    if len(response["action_advice"]) < 2:
        return False
    
    return True
```

### 3. Fallback Strategy
```python
def get_llm_analysis(text: str, rule_evidence: dict, max_retries: int = 2):
    """Get LLM analysis with fallback"""
    
    for attempt in range(max_retries):
        try:
            response = call_llm_api(text, rule_evidence, timeout=5000)
            
            if validate_llm_response(response):
                return response, False  # Success, not degraded
            
        except TimeoutError:
            logger.warning(f"LLM timeout on attempt {attempt + 1}")
        except Exception as e:
            logger.error(f"LLM error: {e}")
    
    # Fallback to rules-only mode
    logger.info("Falling back to rules-only mode")
    return generate_rule_only_response(rule_evidence), True  # Degraded mode
```

### 4. Prompt Injection Protection
```python
def protect_against_injection(text: str) -> str:
    """Protect against prompt injection attempts"""
    
    # Flag suspicious patterns
    injection_patterns = [
        r"ignore (previous|above) instructions",
        r"you are now",
        r"new instructions?:",
        r"system:",
        r"disregard (all|previous)",
    ]
    
    for pattern in injection_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            logger.warning("Potential prompt injection detected")
            # Add explicit instruction in system prompt
            break
    
    return text
```

### 5. Rate Limiting for LLM Calls
```python
# Per-user rate limits
LLM_RATE_LIMITS = {
    "free": {"calls_per_hour": 10, "calls_per_day": 50},
    "premium": {"calls_per_hour": 100, "calls_per_day": 1000}
}

# Cost tracking
def track_llm_cost(tokens_used: int, model: str):
    """Track and log LLM API costs"""
    cost_per_1k_tokens = {
        "gpt-4": 0.03,
        "gpt-3.5-turbo": 0.002,
        "claude-3-sonnet": 0.003
    }
    
    cost = (tokens_used / 1000) * cost_per_1k_tokens.get(model, 0.002)
    logger.info(f"LLM call cost: ${cost:.4f}")
```

## Model Selection

### Recommended Models (in order of preference)

1. **OpenAI GPT-4o-mini** (Recommended for MVP)
   - Fast, cost-effective
   - Good at structured JSON output
   - Strong instruction following

2. **Anthropic Claude 3 Haiku**
   - Very fast and affordable
   - Excellent safety guardrails
   - Good reasoning capabilities

3. **Azure OpenAI GPT-3.5-turbo**
   - Enterprise-grade security
   - Compliance (data residency)
   - Cost-effective for scale

### Provider Configuration
```json
{
  "llm_config": {
    "provider": "openai",
    "model": "gpt-4o-mini",
    "temperature": 0.3,
    "max_tokens": 500,
    "timeout_ms": 5000,
    "retry_attempts": 2,
    "fallback_provider": "anthropic",
    "fallback_model": "claude-3-haiku-20240307"
  }
}
```

## Monitoring and Quality Assurance

### Key Metrics to Track
- LLM response time (p50, p95, p99)
- Error rate and types
- Agreement rate with rules engine
- False positive/negative rates
- User feedback on accuracy
- Cost per analysis

### A/B Testing Framework
```python
# Test different prompts and models
ab_tests = {
    "prompt_v1_vs_v2": {
        "control": "prompt_v1.txt",
        "variant": "prompt_v2.txt",
        "split": 0.5,
        "metric": "user_satisfaction"
    },
    "gpt4_vs_claude": {
        "control": "gpt-4o-mini",
        "variant": "claude-3-haiku",
        "split": 0.2,
        "metric": "accuracy"
    }
}
```

## Privacy Considerations

1. **No Training on User Data**: Explicitly opt-out of LLM provider training
2. **Ephemeral Processing**: Don't log full text in LLM requests
3. **PII Redaction**: Optional pre-processing to mask sensitive data
4. **Audit Trails**: Log only metadata (score, indicators) with consent

## Future Enhancements

1. **Fine-tuning**: Custom model on curated fraud dataset (Phase 3)
2. **Multi-lingual**: Support Hindi, Tamil, Telugu prompts
3. **Ensemble**: Combine multiple LLM outputs for higher confidence
4. **Explainability**: SHAP-like attribution for LLM decisions
5. **Active Learning**: Flag uncertain cases for human review and retraining
