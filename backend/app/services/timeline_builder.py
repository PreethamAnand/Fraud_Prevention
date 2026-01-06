"""
Timeline Builder Module
Converts matched fraud rules into an ordered, grouped timeline of red flags
with human-readable explanations and safety guardrails.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple
from enum import Enum
import logging
import re
from collections import defaultdict

logger = logging.getLogger(__name__)


class SeverityLevel(str, Enum):
    """Severity levels for timeline events"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class TimelineEvent:
    """Single step in the timeline"""
    step_number: int
    indicator: str                      # Human-readable indicator name
    severity: SeverityLevel
    evidence: str                       # Sanitized text snippet
    explanation: str                    # Consumer-friendly explanation
    rule_ids: List[str]                 # Which rules contributed
    rule_names: List[str]               # Human names of rules
    source: str = "rules"               # "rules" or "ai"
    confidence: float = 1.0             # 0-1.0 confidence
    group_id: Optional[str] = None      # For grouped indicators
    additional_context: Optional[str] = None  # Extra info if needed
    
    def to_dict(self):
        """Convert to dictionary for JSON serialization"""
        return {
            "step_number": self.step_number,
            "indicator": self.indicator,
            "severity": self.severity.value,
            "evidence": self.evidence,
            "explanation": self.explanation,
            "source": self.source,
            "confidence": round(self.confidence, 2),
            "additional_context": self.additional_context
        }


@dataclass
class RuleMatch:
    """Input rule match (from rules engine)"""
    rule_id: str
    rule_name: str
    category: str
    severity_weight: int               # 15-35 range
    evidence: str                      # Raw matched text
    pattern_type: str                  # "urgency", "impersonation", etc.
    confidence: float = 0.95


@dataclass
class AIIndicator:
    """AI-detected indicator"""
    name: str
    category: str
    reasoning: str                     # Why AI thinks this is fraud
    confidence: float = 0.85


class IndicatorGrouper:
    """Groups related indicators into composite timeline steps"""
    
    # Define grouping rules - which patterns can be grouped together
    GROUPING_RULES = {
        "urgency_group": {
            "patterns": ["urgency_pressure", "deadline", "time_sensitive"],
            "composite_name": "Urgency and Time Pressure Tactics",
            "description_template": "Multiple urgency tactics detected: {details}"
        },
        "authority_group": {
            "patterns": ["impersonation_authority", "bank_impersonation", "government_claim"],
            "composite_name": "Authority Impersonation",
            "description_template": "Claims of official authority: {details}"
        },
        "payment_group": {
            "patterns": ["payment_request", "fee_before_service", "payment_method"],
            "composite_name": "Unsolicited Payment Request",
            "description_template": "Requests for immediate payment: {details}"
        },
        "verification_group": {
            "patterns": ["otp_request", "kyc_suspension", "account_verification"],
            "composite_name": "Credential/Verification Request",
            "description_template": "Requests for sensitive credentials: {details}"
        }
    }
    
    @staticmethod
    def get_group_for_pattern(pattern_type: str) -> Optional[str]:
        """Determine if a pattern belongs to a grouping category"""
        for group_id, rules in IndicatorGrouper.GROUPING_RULES.items():
            if pattern_type in rules["patterns"]:
                return group_id
        return None
    
    @staticmethod
    def should_group(matches: List[RuleMatch]) -> Dict[str, List[RuleMatch]]:
        """
        Determine which matches should be grouped together
        Returns dict of group_id -> list of matches
        """
        groups = defaultdict(list)
        ungrouped = []
        
        for match in matches:
            group_id = IndicatorGrouper.get_group_for_pattern(match.pattern_type)
            if group_id:
                groups[group_id].append(match)
            else:
                ungrouped.append(match)
        
        return dict(groups), ungrouped


class EvidenceSanitizer:
    """Sanitizes evidence to prevent leaking sensitive data"""
    
    # Patterns to redact
    REDACTION_PATTERNS = {
        "phone": r"\b\d{10,11}\b|\+91\d{10}\b",
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "account": r"\b\d{10,16}\b",  # Account/card numbers
        "otp": r"\b\d{4,6}\b",  # OTPs
        "pin": r"pin\s*=?\s*\d+",  # PINs (case-insensitive)
    }
    
    REDACTION_CHAR = "•"
    
    @classmethod
    def sanitize(cls, text: str, preserve_length: bool = True) -> str:
        """
        Sanitize evidence text by redacting sensitive data
        
        Args:
            text: Raw evidence text
            preserve_length: If True, keep redacted parts visible as dots
        
        Returns:
            Sanitized text safe for display
        """
        sanitized = text
        
        # Apply redactions
        for sensitive_type, pattern in cls.REDACTION_PATTERNS.items():
            if preserve_length:
                # Replace with dots of similar length
                sanitized = re.sub(
                    pattern,
                    lambda m: cls.REDACTION_CHAR * len(m.group(0)),
                    sanitized,
                    flags=re.IGNORECASE
                )
            else:
                # Replace with placeholder
                sanitized = re.sub(
                    pattern,
                    f"[{sensitive_type.upper()}]",
                    sanitized,
                    flags=re.IGNORECASE
                )
        
        # Truncate if too long
        max_length = 150
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length].rsplit(" ", 1)[0] + "..."
        
        return sanitized
    
    @classmethod
    def has_sensitive_data(cls, text: str) -> bool:
        """Check if text contains sensitive data"""
        for pattern in cls.REDACTION_PATTERNS.values():
            if re.search(pattern, text, flags=re.IGNORECASE):
                return True
        return False


