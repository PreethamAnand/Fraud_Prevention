"""
Pydantic models for API requests and responses
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Literal
from datetime import datetime


# ===== REQUEST MODELS =====

class AnalysisContext(BaseModel):
    """Context information about the communication"""
    locale: Literal["IN", "US", "UK", "OTHER"] = "IN"
    channel: Optional[Literal["phone", "whatsapp", "telegram", "email", "sms", "other"]] = None
    claimed_org: Optional[str] = Field(None, max_length=100)
    known_sender_name: Optional[str] = Field(None, max_length=100)
    provided_reg_id: Optional[str] = Field(None, max_length=50)


class AnalysisOptions(BaseModel):
    """User options for analysis"""
    consent: bool = Field(
        ..., 
        description="REQUIRED: User explicitly consents to text analysis. Must be true to proceed."
    )
    store_result: bool = Field(
        False, 
        description="Store anonymized results (hash + indicators only, never raw text)"
    )
    enable_llm: bool = Field(
        True, 
        description="Enable LLM reasoning (will fallback to rules-only if unavailable)"
    )
    language: Literal["en", "hi", "ta", "te", "mr", "other"] = "en"
    
    @field_validator('consent')
    @classmethod
    def validate_consent_required(cls, v: bool) -> bool:
        """Ensure consent is explicitly True"""
        if v is not True:
            raise ValueError(
                "Explicit consent is required. "
                "We need your permission to analyze this message for fraud detection. "
                "Set 'consent: true' to proceed. Your privacy is important to us."
            )
        return v


class AnalysisRequest(BaseModel):
    """Request to analyze text for fraud indicators"""
    text: str = Field(..., min_length=10, max_length=10000)
    context: Optional[AnalysisContext] = None
    options: AnalysisOptions
    
    @field_validator('text')
    @classmethod
    def sanitize_text(cls, v: str) -> str:
        """Sanitize text input"""
        return v.strip()
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "text": "I am from RBI. Your account is suspended. Pay Rs 999 via UPI within 10 minutes.",
                    "context": {
                        "locale": "IN",
                        "channel": "whatsapp",
                        "claimed_org": "RBI"
                    },
                    "options": {
                        "consent": True,
                        "store_result": False,
                        "enable_llm": True,
                        "language": "en"
                    }
                }
            ]
        }
    }


# ===== RESPONSE MODELS =====

class TimelineRedFlag(BaseModel):
    """Individual red flag in timeline format for UI display"""
    step_number: int                      # Sequential step (1, 2, 3...)
    indicator: str                        # Human-readable indicator name
    evidence: str                         # Matched text/phrase from message
    severity: Literal["low", "medium", "high"]  # Severity level
    explanation: str                      # Why this is suspicious
    rule_id: Optional[str] = None         # Reference to rule (if from rules engine)
    source: Literal["rules", "ai"] = "rules"  # Detection source


class RiskFactor(BaseModel):
    """Individual fraud indicator detected with explainability"""
    rule_id: str                          # Unique rule identifier
    label: str                            # Human-readable rule name
    category: str                         # Rule category (e.g., "impersonation_authority")
    severity: Literal["critical", "high", "medium", "low", "info"] = "medium"
    weight: int                           # Weight contribution to score
    confidence: float = Field(..., ge=0.0, le=1.0)  # Confidence this indicates fraud (0.0-1.0)
    matched_phrases: List[str]            # Exact phrases that matched (for explainability)
    evidence_span: str                    # Primary matched text
    start: Optional[int] = None           # Character position
    end: Optional[int] = None             # Character position
    explanation: str                      # User-facing explanation of why this is suspicious
    enabled: bool = True                  # Whether this rule is active


class EvidenceHighlight(BaseModel):
    """Highlighted text span showing evidence"""
    text: str
    start: int
    end: int
    category: str
    rule_id: str
    confidence: float = Field(..., ge=0.0, le=1.0)


class RuleExplainability(BaseModel):
    """Detailed explainability information about matched rules"""
    total_rules_triggered: int
    unique_categories: List[str]
    severity_breakdown: dict                        # Count by severity
    high_confidence_factors: List[str]             # Rule IDs with high confidence
    explanation_summary: str                        # Combined narrative explanation
    recommended_actions: List[str]                  # What user should do


class LLMAnalysis(BaseModel):
    """Results from LLM reasoning"""
    risk_score_llm: int = Field(..., ge=0, le=100)
    reasoning: str
    key_indicators: List[str]
    confidence: Literal["low", "medium", "high"]


class ResponseMeta(BaseModel):
    """Response metadata"""
    version: str = "1.0.0"
    latency_ms: int
    timestamp: datetime
    request_id: str


class AnalysisResponse(BaseModel):
    """Complete analysis response with explainability"""
    risk_band: Literal["low", "medium", "high"]
    risk_score: int = Field(..., ge=0, le=100)
    risk_score_rules: int                          # Score from rules only
    risk_score_llm: Optional[int] = None           # Score from LLM only
    
    # Factors with full explainability
    factors: List[RiskFactor]                      # All matched rules with explanations
    
    # Explainability layer
    explainability: RuleExplainability             # Detailed explanation info
    
    # LLM analysis (if available)
    llm: Optional[LLMAnalysis] = None
    
    # User-facing advice
    advice: List[str]
    
    # Evidence highlights
    evidence_highlights: Optional[List[EvidenceHighlight]] = None
    
    # Metadata
    disclaimer: str
    degraded: bool = False                         # Degraded mode (LLM unavailable)
    meta: ResponseMeta
    
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "risk_band": "high",
                    "risk_score": 88,
                    "factors": [
                        {
                            "label": "impersonation_authority",
                            "weight": 25,
                            "evidence_span": "from RBI",
                            "start": 7,
                            "end": 15
                        }
                    ],
                    "llm": {
                        "risk_score_llm": 90,
                        "reasoning": "Authority impersonation combined with urgency and payment request.",
                        "key_indicators": ["impersonation_authority", "payment_request"],
                        "confidence": "high"
                    },
                    "advice": [
                        "Do not pay or share information",
                        "Contact your bank via official helpline"
                    ],
                    "disclaimer": "This tool provides preventive guidance, not legal advice.",
                    "degraded": False,
                    "meta": {
                        "version": "1.0.0",
                        "latency_ms": 850,
                        "timestamp": "2025-12-30T10:23:45Z",
                        "request_id": "550e8400-e29b-41d4-a716-446655440000"
                    }
                }
            ]
        }
    }


class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    message: str
    code: int
    details: Optional[dict] = None
    retry_after: Optional[int] = None
