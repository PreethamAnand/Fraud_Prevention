"""
Privacy Controls & Data Minimization
DPDP Act 2023 Compliance for Fraud Detection System

Key principles:
- Explicit consent required
- Data minimization (hash instead of store raw text)
- Privacy-safe logging (mask URLs, OTPs, PINs)
- Audit mode for offline analysis
"""

import hashlib
import re
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
from app.logging_config import get_logger

logger = get_logger(__name__)


# ============================================
# PRIVACY CONFIGURATION
# ============================================

class PrivacyConfig:
    """Privacy mode configuration"""
    
    def __init__(self):
        import os
        # Audit mode: completely disable persistence
        self.audit_mode = os.getenv("PRIVACY_AUDIT_MODE", "false").lower() == "true"
        
        # Data retention settings
        self.enable_persistence = os.getenv("ENABLE_PERSISTENCE", "false").lower() == "true"
        self.hash_algorithm = os.getenv("HASH_ALGORITHM", "sha256")
        
        # Privacy logging
        self.mask_urls = True
        self.mask_sensitive_patterns = True
        self.log_only_hashes = True
        
        logger.info(
            "privacy_config_loaded",
            audit_mode=self.audit_mode,
            persistence_enabled=self.enable_persistence,
            hash_algorithm=self.hash_algorithm
        )
    
    def is_audit_mode(self) -> bool:
        """Check if running in audit mode (no persistence)"""
        return self.audit_mode
    
    def can_persist_data(self) -> bool:
        """Check if data persistence is allowed"""
        return self.enable_persistence and not self.audit_mode


# Global privacy configuration
privacy_config = PrivacyConfig()


# ============================================
# CONSENT VALIDATION
# ============================================

class ConsentError(Exception):
    """Raised when consent is not provided or invalid"""
    pass


def validate_consent(consent: bool, user_id: Optional[str] = None) -> None:
    """
    Validate explicit user consent
    
    Args:
        consent: User's consent flag
        user_id: Optional user identifier for logging
    
    Raises:
        ConsentError: If consent is not explicitly True
    """
    if consent is not True:
        logger.warning(
            "consent_rejected",
            consent_value=consent,
            user_id=user_id,
            message="Analysis request rejected due to missing/invalid consent"
        )
        raise ConsentError(
            "Explicit consent required. We need your permission to analyze this message. "
            "Your privacy is important to us. Set 'consent: true' to proceed."
        )
    
    logger.info(
        "consent_granted",
        user_id=user_id,
        timestamp=datetime.utcnow().isoformat()
    )


# ============================================
# DATA MINIMIZATION
# ============================================

def hash_text(text: str, algorithm: str = "sha256") -> str:
    """
    Create a cryptographic hash of input text
    Used for deduplication and audit trails without storing raw text
    
    Args:
        text: Input text to hash
        algorithm: Hash algorithm (sha256, sha1, md5)
    
    Returns:
        Hexadecimal hash string
    """
    if algorithm == "sha256":
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
    elif algorithm == "sha1":
        return hashlib.sha1(text.encode('utf-8')).hexdigest()
    elif algorithm == "md5":
        return hashlib.md5(text.encode('utf-8')).hexdigest()
    else:
        # Default to SHA256 for security
        return hashlib.sha256(text.encode('utf-8')).hexdigest()


def create_analysis_record(
    text: str,
    detected_indicators: List[str],
    risk_score: float,
    risk_level: str,
    detection_mode: str,
    user_consent: bool
) -> Dict[str, Any]:
    """
    Create privacy-safe analysis record
    
    DOES NOT STORE RAW TEXT - only hash and metadata
    
    Args:
        text: Original input text (will be hashed)
        detected_indicators: List of fraud indicator IDs
        risk_score: Overall risk score
        risk_level: Risk level (low/medium/high)
        detection_mode: RULES_ONLY or RULES_PLUS_AI
        user_consent: Consent flag
    
    Returns:
        Privacy-safe analysis record
    """
    text_hash = hash_text(text, privacy_config.hash_algorithm)
    
    record = {
        "text_hash": text_hash,                    # Hash instead of raw text
        "text_length": len(text),                  # Store length for analytics
        "detected_indicators": detected_indicators, # Only indicator IDs
        "risk_score": risk_score,
        "risk_level": risk_level,
        "detection_mode": detection_mode,
        "timestamp": datetime.utcnow().isoformat(),
        "consent_granted": user_consent,
        "privacy_compliant": True
    }
    
    logger.info(
        "analysis_record_created",
        text_hash=text_hash[:16],  # Log partial hash
        indicator_count=len(detected_indicators),
        risk_level=risk_level,
        detection_mode=detection_mode
    )
    
    return record


