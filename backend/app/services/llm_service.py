"""
LLM-Powered Fraud Analysis Service
Uses OpenAI/Anthropic for advanced reasoning and explanation
Production-ready with logging and error handling
"""

import os
import json
from typing import Dict, List, Optional
from openai import OpenAI
# import anthropic  # Optional: uncomment when anthropic is installed
from app.logging_config import get_logger

logger = get_logger(__name__)


class LLMFraudAnalyzer:
    """LLM-powered fraud analysis and explanation"""
    
    def __init__(self):
        self.provider = os.getenv("LLM_PROVIDER", "openai").lower()
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY")
        
        # Initialize clients
        self.openai_client = None
        self.anthropic_client = None
        
        if self.provider == "openai" and self.openai_key:
            self.openai_client = OpenAI(api_key=self.openai_key)
            logger.info("llm_service_initialized", provider="openai")
        elif self.provider == "anthropic" and self.anthropic_key:
            try:
                import anthropic
                self.anthropic_client = anthropic.Anthropic(api_key=self.anthropic_key)
                logger.info("llm_service_initialized", provider="anthropic")
            except ImportError:
                logger.warning("anthropic_import_failed", message="Install with: pip install anthropic")
        else:
            logger.warning("llm_service_not_configured", provider=self.provider)
    
    def is_available(self) -> bool:
        """Check if LLM service is available"""
        if self.provider == "openai":
            return self.openai_client is not None
        elif self.provider == "anthropic":
            return self.anthropic_client is not None
        return False
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for fraud analysis"""
        return """You are a fraud detection expert specializing in Indian financial scams.
Analyze messages for investment scams, impersonation, KYC frauds, and financial threats.

Key fraud patterns to look for:
- Guaranteed returns or "no risk" investments
- Urgency and time pressure tactics
- Authority impersonation (RBI, SEBI, banks, government)
- Requests for money, OTP, PIN, or passwords
- Secrecy or confidentiality demands
- Account suspension or KYC threats
- Off-platform communication requests
- Fee-before-service schemes

Your analysis should be:
1. Clear and concise
2. Focused on specific fraud indicators
3. Actionable for everyday users
4. Culturally aware (Indian context: UPI, Aadhaar, PAN, etc.)

Output ONLY valid JSON with this structure:
{
  "risk_score_llm": <integer 0-100>,
  "risk_reasoning": "<1-2 sentence explanation>",
  "key_indicators": ["<list of fraud indicators>"],
  "action_advice": ["<3-5 actionable steps>"]
}"""
    
    def _get_user_prompt(self, text: str, rule_matches: List[Dict]) -> str:
        """Create user prompt with context"""
        rule_summary = ", ".join([m["rule_name"] for m in rule_matches[:5]]) if rule_matches else "None"
        
        return f"""Analyze this message for fraud:

Message:
\"\"\"{text}\"\"\"

Rule Engine Detected: {rule_summary}

Provide fraud assessment in JSON format."""
    
    def analyze_with_openai(self, text: str, rule_matches: List[Dict]) -> Optional[Dict]:
        """Analyze using OpenAI"""
        try:
            logger.debug("llm_request_started", provider="openai", text_length=len(text))
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": self._get_system_prompt()},
                    {"role": "user", "content": self._get_user_prompt(text, rule_matches)}
                ],
                temperature=0.3,
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            
            logger.debug(
                "llm_response_received",
                provider="openai",
                tokens_used=response.usage.total_tokens if hasattr(response, 'usage') else None
            )
            
            return result
        
        except Exception as e:
            logger.error("llm_request_failed", provider="openai", error=str(e))
            return None
        except Exception as e:
            print(f"OpenAI analysis error: {e}")
            return None
    
    def analyze_with_anthropic(self, text: str, rule_matches: List[Dict]) -> Optional[Dict]:
        """Analyze using Anthropic Claude"""
        try:
            response = self.anthropic_client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=500,
                temperature=0.3,
                system=self._get_system_prompt(),
                messages=[
                    {"role": "user", "content": self._get_user_prompt(text, rule_matches)}
                ]
            )
            
            # Extract JSON from response
            content = response.content[0].text
            # Try to find JSON in response
            start = content.find('{')
            end = content.rfind('}') + 1
            if start >= 0 and end > start:
                result = json.loads(content[start:end])
                return result
            
            return None
        
        except Exception as e:
            print(f"Anthropic analysis error: {e}")
            return None
    
    def analyze(self, text: str, rule_matches: List[Dict]) -> Dict:
        """
        Analyze text for fraud using LLM
        
        Returns:
            Dict with risk_score_llm, risk_reasoning, key_indicators, action_advice
        """
        if not self.is_available():
            # Fallback response when LLM not available
            return self._get_fallback_response(rule_matches)
        
        # Try analysis
        result = None
        if self.provider == "openai":
            result = self.analyze_with_openai(text, rule_matches)
        elif self.provider == "anthropic":
            result = self.analyze_with_anthropic(text, rule_matches)
        
        # Validate and return
        if result and self._validate_response(result):
            return result
        
        # Fallback if LLM fails
        return self._get_fallback_response(rule_matches)
    
    def _validate_response(self, response: Dict) -> bool:
        """Validate LLM response structure"""
        required_keys = ["risk_score_llm", "risk_reasoning", "key_indicators", "action_advice"]
        return all(key in response for key in required_keys)
    
    def _get_fallback_response(self, rule_matches: List[Dict]) -> Dict:
        """Fallback response when LLM unavailable"""
        num_matches = len(rule_matches)
        
        if num_matches >= 3:
            risk_score = 85
            reasoning = "Multiple fraud indicators detected including authority claims, urgency, and payment requests."
        elif num_matches >= 2:
            risk_score = 60
            reasoning = "Several suspicious patterns detected that are common in fraud attempts."
        elif num_matches >= 1:
            risk_score = 40
            reasoning = "Some fraud indicators present. Exercise caution."
        else:
            risk_score = 10
            reasoning = "No clear fraud indicators detected, but always verify authenticity."
        
        indicators = [m["rule_name"] for m in rule_matches[:5]]
        
        return {
            "risk_score_llm": risk_score,
            "risk_reasoning": reasoning,
            "key_indicators": indicators,
            "action_advice": [
                "Do not send money or share personal information",
                "Verify through official channels (bank helpline, official website)",
                "Report suspicious messages to cybercrime.gov.in",
                "Never share OTP, PIN, or passwords with anyone"
            ]
        }
