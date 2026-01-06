"""
Environment Configuration & Validation
Validates required environment variables at startup
"""

import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv
from app.logging_config import get_logger

logger = get_logger(__name__)

# Load environment variables
load_dotenv()


class EnvironmentConfig:
    """Environment configuration with validation"""
    
    def __init__(self):
        self.environment = os.getenv("ENVIRONMENT", "development")
        
        # APP MODE: demo vs live (production launch control)
        self.app_mode = os.getenv("APP_MODE", "demo").lower()  # demo or live
        
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        self.llm_provider = os.getenv("LLM_PROVIDER", "openai").lower()
        self.enable_llm = os.getenv("ENABLE_LLM_REASONING", "true").lower() == "true"
        self.allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8501").split(",")
        self.redis_url = os.getenv("REDIS_URL")
        self.database_url = os.getenv("DATABASE_URL")
        
        # Rate limits - stricter in live mode
        if self.app_mode == "live":
            self.rate_limit_per_day = int(os.getenv("RATE_LIMIT_PER_DAY", "50"))  # Stricter
            self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))  # Stricter
            self.max_input_length = int(os.getenv("MAX_INPUT_LENGTH", "2000"))  # Enforce max
        else:
            self.rate_limit_per_day = int(os.getenv("RATE_LIMIT_PER_DAY", "100"))
            self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "20"))
            self.max_input_length = int(os.getenv("MAX_INPUT_LENGTH", "10000"))  # More lenient
        
        self.max_request_size = int(os.getenv("MAX_REQUEST_SIZE_KB", "100")) * 1024
        self.log_level = os.getenv("LOG_LEVEL", "INFO" if self.environment == "production" else "DEBUG")
        
        # Feature flags
        self.enable_caching = os.getenv("ENABLE_CACHING", "false").lower() == "true"
        self.enable_audit_logging = os.getenv("ENABLE_AUDIT_LOGGING", "false").lower() == "true"
        
        # Privacy controls (DPDP Act 2023 compliance)
        self.privacy_audit_mode = os.getenv("PRIVACY_AUDIT_MODE", "false").lower() == "true"
        self.enable_persistence = os.getenv("ENABLE_PERSISTENCE", "false").lower() == "true"
        self.hash_algorithm = os.getenv("HASH_ALGORITHM", "sha256")
        
        # Production safeguards
        self.enable_abuse_throttling = os.getenv("ENABLE_ABUSE_THROTTLING", "true" if self.app_mode == "live" else "false").lower() == "true"
        self.show_debug_info = os.getenv("SHOW_DEBUG_INFO", "false" if self.app_mode == "live" else "true").lower() == "true"
    
    def validate(self) -> Dict[str, Any]:
        """
        Validate configuration and return status
        Returns dict with validation results and warnings
        """
        status = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "degraded_mode": False
        }
        
        # Critical validations (block startup)
        if self.environment not in ["development", "staging", "production"]:
            status["valid"] = False
            status["errors"].append(f"Invalid ENVIRONMENT: {self.environment}")
        
        # LLM configuration warnings
        if self.enable_llm:
            if self.llm_provider == "openai" and not self.openai_api_key:
                status["warnings"].append("OPENAI_API_KEY not set - LLM features disabled")
                status["degraded_mode"] = True
            
            elif self.llm_provider == "anthropic" and not self.anthropic_api_key:
                status["warnings"].append("ANTHROPIC_API_KEY not set - LLM features disabled")
                status["degraded_mode"] = True
            
            elif self.llm_provider not in ["openai", "anthropic"]:
                status["warnings"].append(f"Unknown LLM_PROVIDER: {self.llm_provider}")
                status["degraded_mode"] = True
        
        # Optional feature warnings
        if self.enable_caching and not self.redis_url:
            status["warnings"].append("ENABLE_CACHING=true but REDIS_URL not set")
        
        if self.enable_audit_logging and not self.database_url:
            status["warnings"].append("ENABLE_AUDIT_LOGGING=true but DATABASE_URL not set")
        
        # Rate limit validation
        if self.rate_limit_per_minute > 100:
            status["warnings"].append(f"High rate limit: {self.rate_limit_per_minute}/min")
        
        return status
    
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.environment == "production"
    
    def is_live_mode(self) -> bool:
        """Check if running in live (public) mode"""
        return self.app_mode == "live"
    
    def is_demo_mode(self) -> bool:
        """Check if running in demo mode"""
        return self.app_mode == "demo"
    
    def has_llm_configured(self) -> bool:
        """Check if LLM is properly configured"""
        if not self.enable_llm:
            return False
        
        if self.llm_provider == "openai":
            return bool(self.openai_api_key)
        elif self.llm_provider == "anthropic":
            return bool(self.anthropic_api_key)
        
        return False
    
    def get_status_dict(self) -> Dict[str, Any]:
        """Get configuration status for health checks"""
        return {
            "environment": self.environment,
            "app_mode": self.app_mode,
            "live_mode": self.is_live_mode(),
            "llm_provider": self.llm_provider if self.enable_llm else "disabled",
            "llm_configured": self.has_llm_configured(),
            "degraded_mode": not self.has_llm_configured() and self.enable_llm,
            "caching_enabled": self.enable_caching and bool(self.redis_url),
            "audit_logging_enabled": self.enable_audit_logging and bool(self.database_url),
            "privacy_audit_mode": self.privacy_audit_mode,
            "data_persistence": self.enable_persistence,
            "dpdp_compliant": True,
            "rate_limits": {
                "per_day": self.rate_limit_per_day,
                "per_minute": self.rate_limit_per_minute
            },
            "max_input_length": self.max_input_length,
            "abuse_throttling": self.enable_abuse_throttling,
            "show_debug_info": self.show_debug_info
        }


# Singleton instance
config = EnvironmentConfig()


def validate_environment() -> None:
    """
    Validate environment configuration at startup
    Raises exception if critical validation fails
    """
    validation = config.validate()
    
    logger.info(
        "environment_validation",
        environment=config.environment,
        degraded_mode=validation["degraded_mode"],
        errors=validation["errors"],
        warnings=validation["warnings"]
    )
    
    # Log errors
    for error in validation["errors"]:
        logger.error("environment_error", message=error)
    
    # Log warnings
    for warning in validation["warnings"]:
        logger.warning("environment_warning", message=warning)
    
    # Fail startup if critical errors
    if not validation["valid"]:
        raise RuntimeError(f"Environment validation failed: {validation['errors']}")
    
    # Log successful validation
    if validation["degraded_mode"]:
        logger.warning(
            "startup_degraded_mode",
            message="Starting in degraded mode - some features disabled"
        )
    else:
        logger.info("environment_validated", message="All environment checks passed")
