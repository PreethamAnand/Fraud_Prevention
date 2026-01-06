"""
Input Sanitization & Validation
Security utilities for user input
"""

import re
from typing import Optional, Tuple
import html


def sanitize_text_input(text: str, max_length: int = 10000) -> str:
    """
    Sanitize user text input
    - Remove control characters
    - HTML escape
    - Enforce length limits
    - Remove null bytes
    """
    if not text:
        return ""
    
    # Remove null bytes
    text = text.replace("\x00", "")
    
    # Remove other control characters except newlines and tabs
    text = re.sub(r'[\x00-\x08\x0B-\x0C\x0E-\x1F\x7F]', '', text)
    
    # HTML escape to prevent XSS if text is ever rendered
    text = html.escape(text)
    
    # Enforce maximum length
    if len(text) > max_length:
        text = text[:max_length]
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    return text


def validate_channel(channel: Optional[str]) -> Optional[str]:
    """Validate communication channel"""
    if not channel:
        return None
    
    valid_channels = ["phone", "whatsapp", "telegram", "email", "sms", "other"]
    channel = channel.lower().strip()
    
    return channel if channel in valid_channels else "other"


def validate_locale(locale: Optional[str]) -> str:
    """Validate locale code"""
    if not locale:
        return "IN"
    
    valid_locales = ["IN", "US", "UK", "OTHER"]
    locale = locale.upper().strip()
    
    return locale if locale in valid_locales else "OTHER"


def sanitize_organization_name(org: Optional[str]) -> Optional[str]:
    """Sanitize organization name"""
    if not org:
        return None
    
    # Remove special characters, keep alphanumeric and spaces
    org = re.sub(r'[^a-zA-Z0-9\s\-\.]', '', org)
    
    # Limit length
    org = org.strip()[:100]
    
    return org if org else None


def detect_suspicious_patterns(text: str) -> dict:
    """
    Detect obviously malicious input patterns
    Returns dict with is_suspicious and reasons
    """
    suspicious_indicators = []
    
    # Check for SQL injection attempts
    sql_patterns = [
        r'(\bUNION\b.*\bSELECT\b)',
        r'(\bDROP\b.*\bTABLE\b)',
        r'(;.*\bDELETE\b.*\bFROM\b)',
        r'(\'.*OR.*\'.*=.*\')',
    ]
    
    for pattern in sql_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            suspicious_indicators.append("sql_injection_pattern")
            break
    
    # Check for script injection
    script_patterns = [
        r'<script[^>]*>.*</script>',
        r'javascript:',
        r'onerror\s*=',
        r'onload\s*=',
    ]
    
    for pattern in script_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            suspicious_indicators.append("script_injection_pattern")
            break
    
    # Check for path traversal
    if re.search(r'\.\./|\.\.\\', text):
        suspicious_indicators.append("path_traversal_pattern")
    
    # Check for excessive special characters (possible obfuscation)
    special_char_ratio = len(re.findall(r'[^a-zA-Z0-9\s]', text)) / max(len(text), 1)
    if special_char_ratio > 0.5:
        suspicious_indicators.append("excessive_special_chars")
    
    # Check for null bytes
    if '\x00' in text:
        suspicious_indicators.append("null_byte_detected")
    
    return {
        "is_suspicious": len(suspicious_indicators) > 0,
        "indicators": suspicious_indicators,
        "risk_level": "high" if len(suspicious_indicators) >= 2 else "medium" if suspicious_indicators else "none"
    }


def validate_text_length(text: str, min_length: int = 10, max_length: int = 10000) -> Tuple[bool, Optional[str]]:
    """
    Validate text length with friendly error messages
    
    Args:
        text: Input text to validate
        min_length: Minimum required length
        max_length: Maximum allowed length
    
    Returns:
        (is_valid, error_message)
    """
    if not text:
        return False, "Empty text provided. Please enter a message to analyze."
    
    if len(text.strip()) < min_length:
        return False, f"Message too short. Please provide at least {min_length} characters for meaningful analysis."
    
    if len(text) > max_length:
        return False, (
            f"Message too long ({len(text)} characters). "
            f"Maximum allowed: {max_length} characters. "
            f"Please shorten your message or analyze in smaller parts."
        )
    
    return True, None


def check_abuse_patterns(text: str) -> Tuple[bool, Optional[str]]:
    """
    Check for abuse patterns in input
    
    Returns:
        (is_suspicious, reason)
    """
    # Check for repeated characters (possible spam/test abuse)
    if re.search(r'(.)\1{50,}', text):
        return True, "Repeated character spam detected"
    
    # Check for excessive URLs
    url_count = len(re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+])+', text))
    if url_count > 20:
        return True, f"Excessive URLs detected ({url_count})"
    
    # Check for binary/encoded data
    if re.search(r'[^\x20-\x7E\n\r\t]{100,}', text):
        return True, "Binary or encoded data detected"
    
    return False, None