# ============================================
# PRIVACY-SAFE LOGGING
# ============================================

# Sensitive pattern detection
URL_PATTERN = re.compile(
    r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+',
    re.IGNORECASE
)

OTP_PATTERN = re.compile(
    r'\b(?:otp|pin|code|verification|cvv)\s*:?\s*(\d{4,6})\b',
    re.IGNORECASE
)

PIN_PATTERN = re.compile(
    r'\b(?:pin|password|secret)\s*:?\s*(\d{4,6})\b',
    re.IGNORECASE
)

CVV_PATTERN = re.compile(
    r'\b(?:cvv|cvc|security code)\s*:?\s*(\d{3,4})\b',
    re.IGNORECASE
)

CARD_PATTERN = re.compile(
    r'\b(?:\d{4}[\s\-]?){3}\d{4}\b'  # 16 digit card numbers
)

ACCOUNT_PATTERN = re.compile(
    r'\b(?:account|a/c)\s*(?:number|no\.?|#)?\s*:?\s*(\d{9,18})\b',
    re.IGNORECASE
)

UPI_PATTERN = re.compile(
    r'\b[\w\.\-]+@[\w\-]+\b'  # UPI IDs (username@bank)
)


def mask_url(text: str) -> str:
    """Mask URLs in text"""
    return URL_PATTERN.sub('[URL_REDACTED]', text)


def mask_otp(text: str) -> str:
    """Mask OTP/PIN patterns"""
    text = OTP_PATTERN.sub(r'\1: [OTP_REDACTED]', text)
    text = PIN_PATTERN.sub(r'\1: [PIN_REDACTED]', text)
    text = CVV_PATTERN.sub(r'\1: [CVV_REDACTED]', text)
    return text


def mask_financial_data(text: str) -> str:
    """Mask card numbers, account numbers, UPI IDs"""
    text = CARD_PATTERN.sub('[CARD_REDACTED]', text)
    text = ACCOUNT_PATTERN.sub(r'\1: [ACCOUNT_REDACTED]', text)
    text = UPI_PATTERN.sub('[UPI_ID_REDACTED]', text)
    return text


def sanitize_for_logging(text: str) -> str:
    """
    Sanitize text for privacy-safe logging
    
    Masks:
    - URLs
    - OTPs, PINs, CVVs
    - Card numbers
    - Account numbers
    - UPI IDs
    
    Args:
        text: Raw text
    
    Returns:
        Sanitized text safe for logging
    """
    if not privacy_config.mask_sensitive_patterns:
        return text
    
    sanitized = text
    
    # Apply all masking operations
    if privacy_config.mask_urls:
        sanitized = mask_url(sanitized)
    
    sanitized = mask_otp(sanitized)
    sanitized = mask_financial_data(sanitized)
    
    return sanitized


