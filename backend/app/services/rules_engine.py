"""
Rule-Based Fraud Detection Engine with Explainability
Detects fraud indicators using regex patterns, confidence scoring, and explanation generation
"""

import re
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class PatternMatch:
    """Single pattern match within a rule"""
    pattern_index: int           # Which pattern in the rule matched
    matched_text: str            # The exact matched text
    start_pos: int               # Character position start
    end_pos: int                 # Character position end
    pattern_confidence: float    # Confidence of this pattern (0.0-1.0)


@dataclass
class RuleMatch:
    """Enhanced rule match with explainability"""
    rule_id: str
    rule_name: str
    weight: int
    severity: str                # critical, high, medium, low, info
    category: str
    confidence: float            # Overall confidence this rule indicates fraud (0.0-1.0)
    evidence: str                # Primary matched text
    matched_phrases: List[str]   # All matched phrases from this rule
    start_pos: int               # Primary match position
    end_pos: int                 # Primary match position
    pattern_matches: List[PatternMatch]  # Detailed pattern matches
    explanation: str             # User-facing explanation
    enabled: bool                # Whether this rule is enabled


class FraudRulesEngine:
    """Enhanced rule-based fraud detection engine with explainability and confidence scoring"""
    
    def __init__(self, config_dict: Optional[Dict[str, Any]] = None):
        """
        Initialize rules engine
        
        Args:
            config_dict: Loaded rules.yaml as dict (for production with governance)
                        If None, uses legacy hardcoded rules
        """
        self.config_dict = config_dict
        self.rules = self._initialize_rules()
        logger.info(f"Rules engine initialized with {len(self.rules)} rules")
    
    def _initialize_rules(self) -> List[Dict[str, Any]]:
        """
        Initialize rules from config or fallback to hardcoded
        
        Converts rules.yaml format to internal format with enhancements
        """
        if self.config_dict and "rules" in self.config_dict:
            # Production path: use configured rules with governance
            rules = []
            for rule_config in self.config_dict.get("rules", []):
                rule = {
                    "id": rule_config.get("rule_id"),
                    "name": rule_config.get("name"),
                    "category": rule_config.get("metadata", {}).get("category", "other"),
                    "weight": rule_config.get("base_weight", 20),
                    "severity": rule_config.get("metadata", {}).get("severity", "medium"),
                    "enabled": rule_config.get("metadata", {}).get("enabled", True),
                    "patterns": rule_config.get("patterns", []),
                    "confidence_multiplier": rule_config.get("confidence_multiplier", 1.0),
                    "explanation_template": rule_config.get("explanation_template", ""),
                    "min_pattern_matches": rule_config.get("min_pattern_matches", 1)
                }
                rules.append(rule)
            return rules
        else:
            # Fallback: legacy hardcoded rules
            return self._legacy_rules()
    
    @staticmethod
    def _legacy_rules() -> List[Dict[str, Any]]:
        """Legacy hardcoded rules for backward compatibility"""
        return [
            {
                "id": "guarantee_returns",
                "name": "Guaranteed Returns",
                "category": "guaranteed_returns",
                "weight": 30,
                "severity": "critical",
                "enabled": True,
                "confidence_multiplier": 0.95,
                "patterns": [{
                    "pattern": r"\b(guarantee(d)?|assured|no[-\s]?risk|fixed|(\d+)%\s*(daily|weekly|monthly)\s*(return|profit|interest))\b",
                    "flags": "IGNORECASE",
                    "confidence": 0.95,
                    "examples": ["guaranteed returns", "daily returns", "no risk"]
                }],
                "min_pattern_matches": 1,
                "explanation_template": "Guaranteed returns promise like '{matched}' is a fraud indicator"
            },
            {
                "id": "urgency_pressure",
                "name": "Urgency/Time Pressure",
                "category": "urgency_pressure",
                "weight": 25,
                "severity": "high",
                "enabled": True,
                "confidence_multiplier": 0.85,
                "patterns": [{
                    "pattern": r"\b(urgent|immediately|act\s+now|within\s+\d+\s*(minute|hour)s?|last\s+chance|hurry)\b",
                    "flags": "IGNORECASE",
                    "confidence": 0.80,
                    "examples": ["urgent", "act now", "last chance"]
                }],
                "min_pattern_matches": 1,
                "explanation_template": "Artificial urgency '{matched}' is used to pressure victims"
            },
            {
                "id": "impersonation_rbi",
                "name": "RBI Impersonation",
                "category": "impersonation_authority",
                "weight": 40,
                "severity": "critical",
                "enabled": True,
                "confidence_multiplier": 0.98,
                "patterns": [{
                    "pattern": r"\b(RBI|Reserve\s+Bank|SEBI|Income\s+Tax|Government)\b",
                    "flags": "IGNORECASE",
                    "confidence": 0.95,
                    "examples": ["RBI", "SEBI", "Government"]
                }],
                "min_pattern_matches": 1,
                "explanation_template": "Claiming to be '{matched}' is a major red flag"
            },
            {
                "id": "credential_theft",
                "name": "OTP/Credential Request",
                "category": "credential_theft",
                "weight": 45,
                "severity": "critical",
                "enabled": True,
                "confidence_multiplier": 0.99,
                "patterns": [{
                    "pattern": r"\b(OTP|PIN|password|CVV|card\s+details)\b",
                    "flags": "IGNORECASE",
                    "confidence": 0.98,
                    "examples": ["OTP", "PIN", "CVV"]
                }],
                "min_pattern_matches": 1,
                "explanation_template": "Never share '{matched}' with anyone"
            },
            {
                "id": "payment_request",
                "name": "Payment Request",
                "category": "payment_request",
                "weight": 30,
                "severity": "high",
                "enabled": True,
                "confidence_multiplier": 0.80,
                "patterns": [{
                    "pattern": r"\b(pay|send\s+money|transfer|UPI|bank\s+account|₹\s*\d+)\b",
                    "flags": "IGNORECASE",
                    "confidence": 0.70,
                    "examples": ["pay", "send money", "transfer"]
                }],
                "min_pattern_matches": 1,
                "explanation_template": "Money request '{matched}' should be verified"
            }
        ]
    
    def preprocess_text(self, text: str) -> str:
        """Normalize and preprocess input text"""
        if not text:
            return ""
        text = text.strip()
        text = re.sub(r'\s+', ' ', text)
        return text
    
    def _extract_matched_phrases(self, text: str, rule: Dict[str, Any]) -> Tuple[List[str], float]:
        """
        Extract all matched phrases for a rule and calculate confidence
        
        Returns:
            Tuple of (matched_phrases, average_confidence)
        """
        matched_phrases = []
        confidences = []
        
        patterns = rule.get("patterns", [])
        if not patterns:
            return matched_phrases, 0.0
        
        for pattern_config in patterns:
            pattern_str = pattern_config.get("pattern", "")
            pattern_conf = pattern_config.get("confidence", 0.8)
            
            try:
                pattern = re.compile(pattern_str, re.IGNORECASE)
                for match in pattern.finditer(text):
                    matched_phrases.append(match.group(0))
                    confidences.append(pattern_conf)
            except re.error as e:
                logger.warning(f"Regex error in rule {rule.get('id')}: {e}")
        
        # Calculate average confidence
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        avg_confidence = min(1.0, avg_confidence * rule.get("confidence_multiplier", 1.0))
        
        return matched_phrases, avg_confidence
    
    def _generate_explanation(self, rule: Dict[str, Any], matched_phrases: List[str]) -> str:
        """Generate user-facing explanation for a matched rule"""
        template = rule.get("explanation_template", "")
        
        if not template:
            return f"Matched fraud indicator: {rule.get('name')}"
        
        # Replace {matched} placeholder with first matched phrase
        if matched_phrases and "{matched}" in template:
            return template.replace("{matched}", f'"{matched_phrases[0]}"')
        
        return template
    
    def match_rules(self, text: str) -> Tuple[List[RuleMatch], int]:
        """
        Match text against all enabled rules and calculate score
        
        Returns:
            Tuple of (matched_rules, total_score)
        """
        if not text:
            return [], 0
        
        # Preprocess
        processed_text = self.preprocess_text(text)
        
        # Match all enabled rules
        all_matches: List[RuleMatch] = []
        total_score = 0
        
        for rule in self.rules:
            # Skip disabled rules
            if not rule.get("enabled", True):
                continue
            
            matched_phrases, confidence = self._extract_matched_phrases(processed_text, rule)
            
            # Only create match if we have matches and meet min requirement
            if matched_phrases and len(matched_phrases) >= rule.get("min_pattern_matches", 1):
                # Find first match position for context
                pattern = re.compile(rule["patterns"][0].get("pattern", ""), re.IGNORECASE)
                first_match = pattern.search(processed_text)
                
                match = RuleMatch(
                    rule_id=rule.get("id"),
                    rule_name=rule.get("name"),
                    weight=rule.get("weight", 20),
                    severity=rule.get("severity", "medium"),
                    category=rule.get("category"),
                    confidence=confidence,
                    evidence=matched_phrases[0],
                    matched_phrases=list(set(matched_phrases)),  # Deduplicate
                    start_pos=first_match.start() if first_match else 0,
                    end_pos=first_match.end() if first_match else 0,
                    pattern_matches=[],  # Detailed matches optional
                    explanation=self._generate_explanation(rule, matched_phrases),
                    enabled=True
                )
                
                all_matches.append(match)
                # Score contribution: weight * confidence
                total_score += int(rule.get("weight", 20) * confidence)
        
        # Sort by weight descending
        all_matches.sort(key=lambda m: m.weight, reverse=True)
        
        return all_matches, total_score
    
    def evaluate(self, text: str) -> Tuple[List[RuleMatch], int]:
        """
        Legacy method name for backward compatibility
        Evaluate text against all rules
        """
        return self.match_rules(text)
    
    def get_rule_summary(self) -> Dict[str, Any]:
        """Get summary of all rules"""
        return {
            "total_rules": len(self.rules),
            "enabled_rules": sum(1 for r in self.rules if r.get("enabled", True)),
            "categories": list(set(r.get("category") for r in self.rules if r.get("enabled", True))),
            "max_possible_score": sum(r.get("weight", 20) for r in self.rules if r.get("enabled", True)),
            "rules": [
                {
                    "id": r.get("id"),
                    "name": r.get("name"),
                    "severity": r.get("severity"),
                    "weight": r.get("weight"),
                    "enabled": r.get("enabled", True)
                }
                for r in self.rules
            ]
        }
    
    def get_rule_by_id(self, rule_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific rule by ID"""
        for rule in self.rules:
            if rule.get("id") == rule_id:
                return rule
        return None
    
    def enable_rule(self, rule_id: str) -> bool:
        """Enable a specific rule (hot reload capability)"""
        rule = self.get_rule_by_id(rule_id)
        if rule:
            rule["enabled"] = True
            logger.info(f"Rule {rule_id} enabled")
            return True
        return False
    
    def disable_rule(self, rule_id: str) -> bool:
        """Disable a specific rule (hot reload capability)"""
        rule = self.get_rule_by_id(rule_id)
        if rule:
            rule["enabled"] = False
            logger.info(f"Rule {rule_id} disabled")
            return True
        return False
