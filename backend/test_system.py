"""
Quick Test Script for Fraud Detection System
Run this to verify all components are working
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.rules_engine import FraudRulesEngine
from app.services.llm_service import LLMFraudAnalyzer
from app.services.scoring_service import ScoringService

print("🧪 Testing Fraud Detection System Components\n")
print("=" * 60)

# Test messages
test_messages = [
    {
        "name": "High Risk - RBI Scam",
        "text": "Hi, I am calling from RBI. Your account will be frozen in 1 hour. Pay Rs.999 via UPI to 9876543210 immediately. Don't inform your bank about this."
    },
    {
        "name": "High Risk - Investment Scam",
        "text": "Guaranteed 15% daily returns! No risk investment. Join our crypto mining pool. Pay registration fee of Rs.5000 today only."
    },
    {
        "name": "Medium Risk - Prize Scam",
        "text": "Congratulations! You have won Rs.1 lakh prize. Share your OTP and bank details to claim."
    },
    {
        "name": "Low Risk - Legitimate",
        "text": "Your HDFC Bank account ending 1234 has been credited with Rs.5000. Balance: Rs.25000. Call 18002586161 for queries."
    }
]

# Initialize services
print("\n1️⃣ Initializing Services...")
rules_engine = FraudRulesEngine()
llm_analyzer = LLMFraudAnalyzer()
scoring_service = ScoringService()

print(f"✅ Rules Engine: {rules_engine.get_rule_summary()['total_rules']} rules loaded")
print(f"✅ LLM Analyzer: {'Available' if llm_analyzer.is_available() else 'Not configured (rules-only mode)'}")
print(f"✅ Scoring Service: Initialized")

print("\n" + "=" * 60)

# Test each message
for i, test in enumerate(test_messages, 1):
    print(f"\n{i}. Testing: {test['name']}")
    print("-" * 60)
    print(f"Message: {test['text'][:80]}...")
    
    # Step 1: Rule evaluation
    matches, raw_score = rules_engine.evaluate(test['text'])
    print(f"\n📊 Rule Analysis:")
    print(f"   Raw Score: {raw_score}")
    print(f"   Matches: {len(matches)}")
    if matches:
        for match in matches[:3]:
            print(f"   • {match.rule_name} (weight: {match.weight}) - '{match.evidence}'")
    
    # Step 2: LLM analysis
    rule_matches_dict = [
        {
            "rule_id": m.rule_id,
            "rule_name": m.rule_name,
            "weight": m.weight,
            "category": m.category,
            "evidence": m.evidence
        }
        for m in matches
    ]
    
    llm_result = llm_analyzer.analyze(test['text'], rule_matches_dict)
    print(f"\n🤖 LLM Analysis:")
    print(f"   LLM Score: {llm_result.get('risk_score_llm', 0)}")
    print(f"   Reasoning: {llm_result.get('risk_reasoning', 'N/A')}")
    
    # Step 3: Final assessment
    assessment = scoring_service.assess(raw_score, rule_matches_dict, llm_result)
    print(f"\n🎯 Final Assessment:")
    print(f"   Risk Level: {assessment.risk_level.upper()}")
    print(f"   Risk Score: {assessment.risk_score}/100")
    print(f"   Rule Score: {assessment.rule_score}/100")
    print(f"   LLM Score: {assessment.llm_score}/100")
    print(f"   Confidence: {assessment.confidence}")
    print(f"   Indicators: {', '.join(assessment.detected_indicators[:3])}")
    
    print("\n" + "=" * 60)

print("\n✅ All tests completed successfully!")
print("\n💡 Next Steps:")
print("   1. Start backend: uvicorn app.main:app --reload")
print("   2. Start UI: streamlit run frontend/streamlit_app.py")
print("   3. Open http://localhost:8501 to test interactively")
