"""
Configuration Governance System for Fraud Detection Platform

Features:
- Version management for rules and scoring configs
- Schema validation with backward compatibility
- Rule metadata and governance (author, created_at, severity, enable/disable)
- Rule confidence scoring
- Configuration hot-reloading
- Explainability layer improvements
"""

import re
import json
import yaml
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


# ===== ENUMS =====

class RuleSeverity(str, Enum):
    """Rule severity levels"""
    CRITICAL = "critical"      # Indicates high-confidence fraud
    HIGH = "high"              # Strong fraud indicators
    MEDIUM = "medium"          # Moderate fraud indicators
    LOW = "low"                # Weak fraud indicators
    INFO = "info"              # Informational patterns


class RuleCategory(str, Enum):
    """Rule categories for organization"""
    GUARANTEED_RETURNS = "guaranteed_returns"
    URGENCY_PRESSURE = "urgency_pressure"
    SECRECY_OFFPLATFORM = "secrecy_offplatform"
    IMPERSONATION_AUTHORITY = "impersonation_authority"
    PAYMENT_REQUEST = "payment_request"
    FEE_BEFORE_SERVICE = "fee_before_service"
    CREDENTIAL_THEFT = "credential_theft"
    ACCOUNT_THREAT = "account_threat"
    INVESTMENT_SCHEME = "investment_scheme"
    SUSPICIOUS_LINKS = "suspicious_links"
    INDIA_SPECIFIC = "india_specific"
    CHANNEL_SWITCH = "channel_switch"


# ===== DATACLASSES =====

@dataclass
class RulePattern:
    """Individual pattern within a rule"""
    pattern: str                    # Regex pattern
    flags: str = "IGNORECASE"       # Regex flags (IGNORECASE, MULTILINE, etc)
    confidence: float = 1.0         # Pattern confidence (0.0-1.0)
    examples: List[str] = None      # Example texts that match
    
    def __post_init__(self):
        if self.examples is None:
            self.examples = []
        # Validate regex at creation time (fail-fast)
        try:
            re.compile(self.pattern, self._parse_flags())
        except re.error as e:
            raise ValueError(f"Invalid regex pattern '{self.pattern}': {e}")
    
    @staticmethod
    def _parse_flags(flags_str: str = "IGNORECASE") -> int:
        """Convert flag string to re flag int"""
        flags = 0
        if "IGNORECASE" in flags_str:
            flags |= re.IGNORECASE
        if "MULTILINE" in flags_str:
            flags |= re.MULTILINE
        if "DOTALL" in flags_str:
            flags |= re.DOTALL
        return flags


@dataclass
class RuleMetadata:
    """Metadata for governance and tracking"""
    author: str                     # Who created/maintains the rule
    created_at: str                 # ISO format timestamp
    updated_at: Optional[str] = None # ISO format timestamp
    description: str = ""           # Human-readable description
    severity: RuleSeverity = RuleSeverity.MEDIUM
    category: RuleCategory = RuleCategory.SUSPICIOUS_LINKS
    enabled: bool = True            # Enable/disable flag
    review_status: str = "approved" # "draft", "pending_review", "approved", "deprecated"
    tags: List[str] = None          # Searchable tags
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []


@dataclass
class GovernedRule:
    """Production fraud detection rule with full governance"""
    rule_id: str                    # Unique identifier (e.g., "rbi_impersonation_v1")
    name: str                       # Human-readable name
    metadata: RuleMetadata
    patterns: List[RulePattern]     # Multiple patterns can match a rule
    base_weight: int                # Base weight (0-100)
    confidence_multiplier: float = 1.0  # Confidence score contribution
    min_pattern_matches: int = 1    # Minimum patterns that must match
    explanation_template: str = ""  # Template for user-facing explanations
    
    def __post_init__(self):
        # Validate base_weight
        if not (0 <= self.base_weight <= 100):
            raise ValueError(f"base_weight must be 0-100, got {self.base_weight}")
        if not (0.0 < self.confidence_multiplier <= 1.0):
            raise ValueError(f"confidence_multiplier must be 0.0-1.0, got {self.confidence_multiplier}")


@dataclass
class ConfigVersion:
    """Configuration versioning information"""
    version: str                    # Semantic version (e.g., "2.1.0")
    created_at: str                 # ISO format timestamp
    updated_at: Optional[str] = None
    description: str = ""
    backward_compatible: bool = True
    deprecated_in: Optional[str] = None  # Version in which this was deprecated
    replaces_version: Optional[str] = None  # Previous version it replaces


@dataclass
class RuleMatch:
    """Enhanced rule match with explainability"""
    rule_id: str
    rule_name: str
    category: str
    severity: str
    base_weight: int
    confidence: float               # Confidence this pattern indicates fraud
    matched_text: str               # Exact matched text
    start_pos: int                  # Character position in original text
    end_pos: int                    # Character position in original text
    pattern_index: int              # Which pattern matched
    explanation: str                # User-facing explanation


