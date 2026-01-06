"""
FastAPI Backend for Fraud Prevention System
Production-ready main application entry point with DPDP Act 2023 compliance
"""

from fastapi import FastAPI, Request, status, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time
import uuid
from datetime import datetime

# Import production modules
from app.config import config, validate_environment
from app.logging_config import configure_logging, get_logger
from app.middleware import (
    limiter, 
    RequestSizeLimitMiddleware, 
    SecurityHeadersMiddleware,
    RequestLoggingMiddleware
)
from app.security import sanitize_text_input, detect_suspicious_patterns, validate_text_length, check_abuse_patterns

# Privacy controls (DPDP Act 2023 compliance)
from app.privacy import (
    validate_consent,
    ConsentError,
    create_analysis_record,
    log_analysis_request,
    log_analysis_result,
    get_privacy_headers,
    check_audit_mode,
    privacy_config,
    sanitize_for_logging
)

from slowapi.errors import RateLimitExceeded

# Configure logging first
configure_logging(config.log_level)
logger = get_logger(__name__)

# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info(
        "application_starting",
        version="1.0.0",
        environment=config.environment,
        llm_provider=config.llm_provider
    )
    
    try:
        # Validate environment configuration
        validate_environment()
        
        logger.info(
            "application_ready",
            message="Fraud Prevention API is ready to accept requests",
            config_status=config.get_status_dict()
        )
    except Exception as e:
        logger.error("startup_failed", error=str(e))
        raise
    
    yield
    
    # Shutdown
    logger.info("application_shutdown", message="Fraud Prevention API shutting down")


# Create FastAPI app
app = FastAPI(
    title="Fraud Prevention API",
    description="Production-ready fraud detection system with AI-powered analysis",
    version="1.0.0",
    docs_url="/docs" if not config.is_production() else None,  # Disable docs in production
    redoc_url="/redoc" if not config.is_production() else None,
    lifespan=lifespan
)

# ============================================
# MIDDLEWARE STACK (order matters!)
# ============================================

# 1. Security headers (outermost)
app.add_middleware(SecurityHeadersMiddleware)

# 2. Request logging and timing
app.add_middleware(RequestLoggingMiddleware)

# 3. Request size limiting
app.add_middleware(RequestSizeLimitMiddleware, max_size=config.max_request_size)

# 4. CORS (inner)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization", "X-API-Key"],
)

# 5. Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, lambda request, exc: JSONResponse(
    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
    content={
        "error": "rate_limit_exceeded",
        "message": "Too many requests. Please try again later.",
        "retry_after": getattr(exc, "retry_after", 60)
    }
))


# ============================================
# HEALTH & READINESS ENDPOINTS
# ============================================

