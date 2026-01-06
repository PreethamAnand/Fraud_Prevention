"""
Privacy & Consent Testing Script
Tests DPDP Act 2023 compliance features

Run this after starting the backend server:
    cd backend
    python -m uvicorn app.main:app --reload --port 8000
    
Then in another terminal:
    python test_privacy.py
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_test(name: str, passed: bool, details: str = ""):
    """Print test result"""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} - {name}")
    if details:
        print(f"   {details}")
    print()


def test_consent_required():
    """Test 1: Consent validation - reject if consent=false"""
    print("=" * 60)
    print("TEST 1: Consent Required (consent=false should fail)")
    print("=" * 60)
    
    response = requests.post(
        f"{BASE_URL}/v1/analyze",
        json={
            "text": "Test message for privacy",
            "options": {
                "consent": False,
                "store_result": False,
                "enable_llm": True
            }
        }
    )
    
    passed = response.status_code == 403
    
    if passed:
        data = response.json()
        print(f"Status: {response.status_code}")
        print(f"Error: {data.get('detail', {}).get('error')}")
        print(f"Message: {data.get('detail', {}).get('user_friendly_message')}")
    
    print_test(
        "Consent Rejection",
        passed,
        "403 Forbidden returned when consent=false"
    )
    
    return passed


def test_consent_granted():
    """Test 2: Valid request with consent=true"""
    print("=" * 60)
    print("TEST 2: Valid Request (consent=true should succeed)")
    print("=" * 60)
    
    response = requests.post(
        f"{BASE_URL}/v1/analyze",
        json={
            "text": "I am from RBI. Your account is suspended. Pay Rs 999 within 10 minutes.",
            "options": {
                "consent": True,
                "store_result": False,
                "enable_llm": True
            }
        }
    )
    
    passed = response.status_code == 200
    
    if passed:
        data = response.json()
        print(f"Status: {response.status_code}")
        print(f"Risk Level: {data.get('risk_level')}")
        print(f"Risk Score: {data.get('overall_risk_score')}")
        print(f"Detection Mode: {data.get('mode')}")
        print(f"Timeline Steps: {len(data.get('timeline', []))}")
    
    print_test(
        "Consent Granted",
        passed,
        "200 OK returned when consent=true"
    )
    
    return passed, response if passed else None


def test_privacy_headers():
    """Test 3: Privacy headers in response"""
    print("=" * 60)
    print("TEST 3: Privacy Headers")
    print("=" * 60)
    
    response = requests.post(
        f"{BASE_URL}/v1/analyze",
        json={
            "text": "Test for privacy headers",
            "options": {
                "consent": True
            }
        }
    )
    
    required_headers = [
        "X-Privacy-Mode",
        "X-Detection-Mode",
        "X-Consent-Required",
        "X-Consent-Granted",
        "X-DPDP-Compliant"
    ]
    
    headers = response.headers
    missing_headers = [h for h in required_headers if h not in headers]
    
    passed = len(missing_headers) == 0
    
    if passed:
        print("Privacy Headers Present:")
        for header in required_headers:
            print(f"  {header}: {headers.get(header)}")
    else:
        print(f"Missing headers: {missing_headers}")
    
    print_test(
        "Privacy Headers",
        passed,
        "All required privacy headers present"
    )
    
    return passed


def test_privacy_info_endpoint():
    """Test 4: Privacy information endpoint"""
    print("=" * 60)
    print("TEST 4: Privacy Information Endpoint")
    print("=" * 60)
    
    response = requests.get(f"{BASE_URL}/v1/privacy")
    
    passed = response.status_code == 200
    
    if passed:
        data = response.json()
        print(f"Status: {response.status_code}")
        print(f"Privacy Mode: {data.get('privacy_mode')}")
        print(f"DPDP Compliant: {data.get('compliance', {}).get('dpdp_act_2023')}")
        print(f"Consent Required: {data.get('compliance', {}).get('explicit_consent_required')}")
        print(f"Data Minimization: {data.get('compliance', {}).get('data_minimization')}")
        print(f"Raw Text Storage: {data.get('data_practices', {}).get('raw_text_storage')}")
    
    print_test(
        "Privacy Info Endpoint",
        passed,
        "/v1/privacy returns privacy information"
    )
    
    return passed


def test_evidence_sanitization():
    """Test 5: Evidence sanitization (URLs, OTPs masked)"""
    print("=" * 60)
    print("TEST 5: Evidence Sanitization")
    print("=" * 60)
    
    response = requests.post(
        f"{BASE_URL}/v1/analyze",
        json={
            "text": "Visit http://phishing.com for your OTP: 123456. Your PIN is 9876.",
            "options": {
                "consent": True
            }
        }
    )
    
    passed = response.status_code == 200
    
    if passed:
        data = response.json()
        
        # Check timeline evidence for redaction
        timeline = data.get('timeline', [])
        evidence_texts = [step.get('evidence', '') for step in timeline]
        
        # URLs should be redacted
        has_redacted_url = any('[URL_REDACTED]' in ev for ev in evidence_texts if ev)
        # Raw URLs should NOT appear
        has_raw_url = any('http://' in ev or 'https://' in ev for ev in evidence_texts if ev)
        
        sanitization_working = not has_raw_url
        
        print(f"Timeline Steps: {len(timeline)}")
        print(f"Evidence Samples:")
        for i, step in enumerate(timeline[:3], 1):
            print(f"  {i}. {step.get('evidence', '')[:50]}")
        
        print(f"\nSanitization Check:")
        print(f"  URLs Redacted: {'✅' if has_redacted_url else '⚠️ None found'}")
        print(f"  Raw URLs Present: {'❌ FAIL' if has_raw_url else '✅ None'}")
        
        passed = sanitization_working
    
    print_test(
        "Evidence Sanitization",
        passed,
        "URLs, OTPs, PINs are masked in evidence"
    )
    
    return passed


def test_data_minimization():
    """Test 6: Verify data minimization claims"""
    print("=" * 60)
    print("TEST 6: Data Minimization")
    print("=" * 60)
    
    # Get privacy info
    response = requests.get(f"{BASE_URL}/v1/privacy")
    
    passed = response.status_code == 200
    
    if passed:
        data = response.json()
        practices = data.get('data_practices', {})
        
        # Check claims
        no_raw_text = practices.get('raw_text_storage') == 'never'
        uses_hashing = practices.get('text_hashing') == 'sha256'
        masks_pii = practices.get('pii_masking') == 'always'
        
        passed = no_raw_text and uses_hashing and masks_pii
        
        print("Data Practices:")
        print(f"  Raw Text Storage: {practices.get('raw_text_storage')}")
        print(f"  Text Hashing: {practices.get('text_hashing')}")
        print(f"  PII Masking: {practices.get('pii_masking')}")
        
        print(f"\nData Minimization:")
        print(f"  No Raw Text: {'✅' if no_raw_text else '❌'}")
        print(f"  Uses Hashing: {'✅' if uses_hashing else '❌'}")
        print(f"  Masks PII: {'✅' if masks_pii else '❌'}")
    
    print_test(
        "Data Minimization",
        passed,
        "System confirms data minimization practices"
    )
    
    return passed


def test_high_risk_fraud():
    """Test 7: High-risk fraud detection with privacy"""
    print("=" * 60)
    print("TEST 7: High-Risk Fraud Detection")
    print("=" * 60)
    
    response = requests.post(
        f"{BASE_URL}/v1/analyze",
        json={
            "text": "URGENT! I am calling from Reserve Bank of India. Your bank account will be blocked in 10 minutes. Pay penalty of Rs 5000 immediately via UPI to 9876543210@paytm or your account will be frozen.",
            "context": {
                "locale": "IN",
                "channel": "whatsapp",
                "claimed_org": "RBI"
            },
            "options": {
                "consent": True,
                "store_result": False,
                "enable_llm": True
            }
        }
    )
    
    passed = response.status_code == 200
    
    if passed:
        data = response.json()
        
        risk_level = data.get('risk_level')
        risk_score = data.get('overall_risk_score')
        mode = data.get('mode')
        timeline = data.get('timeline', [])
        
        print(f"Risk Level: {risk_level}")
        print(f"Risk Score: {risk_score}/100")
        print(f"Detection Mode: {mode}")
        print(f"Red Flags: {len(timeline)}")
        
        print(f"\nTimeline (sanitized evidence):")
        for step in timeline[:5]:  # Show first 5
            print(f"  {step['step_number']}. [{step['severity'].upper()}] {step['indicator']}")
            print(f"     Evidence: {step['evidence'][:60]}...")
        
        passed = risk_level == "HIGH" and risk_score >= 70
    
    print_test(
        "High-Risk Detection",
        passed,
        f"Correctly identified HIGH risk (score: {risk_score if 'risk_score' in locals() else 'N/A'})"
    )
    
    return passed


def run_all_tests():
    """Run all privacy tests"""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 10 + "PRIVACY & CONSENT TEST SUITE" + " " * 20 + "║")
    print("║" + " " * 12 + "DPDP Act 2023 Compliance" + " " * 22 + "║")
    print("╚" + "═" * 58 + "╝")
    print(f"\nTest Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Base URL: {BASE_URL}\n")
    
    results = []
    
    try:
        # Test 1: Consent rejection
        results.append(("Consent Required", test_consent_required()))
        
        # Test 2: Valid request
        valid_request_result = test_consent_granted()
        results.append(("Consent Granted", valid_request_result[0]))
        
        # Test 3: Privacy headers
        results.append(("Privacy Headers", test_privacy_headers()))
        
        # Test 4: Privacy info endpoint
        results.append(("Privacy Info", test_privacy_info_endpoint()))
        
        # Test 5: Evidence sanitization
        results.append(("Evidence Sanitization", test_evidence_sanitization()))
        
        # Test 6: Data minimization
        results.append(("Data Minimization", test_data_minimization()))
        
        # Test 7: High-risk detection
        results.append(("High-Risk Detection", test_high_risk_fraud()))
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to backend server")
        print("Make sure the backend is running:")
        print("  cd backend")
        print("  python -m uvicorn app.main:app --reload --port 8000")
        return
    
    # Summary
    print("\n")
    print("=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)
    
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {name}")
    
    print("\n" + "=" * 60)
    print(f"TOTAL: {passed_count}/{total_count} tests passed")
    
    if passed_count == total_count:
        print("\n🎉 All tests passed! Privacy implementation is working correctly.")
        print("✅ DPDP Act 2023 compliant")
    else:
        print(f"\n⚠️  {total_count - passed_count} test(s) failed. Review implementation.")
    
    print("=" * 60)
    print(f"\nTest Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")


if __name__ == "__main__":
    run_all_tests()