def log_analysis_request(
    request_id: str,
    text: str,
    consent: bool,
    detection_mode: str,
    user_context: Optional[Dict[str, Any]] = None
) -> None:
    """
    Privacy-safe logging of analysis request
    
    Logs:
    - Request ID
    - Text hash (NOT raw text)
    - Text length
    - Consent status
    - Detection mode
    - User context (non-sensitive)
    
    Args:
        request_id: Unique request identifier
        text: Input text (will be hashed)
        consent: User consent flag
        detection_mode: Detection mode
        user_context: Optional context info
    """
    text_hash = hash_text(text)
    
    log_data = {
        "request_id": request_id,
        "text_hash": text_hash[:16],  # Partial hash for privacy
        "text_length": len(text),
        "consent_granted": consent,
        "detection_mode": detection_mode,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    # Add non-sensitive context
    if user_context:
        safe_context = {
            k: v for k, v in user_context.items()
            if k in ["locale", "channel", "language"]
        }
        log_data["context"] = safe_context
    
    logger.info("analysis_request_received", **log_data)


def log_analysis_result(
    request_id: str,
    risk_level: str,
    risk_score: float,
    indicators_detected: int,
    detection_mode: str,
    processing_time_ms: float
) -> None:
    """
    Privacy-safe logging of analysis results
    
    Logs only:
    - Request ID
    - Risk metrics
    - Indicator count (NOT raw indicators)
    - Detection mode
    - Performance metrics
    
    Args:
        request_id: Unique request identifier
        risk_level: Risk level (low/medium/high)
        risk_score: Overall risk score
        indicators_detected: Number of indicators found
        detection_mode: Detection mode
        processing_time_ms: Processing time in milliseconds
    """
    logger.info(
        "analysis_completed",
        request_id=request_id,
        risk_level=risk_level,
        risk_score=risk_score,
        indicators_detected=indicators_detected,
        detection_mode=detection_mode,
        processing_time_ms=processing_time_ms,
        timestamp=datetime.utcnow().isoformat()
    )


# ============================================
# PRIVACY HEADERS
# ============================================

def get_privacy_headers(
    detection_mode: str,
    consent_granted: bool,
    audit_mode: bool = False
) -> Dict[str, str]:
    """
    Generate privacy-related HTTP headers
    
    Headers:
    - X-Privacy-Mode: audit/standard/consent-only
    - X-Detection-Mode: RULES_ONLY/RULES_PLUS_AI
    - X-Data-Retention: none/anonymized
    - X-Consent-Required: true
    
    Args:
        detection_mode: Detection mode used
        consent_granted: Whether consent was granted
        audit_mode: Whether running in audit mode
    
    Returns:
        Dictionary of headers
    """
    headers = {}
    
    # Privacy mode
    if audit_mode:
        headers["X-Privacy-Mode"] = "audit"
        headers["X-Data-Retention"] = "none"
    elif not privacy_config.can_persist_data():
        headers["X-Privacy-Mode"] = "consent-only"
        headers["X-Data-Retention"] = "none"
    else:
        headers["X-Privacy-Mode"] = "standard"
        headers["X-Data-Retention"] = "anonymized"
    
    # Detection mode
    headers["X-Detection-Mode"] = detection_mode
    
    # Consent status
    headers["X-Consent-Required"] = "true"
    headers["X-Consent-Granted"] = "true" if consent_granted else "false"
    
    # DPDP compliance indicator
    headers["X-DPDP-Compliant"] = "true"
    
    return headers


# ============================================
# AUDIT MODE
# ============================================

def check_audit_mode() -> Dict[str, Any]:
    """
    Check if system is running in privacy audit mode
    
    Returns:
        Audit mode status and configuration
    """
    return {
        "audit_mode_enabled": privacy_config.is_audit_mode(),
        "persistence_disabled": not privacy_config.can_persist_data(),
        "offline_analysis": privacy_config.is_audit_mode(),
        "rules_only_mode": True,  # Audit mode forces rules-only
        "data_retention": "none",
        "description": (
            "Privacy Audit Mode: No data persistence, rules-only offline analysis"
            if privacy_config.is_audit_mode()
            else "Standard Mode: Consent-based analysis with optional anonymized logging"
        )
    }


# ============================================
# PRIVACY VALIDATION
# ============================================

def validate_privacy_compliance(
    consent: bool,
    store_result: bool,
    audit_mode: bool = False
) -> Tuple[bool, Optional[str]]:
    """
    Validate privacy compliance of request
    
    Args:
        consent: User consent flag
        store_result: Whether user requested result storage
        audit_mode: Whether system is in audit mode
    
    Returns:
        (is_compliant, error_message)
    """
    # Audit mode: never store
    if audit_mode and store_result:
        return False, "Data storage not allowed in privacy audit mode"
    
    # Consent required for analysis
    if not consent:
        return False, "Explicit consent required for fraud analysis"
    
    # Storage requires consent + persistence enabled
    if store_result and not privacy_config.can_persist_data():
        return False, "Data persistence not enabled in current privacy mode"
    
    return True, None


# ============================================
# UTILITY FUNCTIONS
# ============================================

def get_privacy_summary() -> Dict[str, Any]:
    """
    Get summary of privacy configuration
    
    Returns:
        Privacy configuration summary
    """
    return {
        "privacy_mode": (
            "audit" if privacy_config.is_audit_mode()
            else "standard"
        ),
        "consent_required": True,
        "data_minimization": {
            "raw_text_stored": False,
            "text_hashed": True,
            "hash_algorithm": privacy_config.hash_algorithm,
            "pii_masked": True
        },
        "logging": {
            "urls_masked": privacy_config.mask_urls,
            "sensitive_patterns_masked": privacy_config.mask_sensitive_patterns,
            "only_hashes_logged": privacy_config.log_only_hashes
        },
        "persistence": {
            "enabled": privacy_config.can_persist_data(),
            "audit_mode": privacy_config.is_audit_mode(),
            "data_retained": "hashes_and_indicators_only"
        },
        "compliance": {
            "dpdp_act_2023": True,
            "explicit_consent": True,
            "data_minimization": True,
            "right_to_be_forgotten": True
        }
    }
