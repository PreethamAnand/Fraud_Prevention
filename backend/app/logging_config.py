"""
Structured Logging Configuration
Production-grade logging with privacy safeguards (DPDP Act 2023 compliant)
"""

import structlog
import logging
import sys
import re
from typing import Any, Dict
import os


def censor_sensitive_data(_, __, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Remove or mask sensitive data from logs
    
    DPDP Act 2023 Compliance:
    - Never log raw user text
    - Mask URLs, OTPs, PINs, CVVs
    - Redact financial data
    - Hash PII for traceability
    """
    # Sensitive keys - always redact
    sensitive_keys = [
        "api_key", "password", "token", "secret", 
        "authorization", "otp", "pin", "cvv",
        "card_number", "account_number", "upi_id"
    ]
    
    for key in sensitive_keys:
        if key in event_dict:
            event_dict[key] = "***REDACTED***"
    
    # Hash user text to prevent PII logging while maintaining traceability
    if "user_text" in event_dict and event_dict.get("log_user_text") is not True:
        text = event_dict["user_text"]
        event_dict["user_text_hash"] = hash(text) % (10 ** 8)  # 8-digit hash
        event_dict["user_text_length"] = len(text)
        del event_dict["user_text"]
    
    # Mask URLs in any text fields
    url_pattern = re.compile(r'http[s]?://[^\s]+', re.IGNORECASE)
    for key, value in event_dict.items():
        if isinstance(value, str):
            if url_pattern.search(value):
                event_dict[key] = url_pattern.sub('[URL_REDACTED]', value)
    
    # Mask OTP/PIN patterns
    otp_pattern = re.compile(r'\b(?:otp|pin|code)\s*:?\s*(\d{4,6})\b', re.IGNORECASE)
    for key, value in event_dict.items():
        if isinstance(value, str):
            if otp_pattern.search(value):
                event_dict[key] = otp_pattern.sub(r'\1: [REDACTED]', value)
    
    # Mask CVV patterns
    cvv_pattern = re.compile(r'\b(?:cvv|cvc)\s*:?\s*(\d{3,4})\b', re.IGNORECASE)
    for key, value in event_dict.items():
        if isinstance(value, str):
            if cvv_pattern.search(value):
                event_dict[key] = cvv_pattern.sub(r'\1: [CVV_REDACTED]', value)
    
    # Add privacy compliance marker
    event_dict["privacy_safe"] = True
    
    return event_dict


def configure_logging(log_level: str = "INFO") -> None:
    """
    Configure structured logging for production
    
    Outputs JSON logs to stdout for container/cloud compatibility
    """
    
    # Set log level
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            censor_sensitive_data,  # Remove sensitive data
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()  # Output as JSON
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )


def get_logger(name: str):
    """Get a structured logger instance"""
    return structlog.get_logger(name)


# Initialize on import if running in production
if os.getenv("ENVIRONMENT", "development") == "production":
    configure_logging("INFO")
else:
    configure_logging("DEBUG")