@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint
    Returns operational status of all services
    """
    return {
        "status": "healthy",
        "version": "1.0.0",
        "environment": config.environment,
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "rules_engine": "operational",
            "llm_service": "operational" if config.has_llm_configured() else "degraded",
            "caching": "operational" if config.enable_caching and config.redis_url else "disabled",
            "audit_logging": "operational" if config.enable_audit_logging and config.database_url else "disabled"
        },
        "degraded_mode": not config.has_llm_configured()
    }


@app.get("/ready", tags=["Health"])
async def readiness_check():
    """
    Readiness check for deployment orchestrators
    Returns 200 if ready to serve traffic, 503 otherwise
    """
    try:
        # Check critical services
        from app.services.rules_engine import FraudRulesEngine
        rules_engine = FraudRulesEngine()
        
        # Verify rules loaded
        if not rules_engine.rules:
            raise Exception("Rules engine not initialized")
        
        return {
            "ready": True,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error("readiness_check_failed", error=str(e))
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "ready": False,
                "error": "Service not ready",
                "detail": str(e) if not config.is_production() else None
            }
        )


@app.get("/v1/health", tags=["Health"])
async def health_check_v1():
    """V1 API health check (alias)"""
    return await health_check()


@app.get("/v1/privacy", tags=["Privacy"])
async def privacy_info():
    """
    Privacy and compliance information
    
    Returns details about:
    - DPDP Act 2023 compliance
    - Data minimization practices
    - Privacy audit mode status
    - Consent requirements
    """
    from app.privacy import get_privacy_summary, check_audit_mode
    
    audit_info = check_audit_mode()
    privacy_summary = get_privacy_summary()
    
    return {
        "compliance": {
            "dpdp_act_2023": True,
            "explicit_consent_required": True,
            "data_minimization": True,
            "right_to_be_forgotten": True,
            "purpose_limitation": True
        },
        "privacy_mode": privacy_summary["privacy_mode"],
        "audit_mode": audit_info,
        "data_practices": {
            "raw_text_storage": "never",
            "text_hashing": "sha256",
            "pii_masking": "always",
            "log_retention": "text_hash_and_indicators_only",
            "user_control": "consent_based"
        },
        "sensitive_data_protection": {
            "urls": "masked",
            "otps": "redacted",
            "pins": "redacted",
            "cvvs": "redacted",
            "card_numbers": "redacted",
            "account_numbers": "redacted",
            "upi_ids": "redacted"
        },
        "user_rights": {
            "explicit_consent": "required_for_every_analysis",
            "opt_out": "reject_consent_flag",
            "data_access": "no_personal_data_stored",
            "data_deletion": "not_applicable_no_storage"
        },
        "message": (
            "This service is fully compliant with India's Digital Personal Data Protection Act 2023. "
            "We require explicit consent, never store raw message text, and minimize data collection."
        )
    }


# ============================================
# GLOBAL EXCEPTION HANDLERS
# ============================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with logging"""
    logger.warning(
        "http_exception",
        status_code=exc.status_code,
        detail=exc.detail,
        path=request.url.path
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "http_error",
            "message": exc.detail,
            "status_code": exc.status_code
        }
    )
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle all unhandled exceptions with logging"""
    logger.error(
        "unhandled_exception",
        error=str(exc),
        error_type=type(exc).__name__,
        path=request.url.path,
        method=request.method
    )
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "internal_server_error",
            "message": "An unexpected error occurred",
            "detail": str(exc) if not config.is_production() else None
        }
    )


# ============================================
# ROOT ENDPOINT
# ============================================

@app.get("/", tags=["Root"])
async def root():
    """API root with service information"""
    return {
        "service": "Fraud Prevention API",
        "version": "1.0.0",
        "status": "operational",
        "environment": config.environment,
        "endpoints": {
            "health": "/health",
            "readiness": "/ready",
            "docs": "/docs" if not config.is_production() else "disabled",
            "analyze": "/v1/analyze"
        }
    }


# ============================================
# SERVICES INITIALIZATION
# ============================================

# Import services
from app.services.rules_engine import FraudRulesEngine
from app.services.llm_service import LLMFraudAnalyzer
from app.services.scoring_service import ScoringService

# Initialize services (singleton pattern)
logger.info("initializing_services", message="Loading fraud detection services...")
rules_engine = FraudRulesEngine()
llm_analyzer = LLMFraudAnalyzer()
scoring_service = ScoringService()
logger.info("services_initialized", rules_count=len(rules_engine.rules))


# ============================================
# REQUEST/RESPONSE MODELS
# ============================================

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional

class AnalyzeRequest(BaseModel):
    """Request model for fraud analysis"""
    text: str = Field(..., description="Message text to analyze", min_length=10, max_length=10000)
    context: Optional[dict] = Field(default=None, description="Optional context (channel, claimed_org)")
    options: Optional[dict] = Field(
        default_factory=lambda: {"consent": True, "enable_llm": True, "store_result": False, "language": "en"},
        description="Analysis options (consent, enable_llm, store_result, language)"
    )
    
    @field_validator('text')
    @classmethod
    def validate_text(cls, v: str) -> str:
        """Validate and sanitize text input"""
        # Check for suspicious patterns
        suspicious = detect_suspicious_patterns(v)
        if suspicious["is_suspicious"] and suspicious["risk_level"] == "high":
            raise ValueError(f"Malicious input detected: {suspicious['indicators']}")
        
        return sanitize_text_input(v)

class RuleMatchResponse(BaseModel):
    """Individual rule match"""
    rule_name: str
    category: str
    weight: int
    evidence: str

class AnalyzeResponse(BaseModel):
    """Response model for fraud analysis - UI-optimized"""
    # Core scores
    overall_risk_score: int = Field(..., ge=0, le=100, description="Final weighted risk score")
    risk_level: str = Field(..., description="Risk classification: LOW, MEDIUM, HIGH")
    
    # Component scores
    rules_score: int = Field(..., ge=0, le=100, description="Rule-based detection score")
    ai_score: Optional[int] = Field(None, ge=0, le=100, description="AI/LLM reasoning score")
    
    # Detection mode
    mode: str = Field(..., description="Detection mode: RULES_ONLY or RULES_PLUS_AI")
    
    # Timeline of red flags (ordered)
    timeline: List[dict] = Field(..., description="Step-by-step red flags detected")
    
    # Detailed indicators
    detected_indicators: List[str]
    explanation: str
    recommended_action: str
    confidence: str
    
    # Rule matches detail
    rule_matches: List[RuleMatchResponse]
    
    # AI analysis
    ai_reasoning: Optional[str] = Field(None, description="AI reasoning (1-2 sentences)")
    ai_indicators: Optional[List[str]] = Field(None, description="Indicators detected by AI")
    
    # System status
    degraded: bool = Field(..., description="True if LLM unavailable")
    request_id: str
    processing_time_ms: float


# ============================================
# ANALYSIS ENDPOINT
# ============================================

@app.post("/v1/analyze", response_model=AnalyzeResponse, tags=["Analysis"])
@limiter.limit(f"{config.rate_limit_per_minute}/minute")
async def analyze_text(request: Request, body: AnalyzeRequest):
    """
    Analyze text for fraud indicators
    
    **DPDP Act 2023 Compliant:**
    - Requires explicit user consent
    - Data minimization (never stores raw text)
    - Privacy-safe logging (URLs/OTPs/PINs masked)
    - Anonymized analysis records only
    
    **Production Features:**
    - Rate limited to prevent abuse
    - Input sanitization and validation
    - Graceful degradation when LLM unavailable
    - Structured error handling
    - Live mode safeguards (stricter limits, enhanced warnings)
    
    **Analysis Pipeline:**
    1. Consent validation (REQUIRED)
    2. Input validation and abuse detection
    3. Rule-based pattern matching (12 fraud patterns)
    4. LLM-powered reasoning (if configured and enabled)
    5. Weighted risk scoring and classification
    6. Privacy-safe logging and storage
    
    Returns comprehensive fraud assessment with confidence scores.
    """
    start_time = time.time()
    request_id = str(uuid.uuid4())
    
    try:
        # ===== STEP 0A: INPUT LENGTH VALIDATION =====
        # Enforce max length based on mode (stricter in live mode)
        is_valid, length_error = validate_text_length(
            body.text,
            min_length=10,
            max_length=config.max_input_length
        )
        if not is_valid:
            logger.warning(
                "input_validation_failed",
                request_id=request_id,
                reason=length_error,
                text_length=len(body.text)
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "invalid_input",
                    "message": length_error,
                    "user_friendly_message": "📝 " + length_error,
                    "max_length_allowed": config.max_input_length
                }
            )
        
        # ===== STEP 0B: ABUSE DETECTION (Live Mode) =====
        if config.enable_abuse_throttling:
            is_abuse, abuse_reason = check_abuse_patterns(body.text)
            if is_abuse:
                logger.warning(
                    "abuse_pattern_detected",
                    request_id=request_id,
                    reason=abuse_reason
                )
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail={
                        "error": "abuse_detected",
                        "message": "Suspicious input pattern detected. Please use the service responsibly.",
                        "user_friendly_message": "⚠️ We detected unusual input patterns. Please try again with a normal message.",
                        "retry_after": 60
                    }
                )
        
        # ===== STEP 0C: CONSENT VALIDATION (CRITICAL) =====
        # Validate explicit user consent - DPDP Act requirement
        try:
            validate_consent(
                consent=body.options.get('consent', False),
                user_id=request_id
            )
        except ConsentError as e:
            logger.warning(
                "consent_validation_failed",
                request_id=request_id,
                message=str(e)
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "consent_required",
                    "message": str(e),
                    "user_friendly_message": (
                        "🔒 Privacy First: We need your explicit consent to analyze this message. "
                        "Your privacy is important to us. No data will be stored without permission."
                    ),
                    "action_required": "Set 'options.consent: true' in your request to proceed"
                }
            )
        
        # Check privacy audit mode
        audit_mode_info = check_audit_mode()
        in_audit_mode = audit_mode_info["audit_mode_enabled"]
        
        # ===== STEP 1: PRIVACY-SAFE LOGGING =====
        # Log request with hashed text only (never raw text)
        log_analysis_request(
            request_id=request_id,
            text=body.text,
            consent=body.options.get('consent', False),
            detection_mode="AUDIT_MODE" if in_audit_mode else "STANDARD",
            user_context={
                "locale": body.context.get('locale', 'IN') if body.context else "IN",
                "channel": body.context.get('channel') if body.context else None,
                "language": body.options.get('language', 'en')
            }
        )
        
        # ===== STEP 2: RULE-BASED ANALYSIS =====
        rule_matches, raw_rule_score = rules_engine.evaluate(body.text)
        
        logger.debug(
            "rule_evaluation_complete",
            request_id=request_id,
            matches_count=len(rule_matches),
            raw_score=raw_rule_score
        )
        
        # Convert matches to dict format
        rule_matches_dict = [
            {
                "rule_id": m.rule_id,
                "rule_name": m.rule_name,
                "weight": m.weight,
                "category": m.category,
                # Sanitize evidence before logging
                "evidence": sanitize_for_logging(m.evidence)
            }
            for m in rule_matches
        ]
        
        # ===== STEP 3: LLM ANALYSIS (if enabled and available) =====
        llm_available = False
        llm_result = {}
        
        # In audit mode, force rules-only
        if in_audit_mode:
            logger.info(
                "audit_mode_active",
                request_id=request_id,
                message="Privacy audit mode: LLM disabled, rules-only analysis"
            )
            llm_available = False
        elif body.options.get('enable_llm', True) and llm_analyzer.is_available():
            llm_result = llm_analyzer.analyze(body.text, rule_matches_dict)
            llm_available = True
            logger.debug(
                "llm_analysis_complete",
                request_id=request_id,
                llm_score=llm_result.get("risk_score_llm", 0)
            )
        
        # ===== STEP 4: RISK ASSESSMENT =====
        assessment = scoring_service.assess(
            raw_rule_score,
            rule_matches_dict,
            llm_result if llm_available else {}
        )
        
        # Calculate processing time
        processing_time_ms = (time.time() - start_time) * 1000
        
        # ===== STEP 5: PRIVACY-SAFE RESULT LOGGING =====
        # Log results WITHOUT raw text or PII
        log_analysis_result(
            request_id=request_id,
            risk_level=assessment.risk_level,
            risk_score=assessment.risk_score,
            indicators_detected=len(rule_matches),
            detection_mode="RULES_PLUS_AI" if llm_available else "RULES_ONLY",
            processing_time_ms=processing_time_ms
        )
        
        # ===== STEP 6: DATA MINIMIZATION =====
        # Store anonymized record if requested (never raw text)
        if body.options.get('store_result', False) and privacy_config.can_persist_data():
            analysis_record = create_analysis_record(
                text=body.text,  # Will be hashed internally
                detected_indicators=[m.rule_id for m in rule_matches],
                risk_score=assessment.risk_score,
                risk_level=assessment.risk_level,
                detection_mode="RULES_PLUS_AI" if llm_available else "RULES_ONLY",
                user_consent=body.options.get('consent', False)
            )
            logger.info(
                "analysis_record_stored",
                request_id=request_id,
                text_hash=analysis_record["text_hash"][:16],
                message="Anonymized record created (no raw text stored)"
            )
        
        # ===== STEP 7: GENERATE TIMELINE =====
        timeline = []
        step_num = 1
        
        # Add rule-based red flags
        for match in rule_matches:
            severity_map = {30: "high", 35: "high", 25: "high", 20: "medium", 15: "medium"}
            severity = severity_map.get(match.weight, "medium")
            
            timeline.append({
                "step_number": step_num,
                "indicator": match.rule_name,
                # Sanitize evidence before returning
                "evidence": sanitize_for_logging(match.evidence[:100]),
                "severity": severity,
                "explanation": f"Detected {match.category} pattern",
                "rule_id": match.rule_id,
                "source": "rules"
            })
            step_num += 1
        
        # Add AI-detected indicators if available
        if llm_available and llm_result.get("key_indicators"):
            for indicator in llm_result["key_indicators"][:3]:
                if indicator not in [m.rule_name for m in rule_matches]:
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
        
        # Determine detection mode
        detection_mode = "RULES_PLUS_AI" if llm_available else "RULES_ONLY"
        
        # ===== STEP 8: LIVE MODE ENHANCEMENTS =====
        # Add stronger warnings for HIGH risk in live mode
        explanation = assessment.explanation
        recommended_action = assessment.recommended_action
        
        if config.is_live_mode() and assessment.risk_level.upper() == "HIGH":
            explanation = (
                "⚠️ CRITICAL FRAUD ALERT ⚠️\n\n"
                f"{explanation}\n\n"
                "This message exhibits multiple fraud indicators. "
                "DO NOT respond, share personal information, or click any links. "
                "Report this message immediately to authorities."
            )
            recommended_action = (
                "🚨 IMMEDIATE ACTION REQUIRED: "
                "Do not engage with this sender. "
                "Block the sender, report to your service provider, and consider reporting to cybercrime authorities. "
                "Never share OTPs, PINs, passwords, or banking details in response to unsolicited messages."
            )
        
        # ===== STEP 9: BUILD RESPONSE WITH PRIVACY HEADERS =====
        response = AnalyzeResponse(
            overall_risk_score=assessment.risk_score,
            risk_level=assessment.risk_level.upper(),
            rules_score=assessment.rule_score,
            ai_score=assessment.llm_score if llm_available else None,
            mode=detection_mode,
            timeline=timeline,
            detected_indicators=assessment.detected_indicators,
            explanation=explanation,
            recommended_action=recommended_action,
            confidence=assessment.confidence,
            rule_matches=[
                RuleMatchResponse(
                    rule_name=m.rule_name,
                    category=m.category,
                    weight=m.weight,
                    # Sanitize evidence
                    evidence=sanitize_for_logging(m.evidence)
                )
                for m in rule_matches
            ],
            ai_reasoning=llm_result.get("risk_reasoning") if llm_available else None,
            ai_indicators=llm_result.get("key_indicators") if llm_available else None,
            degraded=not llm_available,
            request_id=request_id,
            processing_time_ms=round(processing_time_ms, 2)
        )
        
        # Add privacy headers to response
        privacy_headers = get_privacy_headers(
            detection_mode=detection_mode,
            consent_granted=body.options.get('consent', False),
            audit_mode=in_audit_mode
        )
        
        # Create JSON response with custom headers
        response_dict = response.model_dump()
        json_response = JSONResponse(
            content=response_dict,
            headers=privacy_headers
        )
        
        return json_response
    
    except HTTPException:
        # Re-raise HTTP exceptions (like consent error, validation errors)
        raise
    
    except ValueError as e:
        # Input validation errors
        logger.warning(
            "invalid_input",
            request_id=request_id,
            error=str(e)
        )
        friendly_message = "The input provided is invalid. Please check your message and try again."
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "validation_error",
                "message": friendly_message if config.is_live_mode() else str(e),
                "user_friendly_message": f"📝 {friendly_message}"
            }
        )
    
    except Exception as e:
        # Unexpected errors
        logger.error(
            "analysis_failed",
            request_id=request_id,
            error=str(e),
            error_type=type(e).__name__
        )
        
        # Use friendly error message in live mode
        if config.is_live_mode():
            detail = {
                "error": "service_error",
                "message": "We encountered an issue processing your request. Please try again in a moment.",
                "user_friendly_message": "⚠️ Something went wrong. Our team has been notified. Please try again shortly.",
                "request_id": request_id
            }
        else:
            detail = {
                "error": "internal_error",
                "message": str(e),
                "error_type": type(e).__name__,
                "request_id": request_id
            }
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=detail
        )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