class ExplanationGenerator:
    """Generates consumer-friendly explanations for timeline events"""
    
    EXPLANATIONS = {
        # Authority impersonation
        "impersonation_authority": (
            "Claims to represent government or official authority. "
            "Legitimate authorities don't contact you this way."
        ),
        "bank_impersonation": (
            "Claims to be from your bank or financial institution. "
            "Banks use official channels only."
        ),
        
        # Urgency tactics
        "urgency_pressure": (
            "Creates artificial urgency with tight deadlines. "
            "Scammers pressure you to act without thinking."
        ),
        "deadline": (
            "Threatens action if you don't respond immediately. "
            "This is a common scam tactic."
        ),
        
        # Payment requests
        "payment_request": (
            "Requests payment for unexpected services or fees. "
            "Verify legitimacy through official channels first."
        ),
        "fee_before_service": (
            "Asks for payment before providing a service. "
            "Legitimate services don't work this way."
        ),
        
        # Information requests
        "otp_request": (
            "Asks for OTP or PIN. "
            "No legitimate organization will ask for these."
        ),
        "kyc_suspension": (
            "Threatens account suspension or service denial. "
            "Used to panic you into sharing sensitive information."
        ),
        
        # Investment/returns
        "guaranteed_returns": (
            "Promises guaranteed or exceptionally high returns. "
            "No investment can guarantee returns."
        ),
        
        # Off-platform
        "off_platform": (
            "Directs you to communicate outside official channels. "
            "Scammers do this to avoid detection."
        ),
        
        # Crypto/lottery
        "cryptocurrency": (
            "Offers opportunities involving cryptocurrency. "
            "Many crypto scams target unsuspecting users."
        ),
        "lottery_scam": (
            "Claims you've won a lottery or prize. "
            "You can't win what you didn't enter."
        ),
        
        # Secrecy
        "secrecy": (
            "Asks you to keep the communication secret. "
            "Legitimate communications don't require secrecy."
        )
    }
    
    @classmethod
    def get_explanation(cls, category: str) -> str:
        """Get explanation for a rule category"""
        return cls.EXPLANATIONS.get(
            category,
            "This pattern is associated with fraudulent messages."
        )
    
    @classmethod
    def get_grouped_explanation(cls, categories: List[str], group_name: str) -> str:
        """Generate explanation for grouped indicators"""
        
        explanations = [cls.get_explanation(cat) for cat in categories]
        unique_explanations = list(dict.fromkeys(explanations))  # Remove duplicates
        
        if len(unique_explanations) == 1:
            return unique_explanations[0]
        
        # For grouped indicators, create summary
        if group_name == "Urgency and Time Pressure Tactics":
            return (
                "Multiple tactics are used to create artificial urgency and panic. "
                "Scammers do this so you act without thinking. "
                "Take time to verify before responding."
            )
        elif group_name == "Authority Impersonation":
            return (
                "The message claims to be from official authorities. "
                "Real authorities use official channels and don't threaten immediate action. "
                "Verify through official numbers/websites."
            )
        elif group_name == "Unsolicited Payment Request":
            return (
                "The message requests payment without proper justification. "
                "Check if the request is legitimate before paying. "
                "Use official payment methods only."
            )
        elif group_name == "Credential/Verification Request":
            return (
                "The message asks for sensitive information like OTP or PIN. "
                "Legitimate organizations never ask for these. "
                "Never share them with anyone."
            )
        
        return " ".join(unique_explanations[:2])


