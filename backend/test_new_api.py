"""
Test script for new API response schema v2.0
Tests timeline, mode, and enhanced scoring fields
"""

import requests
import json
from typing import Dict, Any


def test_api_response(text: str, enable_llm: bool = True) -> Dict[str, Any]:
    """Test the /v1/analyze endpoint with new schema"""
    
    url = "http://localhost:8000/v1/analyze"
    
    payload = {
        "text": text,
        "options": {
            "consent": True,
            "enable_llm": enable_llm,
            "store_result": False,
            "language": "en"
        }
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return None


def validate_response_schema(response: Dict[str, Any]) -> bool:
    """Validate that response matches new v2.0 schema"""
    
    required_fields = [
        "overall_risk_score",
        "risk_level",
        "rules_score",
        "ai_score",  # Can be null
        "mode",
        "timeline",
        "detected_indicators",
        "explanation",
        "recommended_action",
        "confidence",
        "rule_matches",
        "ai_reasoning",  # Can be null
        "ai_indicators",  # Can be null
        "degraded",
        "request_id",
        "processing_time_ms"
    ]
    
    print("\n🔍 Schema Validation:")
    missing_fields = []
    for field in required_fields:
        if field not in response:
            missing_fields.append(field)
            print(f"  ❌ Missing field: {field}")
        else:
            print(f"  ✅ Found field: {field}")
    
    if missing_fields:
        print(f"\n❌ Schema validation FAILED. Missing: {missing_fields}")
        return False
    
    print("\n✅ Schema validation PASSED")
    return True


def validate_timeline(timeline: list) -> bool:
    """Validate timeline structure"""
    
    print("\n🔍 Timeline Validation:")
    
    if not timeline:
        print("  ⚠️ Timeline is empty (OK for low risk)")
        return True
    
    required_timeline_fields = [
        "step_number",
        "indicator",
        "evidence",
        "severity",
        "explanation",
        "rule_id",
        "source"
    ]
    
    for idx, item in enumerate(timeline):
        print(f"\n  Step {idx + 1}:")
        for field in required_timeline_fields:
            if field not in item:
                print(f"    ❌ Missing field: {field}")
                return False
            else:
                print(f"    ✅ {field}: {item[field]}")
        
        # Validate severity
        if item["severity"] not in ["low", "medium", "high"]:
            print(f"    ❌ Invalid severity: {item['severity']}")
            return False
        
        # Validate source
        if item["source"] not in ["rules", "ai"]:
            print(f"    ❌ Invalid source: {item['source']}")
            return False
    
    print("\n✅ Timeline validation PASSED")
    return True


def display_results(response: Dict[str, Any]):
    """Display formatted results"""
    
    if not response:
        return
    
    print("\n" + "="*60)
    print("📊 FRAUD DETECTION RESULTS")
    print("="*60)
    
    # Overall score
    print(f"\n🎯 Overall Risk Score: {response['overall_risk_score']}%")
    print(f"   Risk Level: {response['risk_level']}")
    
    # Component scores
    print(f"\n📈 Component Scores:")
    print(f"   Rules Score: {response['rules_score']}%")
    print(f"   AI Score: {response['ai_score'] if response['ai_score'] is not None else 'N/A'}%")
    
    # Mode
    mode_emoji = "🤖" if response['mode'] == "RULES_PLUS_AI" else "🔧"
    print(f"\n{mode_emoji} Detection Mode: {response['mode']}")
    print(f"   Degraded: {'Yes ⚠️' if response['degraded'] else 'No ✅'}")
    
    # Timeline
    print(f"\n🚩 Timeline of Red Flags ({len(response['timeline'])} detected):")
    for item in response['timeline']:
        severity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
        source_emoji = {"rules": "📏", "ai": "🤖"}
        
        print(f"\n   Step {item['step_number']}: {item['indicator']}")
        print(f"      Severity: {severity_emoji.get(item['severity'], '⚪')} {item['severity'].upper()}")
        print(f"      Evidence: \"{item['evidence'][:80]}...\"" if len(item['evidence']) > 80 else f"      Evidence: \"{item['evidence']}\"")
        print(f"      Source: {source_emoji.get(item['source'], '❓')} {item['source']}")
    
    # Detected indicators summary
    print(f"\n🎯 Detected Indicators ({len(response['detected_indicators'])}):")
    for indicator in response['detected_indicators']:
        print(f"   • {indicator}")
    
    # AI reasoning
    if response['ai_reasoning']:
        print(f"\n🤖 AI Reasoning:")
        print(f"   {response['ai_reasoning']}")
    
    # Explanation
    print(f"\n💡 Explanation:")
    print(f"   {response['explanation']}")
    
    # Recommended action
    print(f"\n⚡ Recommended Action:")
    print(f"   {response['recommended_action']}")
    
    # Metadata
    print(f"\n📋 Metadata:")
    print(f"   Request ID: {response['request_id']}")
    print(f"   Processing Time: {response['processing_time_ms']:.2f}ms")
    print(f"   Confidence: {response['confidence'].upper()}")
    
    print("\n" + "="*60)


def main():
    """Run test cases"""
    
    print("🚀 Testing New API Response Schema v2.0\n")
    
    # Test cases
    test_cases = [
        {
            "name": "High Risk - RBI Scam",
            "text": "I am from RBI. Your account is suspended. Pay Rs 999 via UPI within 10 minutes or face legal action.",
            "enable_llm": True
        },
        {
            "name": "High Risk - Investment Scam",
            "text": "Guaranteed 50% returns in 30 days! Join now, only 2 spots left! WhatsApp me your bank details.",
            "enable_llm": True
        },
        {
            "name": "Medium Risk - Suspicious",
            "text": "Urgent! Your package is stuck. Pay customs fee of Rs 500 to +91-XXXXXXXXXX via UPI immediately.",
            "enable_llm": True
        },
        {
            "name": "Low Risk - Legitimate",
            "text": "Your credit card statement for December 2025 is available. Login to view details.",
            "enable_llm": True
        },
        {
            "name": "High Risk - Rules Only (LLM Disabled)",
            "text": "I am from RBI. Your account is suspended. Pay Rs 999 via UPI within 10 minutes.",
            "enable_llm": False
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'#'*60}")
        print(f"TEST CASE {i}: {test_case['name']}")
        print(f"{'#'*60}")
        print(f"\n📝 Input Text:")
        print(f"   \"{test_case['text'][:100]}...\"" if len(test_case['text']) > 100 else f"   \"{test_case['text']}\"")
        print(f"\n⚙️ LLM Enabled: {test_case['enable_llm']}")
        
        # Run test
        response = test_api_response(test_case['text'], test_case['enable_llm'])
        
        if response:
            # Validate schema
            schema_valid = validate_response_schema(response)
            
            # Validate timeline
            timeline_valid = validate_timeline(response.get('timeline', []))
            
            # Display results
            display_results(response)
            
            # Overall result
            if schema_valid and timeline_valid:
                print(f"\n✅ TEST CASE {i} PASSED")
            else:
                print(f"\n❌ TEST CASE {i} FAILED")
        else:
            print(f"\n❌ TEST CASE {i} FAILED - No response")
        
        print("\n" + "="*60)
        
        # Pause between tests
        if i < len(test_cases):
            input("\nPress Enter to continue to next test case...")
    
    print("\n🎉 All tests completed!")


if __name__ == "__main__":
    main()
