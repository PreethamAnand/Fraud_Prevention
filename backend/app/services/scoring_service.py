"""
Risk Scoring and Classification Service with Explainability
Aggregates rule scores and LLM scores into final risk assessment with detailed explanations
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from collections import Counter
import logging

logger = logging.getLogger(__name__)


@dataclass
class RiskAssessment:
    """Final risk assessment result with explainability"""
    risk_level: str  # "low", "medium", "high"
    risk_score: int  # 0-100
    rule_score: int
    llm_score: int
    detected_indicators: List[str]
    explanation: str
    recommended_action: str
    confidence: str  # "high", "medium", "low"
    explainability_data: Optional[Dict] = None  # Detailed explainability


class ExplainabilityGenerator:
    """Generate detailed explanations for fraud assessments"""
    
    @staticmethod
    def generate_narrative_explanation(
        matched_rules: List[Dict],
        risk_level: str
    ) -> str:
        """Generate natural language explanation of fraud indicators"""
        
        if not matched_rules:
            return "No specific fraud indicators detected."
        
        # Group by severity
        by_severity = {}
        for rule in matched_rules:
            severity = rule.get("severity", "medium")
            if severity not in by_severity:
                by_severity[severity] = []
            by_severity[severity].append(rule["rule_name"])
        
        # Build narrative
        if risk_level == "high":
            narrative = "🚨 CRITICAL FRAUD INDICATORS DETECTED:\n"
        elif risk_level == "medium":
            narrative = "⚠️ SUSPICIOUS PATTERNS DETECTED:\n"
        else:
            narrative = "✓ Low Risk - No major fraud indicators:\n"
        
        # Add critical/high severity issues
        if "critical" in by_severity:
            narrative += f"  • CRITICAL: {', '.join(by_severity['critical'][:2])}\n"
        if "high" in by_severity:
            narrative += f"  • HIGH: {', '.join(by_severity['high'][:2])}\n"
        
        return narrative
    
    @staticmethod
    def generate_severity_breakdown(matched_rules: List[Dict]) -> Dict[str, int]:
        """Count matched rules by severity"""
        breakdown = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "info": 0
        }
        
        for rule in matched_rules:
            severity = rule.get("severity", "medium")
            if severity in breakdown:
                breakdown[severity] += 1
        
        return breakdown
    
    @staticmethod
    def generate_recommended_actions(
        risk_level: str,
        matched_rules: List[Dict],
        llm_advice: Optional[List[str]] = None
    ) -> List[str]:
        """Generate risk-appropriate actions"""
        
        actions = []
        
        if risk_level == "high":
            actions = [
                "🛑 DO NOT send money or share personal information",
                "Block and report this sender immediately",
                "Verify through official channels (bank helpline, website)",
                "Report to cybercrime.gov.in if it involves financial fraud"
            ]
        elif risk_level == "medium":
            actions = [
                "⚠️ Verify sender identity through official channels",
                "Do not click unknown links or download attachments",
                "Never share OTP, PIN, CVV, or passwords",
                "Check official website/app for legitimate communications"
            ]
        else:
            actions = [
                "✓ Appears legitimate, but stay cautious",
                "For financial matters, always verify through official channels",
                "Never share sensitive information via chat or call",
                "When in doubt, contact the organization directly"
            ]
        
        # Enhance with LLM-specific advice if available
        if llm_advice:
            actions.extend(llm_advice[:2])
        
        return actions[:5]  # Return top 5 actions


class ScoringService:
    """Risk scoring and classification service"""
    
    def __init__(self):
        # Scoring weights
        self.rule_weight = 0.6
        self.llm_weight = 0.4
        
        # Risk thresholds
        self.low_threshold = 30
        self.medium_threshold = 60
        
        # Max raw score normalization
        self.max_raw_rule_score = 200  # Sum of all possible rule weights
    
    def normalize_rule_score(self, raw_score: int) -> int:
        """Normalize rule score to 0-100 scale"""
        # Apply saturation to prevent over-scoring
        saturation_point = 150
        if raw_score >= saturation_point:
            return 100
        
        return min(100, int((raw_score / saturation_point) * 100))
    
    def calculate_final_score(self, rule_score: int, llm_score: int) -> int:
        """
        Calculate weighted final score
        
        Args:
            rule_score: Normalized rule score (0-100)
            llm_score: LLM risk score (0-100)
        
        Returns:
            Final weighted score (0-100)
        """
        final = (rule_score * self.rule_weight) + (llm_score * self.llm_weight)
        return min(100, int(final))
    
    def classify_risk(self, score: int) -> str:
        """Classify risk level based on score"""
        if score < self.low_threshold:
            return "low"
        elif score < self.medium_threshold:
            return "medium"
        else:
            return "high"
    
    def determine_confidence(self, rule_matches: int, llm_available: bool) -> str:
        """Determine confidence level of assessment"""
        if llm_available and rule_matches >= 2:
            return "high"
        elif llm_available or rule_matches >= 1:
            return "medium"
        else:
            return "low"
    
    def generate_explanation(
        self, 
        risk_level: str, 
        indicators: List[str],
        llm_reasoning: str,
        rule_matches: int
    ) -> str:
        """Generate human-readable explanation"""
        
        if risk_level == "high":
            base = "⚠️ HIGH RISK - This message shows strong signs of fraud. "
        elif risk_level == "medium":
            base = "⚡ MEDIUM RISK - This message contains suspicious patterns. "
        else:
            base = "✓ LOW RISK - No clear fraud indicators detected, but remain cautious. "
        
        if indicators:
            indicator_text = ", ".join(indicators[:3])
            base += f"Detected: {indicator_text}. "
        
        if llm_reasoning:
            base += llm_reasoning
        
        return base
    
    def generate_action_recommendation(
        self, 
        risk_level: str,
        indicators: List[str],
        llm_advice: List[str]
    ) -> str:
        """Generate recommended action for user"""
        
        if risk_level == "high":
            base = "🛑 DO NOT PROCEED. "
            actions = [
                "Do not send money or share any information",
                "Block and report this sender immediately",
                "Verify through official channels only (bank helpline, official website)",
                "Report to cybercrime.gov.in"
            ]
        elif risk_level == "medium":
            base = "⚠️ PROCEED WITH CAUTION. "
            actions = [
                "Verify sender identity through official channels",
                "Do not click links or download attachments",
                "Never share OTP, PIN, or passwords",
                "Check for official communication on bank's website/app"
            ]
        else:
            base = "✓ Appears legitimate, but always verify. "
            actions = [
                "If money is involved, double-check through official channels",
                "Be cautious of any urgent requests",
                "Never share sensitive information via chat or call"
            ]
        
        # Use LLM advice if available and more specific
        if llm_advice and len(llm_advice) > 0:
            return base + " " + " • ".join(llm_advice[:3])
        
        return base + " • ".join(actions[:3])
    
    def assess(
        self,
        raw_rule_score: int,
        rule_matches: List[Dict],
        llm_result: Dict
    ) -> RiskAssessment:
        """
        Generate complete risk assessment
        
        Args:
            raw_rule_score: Raw score from rules engine
            rule_matches: List of matched rules
            llm_result: Result from LLM analysis
        
        Returns:
            RiskAssessment object
        """
        # Normalize rule score
        normalized_rule_score = self.normalize_rule_score(raw_rule_score)
        
        # Extract LLM score
        llm_score = llm_result.get("risk_score_llm", 0)
        
        # Calculate final score
        final_score = self.calculate_final_score(normalized_rule_score, llm_score)
        
        # Classify risk
        risk_level = self.classify_risk(final_score)
        
        # Collect indicators
        indicators = []
        for match in rule_matches:
            if match["rule_name"] not in indicators:
                indicators.append(match["rule_name"])
        
        # Add LLM indicators
        llm_indicators = llm_result.get("key_indicators", [])
        for indicator in llm_indicators:
            if indicator not in indicators and len(indicators) < 8:
                indicators.append(indicator)
        
        # Determine confidence
        llm_available = "risk_score_llm" in llm_result and llm_result["risk_score_llm"] > 0
        confidence = self.determine_confidence(len(rule_matches), llm_available)
        
        # Generate explanation
        explanation = self.generate_explanation(
            risk_level,
            indicators,
            llm_result.get("risk_reasoning", ""),
            len(rule_matches)
        )
        
        # Generate action recommendation
        action = self.generate_action_recommendation(
            risk_level,
            indicators,
            llm_result.get("action_advice", [])
        )
        
        return RiskAssessment(
            risk_level=risk_level,
            risk_score=final_score,
            rule_score=normalized_rule_score,
            llm_score=llm_score,
            detected_indicators=indicators,
            explanation=explanation,
            recommended_action=action,
            confidence=confidence
        )