class TimelineBuilder:
    """Main timeline builder class"""
    
    # Map severity weights to levels
    SEVERITY_MAPPING = {
        35: SeverityLevel.HIGH,    # OTP/PIN requests, highest urgency
        30: SeverityLevel.HIGH,    # Guaranteed returns, payment requests
        25: SeverityLevel.HIGH,    # Authority impersonation, KYC threats
        20: SeverityLevel.MEDIUM,  # Urgency, fees, off-platform
        15: SeverityLevel.MEDIUM,  # Cryptocurrency, lottery
        10: SeverityLevel.LOW,     # Lower confidence patterns
    }
    
    def __init__(self, enable_grouping: bool = True, enable_sanitization: bool = True):
        """
        Initialize timeline builder
        
        Args:
            enable_grouping: Whether to group similar indicators
            enable_sanitization: Whether to sanitize evidence
        """
        self.enable_grouping = enable_grouping
        self.enable_sanitization = enable_sanitization
        self.timeline: List[TimelineEvent] = []
    
    def build(
        self,
        rule_matches: List[RuleMatch],
        ai_indicators: Optional[List[AIIndicator]] = None
    ) -> List[TimelineEvent]:
        """
        Build timeline from rule matches and optional AI indicators
        
        Args:
            rule_matches: List of matched rules from rules engine
            ai_indicators: Optional list of AI-detected indicators
        
        Returns:
            Ordered list of timeline events
        """
        self.timeline = []
        
        if not rule_matches and not ai_indicators:
            return []
        
        # Step 1: Build rule-based timeline
        rule_events = self._build_rule_timeline(rule_matches)
        
        # Step 2: Integrate AI indicators
        if ai_indicators:
            ai_events = self._build_ai_timeline(ai_indicators)
            rule_events.extend(ai_events)
        
        # Step 3: Sort and assign step numbers
        rule_events = self._order_timeline(rule_events)
        
        # Step 4: Assign step numbers
        for idx, event in enumerate(rule_events, 1):
            event.step_number = idx
        
        self.timeline = rule_events
        return self.timeline
    
    def _build_rule_timeline(self, rule_matches: List[RuleMatch]) -> List[TimelineEvent]:
        """Convert rule matches to timeline events with optional grouping"""
        
        if self.enable_grouping:
            return self._build_with_grouping(rule_matches)
        else:
            return self._build_without_grouping(rule_matches)
    
    def _build_with_grouping(self, rule_matches: List[RuleMatch]) -> List[TimelineEvent]:
        """Build timeline with indicator grouping"""
        
        events = []
        grouped, ungrouped = IndicatorGrouper.should_group(rule_matches)
        
        # Process grouped matches
        for group_id, matches in grouped.items():
            if len(matches) > 1:
                event = self._create_grouped_event(group_id, matches)
                events.append(event)
            else:
                # Single match in group - treat as ungrouped
                ungrouped.append(matches[0])
        
        # Process ungrouped matches
        for match in ungrouped:
            event = self._create_event(match)
            events.append(event)
        
        return events
    
    def _build_without_grouping(self, rule_matches: List[RuleMatch]) -> List[TimelineEvent]:
        """Build timeline without grouping"""
        return [self._create_event(match) for match in rule_matches]
    
    def _create_event(self, match: RuleMatch) -> TimelineEvent:
        """Create a single timeline event from a rule match"""
        
        # Determine severity
        severity = self.SEVERITY_MAPPING.get(match.severity_weight, SeverityLevel.MEDIUM)
        
        # Sanitize evidence
        evidence = match.evidence
        if self.enable_sanitization:
            evidence = EvidenceSanitizer.sanitize(evidence)
        
        # Generate explanation
        explanation = ExplanationGenerator.get_explanation(match.category)
        
        return TimelineEvent(
            step_number=0,  # Will be assigned later
            indicator=match.rule_name,
            severity=severity,
            evidence=evidence,
            explanation=explanation,
            rule_ids=[match.rule_id],
            rule_names=[match.rule_name],
            source="rules",
            confidence=match.confidence,
            group_id=None
        )
    
    def _create_grouped_event(self, group_id: str, matches: List[RuleMatch]) -> TimelineEvent:
        """Create a grouped timeline event from multiple similar matches"""
        
        grouping_rule = IndicatorGrouper.GROUPING_RULES[group_id]
        
        # Get highest severity among matches
        severities = [self.SEVERITY_MAPPING.get(m.severity_weight, SeverityLevel.MEDIUM) for m in matches]
        severity = SeverityLevel.HIGH if SeverityLevel.HIGH in severities else SeverityLevel.MEDIUM
        
        # Combine evidence
        evidences = []
        for match in matches:
            evidence = match.evidence
            if self.enable_sanitization:
                evidence = EvidenceSanitizer.sanitize(evidence)
            evidences.append(evidence)
        
        combined_evidence = " | ".join(evidences[:2])  # Show top 2 pieces of evidence
        
        # Get categories
        categories = [m.category for m in matches]
        
        # Generate grouped explanation
        explanation = ExplanationGenerator.get_grouped_explanation(categories, grouping_rule["composite_name"])
        
        # Calculate average confidence
        avg_confidence = sum(m.confidence for m in matches) / len(matches)
        
        return TimelineEvent(
            step_number=0,  # Will be assigned later
            indicator=grouping_rule["composite_name"],
            severity=severity,
            evidence=combined_evidence,
            explanation=explanation,
            rule_ids=[m.rule_id for m in matches],
            rule_names=[m.rule_name for m in matches],
            source="rules",
            confidence=avg_confidence,
            group_id=group_id,
            additional_context=f"Detected from {len(matches)} related patterns"
        )
    
    def _build_ai_timeline(self, ai_indicators: List[AIIndicator]) -> List[TimelineEvent]:
        """Convert AI indicators to timeline events"""
        
        events = []
        for indicator in ai_indicators:
            # Determine severity based on category (heuristic)
            if "impersonation" in indicator.category.lower():
                severity = SeverityLevel.HIGH
            elif "urgency" in indicator.category.lower():
                severity = SeverityLevel.MEDIUM
            else:
                severity = SeverityLevel.MEDIUM
            
            # AI explanation
            explanation = (
                f"AI-assisted insight: {indicator.reasoning} "
                "(This is additional pattern analysis; rule-based detections are primary indicators.)"
            )
            
            events.append(
                TimelineEvent(
                    step_number=0,
                    indicator=f"{indicator.name} (AI-assisted)",
                    severity=severity,
                    evidence="(Pattern analysis - no specific text)",
                    explanation=explanation,
                    rule_ids=[],
                    rule_names=[],
                    source="ai",
                    confidence=indicator.confidence,
                    additional_context="AI-detected pattern - supports rule-based findings"
                )
            )
        
        return events
    
    def _order_timeline(self, events: List[TimelineEvent]) -> List[TimelineEvent]:
        """
        Order timeline events by:
        1. Severity (HIGH > MEDIUM > LOW)
        2. Confidence (high > low)
        3. Source (rules > ai)
        """
        
        severity_order = {SeverityLevel.HIGH: 0, SeverityLevel.MEDIUM: 1, SeverityLevel.LOW: 2}
        source_order = {"rules": 0, "ai": 1}
        
        def sort_key(event: TimelineEvent) -> Tuple:
            return (
                severity_order.get(event.severity, 2),
                -event.confidence,  # Negative for descending order
                source_order.get(event.source, 2)
            )
        
        return sorted(events, key=sort_key)
    
    def to_dict(self) -> List[Dict]:
        """Convert timeline to list of dictionaries for JSON serialization"""
        return [event.to_dict() for event in self.timeline]
    
    def get_summary(self) -> Dict:
        """Get timeline summary statistics"""
        
        if not self.timeline:
            return {
                "total_events": 0,
                "high_severity_count": 0,
                "medium_severity_count": 0,
                "low_severity_count": 0,
                "rule_events": 0,
                "ai_events": 0,
                "grouped_events": 0,
                "average_confidence": 0
            }
        
        high_count = sum(1 for e in self.timeline if e.severity == SeverityLevel.HIGH)
        medium_count = sum(1 for e in self.timeline if e.severity == SeverityLevel.MEDIUM)
        low_count = sum(1 for e in self.timeline if e.severity == SeverityLevel.LOW)
        rule_count = sum(1 for e in self.timeline if e.source == "rules")
        ai_count = sum(1 for e in self.timeline if e.source == "ai")
        grouped_count = sum(1 for e in self.timeline if e.group_id is not None)
        avg_confidence = sum(e.confidence for e in self.timeline) / len(self.timeline)
        
        return {
            "total_events": len(self.timeline),
            "high_severity_count": high_count,
            "medium_severity_count": medium_count,
            "low_severity_count": low_count,
            "rule_events": rule_count,
            "ai_events": ai_count,
            "grouped_events": grouped_count,
            "average_confidence": round(avg_confidence, 2)
        }


# Convenience function
def build_timeline(
    rule_matches: List[RuleMatch],
    ai_indicators: Optional[List[AIIndicator]] = None,
    enable_grouping: bool = True,
    enable_sanitization: bool = True
) -> List[TimelineEvent]:
    """
    Convenience function to build a timeline
    
    Args:
        rule_matches: List of matched rules
        ai_indicators: Optional list of AI indicators
        enable_grouping: Whether to group similar indicators
        enable_sanitization: Whether to sanitize evidence
    
    Returns:
        Ordered list of timeline events
    """
    builder = TimelineBuilder(enable_grouping, enable_sanitization)
    return builder.build(rule_matches, ai_indicators)