# ===== CONFIGURATION VALIDATOR =====

class ConfigValidator:
    """Validates rule and scoring configurations"""
    
    @staticmethod
    def validate_rule_version(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate rules.yaml structure and version compatibility"""
        errors = []
        
        # Check version format
        if "version" not in config:
            errors.append("Missing 'version' field")
        else:
            version = config.get("version", "")
            if not re.match(r"^\d+\.\d+\.\d+$", version):
                errors.append(f"Invalid version format '{version}', expected semantic version (e.g., 1.0.0)")
        
        # Check metadata
        if "metadata" not in config:
            errors.append("Missing 'metadata' section")
        else:
            meta = config.get("metadata", {})
            if "created_at" not in meta:
                errors.append("Missing metadata.created_at")
        
        # Check rules array
        if "rules" not in config:
            errors.append("Missing 'rules' array")
            return len(errors) == 0, errors
        
        rules = config.get("rules", [])
        if not isinstance(rules, list) or len(rules) == 0:
            errors.append("'rules' must be a non-empty array")
            return len(errors) == 0, errors
        
        # Validate each rule
        for idx, rule in enumerate(rules):
            rule_errors = ConfigValidator._validate_single_rule(rule, idx)
            errors.extend(rule_errors)
        
        return len(errors) == 0, errors
    
    @staticmethod
    def _validate_single_rule(rule: Dict[str, Any], idx: int) -> List[str]:
        """Validate a single rule definition"""
        errors = []
        prefix = f"rules[{idx}]"
        
        # Required fields
        required = ["rule_id", "name", "metadata", "patterns", "base_weight"]
        for field in required:
            if field not in rule:
                errors.append(f"{prefix}: Missing required field '{field}'")
        
        # Validate rule_id format
        if "rule_id" in rule:
            rule_id = rule["rule_id"]
            if not re.match(r"^[a-z0-9_]+$", rule_id):
                errors.append(f"{prefix}.rule_id: Invalid format (must be lowercase alphanumeric + underscore)")
        
        # Validate base_weight
        if "base_weight" in rule:
            weight = rule.get("base_weight")
            if not isinstance(weight, int) or not (0 <= weight <= 100):
                errors.append(f"{prefix}.base_weight: Must be integer 0-100, got {weight}")
        
        # Validate patterns
        if "patterns" in rule:
            patterns = rule.get("patterns", [])
            if not isinstance(patterns, list) or len(patterns) == 0:
                errors.append(f"{prefix}.patterns: Must be non-empty array")
            else:
                for pidx, pattern in enumerate(patterns):
                    try:
                        # Attempt to compile regex
                        if "pattern" in pattern:
                            re.compile(pattern.get("pattern", ""))
                    except re.error as e:
                        errors.append(f"{prefix}.patterns[{pidx}]: Invalid regex - {e}")
        
        # Validate metadata
        if "metadata" in rule:
            meta = rule.get("metadata", {})
            if "author" not in meta:
                errors.append(f"{prefix}.metadata: Missing 'author'")
            if "created_at" not in meta:
                errors.append(f"{prefix}.metadata: Missing 'created_at'")
        
        return errors
    
    @staticmethod
    def validate_scoring_version(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate scoring.json structure and weights"""
        errors = []
        
        # Check version
        if "version" not in config:
            errors.append("Missing 'version' field")
        else:
            version = config.get("version", "")
            if not re.match(r"^\d+\.\d+\.\d+$", version):
                errors.append(f"Invalid version format: {version}")
        
        # Check weights section
        if "weights" not in config:
            errors.append("Missing 'weights' section")
        else:
            weights = config.get("weights", {})
            
            # Validate weight values
            for key in ["rules_weight", "llm_weight"]:
                if key in weights:
                    val = weights.get(key)
                    if not isinstance(val, (int, float)) or not (0 <= val <= 1):
                        errors.append(f"weights.{key}: Must be 0.0-1.0, got {val}")
            
            # Check weights sum to reasonable value
            rules_w = weights.get("rules_weight", 0)
            llm_w = weights.get("llm_weight", 0)
            weight_sum = rules_w + llm_w
            if weight_sum > 0 and abs(weight_sum - 1.0) > 0.01:
                errors.append(f"weights must sum to ~1.0, got {weight_sum}")
        
        # Check thresholds
        if "thresholds" not in config:
            errors.append("Missing 'thresholds' section")
        else:
            thresholds = config.get("thresholds", {})
            for threshold_key, threshold_val in thresholds.items():
                if isinstance(threshold_val, dict):
                    if "min" not in threshold_val or "max" not in threshold_val:
                        errors.append(f"thresholds.{threshold_key}: Missing min/max")
        
        return len(errors) == 0, errors


# ===== CONFIGURATION LOADER =====

class ConfigLoader:
    """Loads and manages configuration files with versioning"""
    
    def __init__(self, config_dir: Path):
        self.config_dir = Path(config_dir)
        self.rules_config: Dict[str, Any] = {}
        self.scoring_config: Dict[str, Any] = {}
        self._load_all_configs()
    
    def _load_all_configs(self):
        """Load all configuration files"""
        self._load_rules_config()
        self._load_scoring_config()
        logger.info(f"Configuration loaded - Rules v{self.rules_version}, Scoring v{self.scoring_version}")
    
    def _load_rules_config(self):
        """Load and validate rules.yaml"""
        rules_path = self.config_dir / "rules.yaml"
        
        try:
            with open(rules_path, 'r') as f:
                self.rules_config = yaml.safe_load(f)
            
            # Validate
            valid, errors = ConfigValidator.validate_rule_version(self.rules_config)
            if not valid:
                logger.error(f"Rules configuration validation failed: {errors}")
                raise ValueError(f"Invalid rules.yaml: {'; '.join(errors)}")
            
            logger.info(f"Rules configuration loaded: v{self.rules_version}")
        
        except FileNotFoundError:
            raise FileNotFoundError(f"rules.yaml not found at {rules_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in rules.yaml: {e}")
    
    def _load_scoring_config(self):
        """Load and validate scoring.json"""
        scoring_path = self.config_dir / "scoring.json"
        
        try:
            with open(scoring_path, 'r') as f:
                self.scoring_config = json.load(f)
            
            # Validate
            valid, errors = ConfigValidator.validate_scoring_version(self.scoring_config)
            if not valid:
                logger.error(f"Scoring configuration validation failed: {errors}")
                raise ValueError(f"Invalid scoring.json: {'; '.join(errors)}")
            
            logger.info(f"Scoring configuration loaded: v{self.scoring_version}")
        
        except FileNotFoundError:
            raise FileNotFoundError(f"scoring.json not found at {scoring_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in scoring.json: {e}")
    
    @property
    def rules_version(self) -> str:
        """Get rules config version"""
        return self.rules_config.get("version", "unknown")
    
    @property
    def scoring_version(self) -> str:
        """Get scoring config version"""
        return self.scoring_config.get("version", "unknown")
    
    @property
    def rules(self) -> Dict[str, Any]:
        """Get rules configuration"""
        return self.rules_config
    
    @property
    def scoring(self) -> Dict[str, Any]:
        """Get scoring configuration"""
        return self.scoring_config
    
    def reload(self) -> Tuple[bool, List[str]]:
        """Reload configurations from disk (hot-reload)"""
        try:
            self._load_all_configs()
            return True, ["Configuration reloaded successfully"]
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Configuration reload failed: {error_msg}")
            return False, [error_msg]
    
    def get_config_summary(self) -> Dict[str, Any]:
        """Get summary of loaded configuration"""
        rules = self.rules_config.get("rules", [])
        enabled_rules = sum(1 for r in rules if r.get("metadata", {}).get("enabled", True))
        
        return {
            "rules_version": self.rules_version,
            "rules_count": len(rules),
            "enabled_rules": enabled_rules,
            "scoring_version": self.scoring_version,
            "weights": self.scoring_config.get("weights", {}),
            "loaded_at": datetime.now().isoformat()
        }


# ===== BACKWARD COMPATIBILITY =====

class ConfigMigrator:
    """Handle migrations between configuration versions"""
    
    @staticmethod
    def migrate_rules_v1_to_v2(old_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Migrate rules from v1.0.0 to v2.0.0 format
        
        v1.0.0 -> v2.0.0 changes:
        - Add metadata section with author, created_at
        - Normalize pattern structure
        - Add enabled/disabled flags
        """
        new_config = {
            "version": "2.0.0",
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "description": f"Migrated from v1.0.0 on {datetime.now().isoformat()}"
            },
            "rules": []
        }
        
        for rule in old_config.get("rules", []):
            new_rule = {
                "rule_id": rule.get("id") or rule.get("name", "").lower().replace(" ", "_"),
                "name": rule.get("name", ""),
                "metadata": {
                    "author": "system_migration",
                    "created_at": datetime.now().isoformat(),
                    "description": rule.get("description", ""),
                    "severity": "medium",
                    "enabled": True,
                    "review_status": "approved"
                },
                "patterns": rule.get("patterns", []),
                "base_weight": rule.get("weight", 20),
                "confidence_multiplier": 1.0
            }
            new_config["rules"].append(new_rule)
        
        logger.info(f"Migrated rules config from v1.0.0 to v2.0.0 ({len(new_config['rules'])} rules)")
        return new_config
    
    @staticmethod
    def migrate_scoring_v1_to_v2(old_config: Dict[str, Any]) -> Dict[str, Any]:
        """Migrate scoring from v1.0.0 to v2.0.0 format"""
        new_config = old_config.copy()
        new_config["version"] = "2.0.0"
        
        # Add metadata
        if "metadata" not in new_config:
            new_config["metadata"] = {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "description": "Migrated from v1.0.0"
            }
        
        logger.info("Migrated scoring config from v1.0.0 to v2.0.0")
        return new_config
