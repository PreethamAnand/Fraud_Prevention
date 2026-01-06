"""
Market-ready Streamlit UI for the Fraud Prevention System
Includes onboarding, consent, explainability, and trust messaging.
Supports Live Mode and Demo Mode with appropriate UI adaptations.
"""

import streamlit as st
import requests
import os
from typing import Dict, Any, List


# Page configuration and base theme
st.set_page_config(
    page_title="Fraud Shield | Secure Analysis",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# API endpoint
API_URL = "http://localhost:8000/v1/analyze"
STATUS_URL = "http://localhost:8000/status"


# Fetch app mode from environment or backend
def get_app_mode() -> str:
    """Get current app mode (demo or live)"""
    # First check environment variable
    mode = os.getenv("APP_MODE", "").lower()
    if mode in ["demo", "live"]:
        return mode
    
    # Fallback: Query backend status endpoint
    try:
        response = requests.get(STATUS_URL, timeout=2)
        if response.ok:
            status_data = response.json()
            return status_data.get("app_mode", "demo")
    except Exception:
        pass
    
    return "demo"  # Default to demo mode


# Initialize app mode in session state
if "app_mode" not in st.session_state:
    st.session_state.app_mode = get_app_mode()


# ---------- Theming & Style ----------
st.markdown(
    """
<style>
    :root {
        --primary: #0F766E; /* teal */
        --danger: #DC2626;
        --warning: #D97706;
        --success: #15803D;
        --muted: #6B7280;
        --card: #0B1720;
    }

    /* Global look */
    .main {background: linear-gradient(135deg, #0B1720 0%, #0E1F2F 50%, #0B1720 100%); color: #E5E7EB;}
    section[data-testid="stSidebar"] > div {background: #0F172A; color: #E5E7EB;}
    .stTextArea textarea {background: #111827; color: #E5E7EB; border: 1px solid #1F2937;}
    .stSelectbox, .stTextInput input {background: #111827; color: #E5E7EB; border: 1px solid #1F2937;}
    .risk-badge {padding: 18px; border-radius: 14px; font-size: 22px; font-weight: 700; text-align: center;}
    .risk-high {background: rgba(220,38,38,0.15); border: 1px solid rgba(220,38,38,0.4); color: #FCA5A5;}
    .risk-medium {background: rgba(217,119,6,0.15); border: 1px solid rgba(217,119,6,0.4); color: #FBBF24;}
    .risk-low {background: rgba(21,128,61,0.15); border: 1px solid rgba(21,128,61,0.4); color: #86EFAC;}
    .timeline-step {border-left: 3px solid #1F2937; padding-left: 12px; margin-bottom: 12px;}
    .pill {display: inline-block; padding: 6px 10px; border-radius: 999px; background: #1F2937; color: #E5E7EB; margin: 4px 6px 4px 0;}
    .no-copy {user-select: none;}
    .small-muted {color: #9CA3AF; font-size: 13px;}
    .cta-card {background: #0F172A; border: 1px solid #1F2937; padding: 12px 14px; border-radius: 12px;}
    .warning-card {background: rgba(220,38,38,0.08); border: 1px solid rgba(220,38,38,0.35); color: #FCA5A5; padding: 12px; border-radius: 10px;}
    .info-card {background: rgba(14,165,233,0.08); border: 1px solid rgba(14,165,233,0.35); color: #BAE6FD; padding: 12px; border-radius: 10px;}
    .live-banner {background: rgba(220,38,38,0.12); border: 2px solid rgba(220,38,38,0.5); color: #FCA5A5; padding: 16px; border-radius: 12px; margin-bottom: 20px; font-weight: 600;}
    .demo-banner {background: rgba(217,119,6,0.12); border: 2px solid rgba(217,119,6,0.5); color: #FBBF24; padding: 16px; border-radius: 12px; margin-bottom: 20px; font-weight: 600;}
</style>
""",
    unsafe_allow_html=True,
)


# ---------- Helper components ----------
def render_header():
    is_live = st.session_state.app_mode == "live"
    
    left, right = st.columns([3, 1])
    with left:
        st.title("🛡️ Fraud Shield")
        st.markdown("Detect, explain, and act on fraud signals before money moves.")
        st.markdown("<span class='small-muted'>Built for fintech and banking workflows. Privacy-respecting. DPDP-ready.</span>", unsafe_allow_html=True)
    with right:
        status_color = "#DC2626" if is_live else "#D97706"
        status_text = "Live · Secure" if is_live else "Demo · Testing"
        st.markdown(f"""
        <div class='cta-card'>
            <div style='font-size:14px;color:#9CA3AF;'>Status</div>
            <div style='font-size:20px;font-weight:700;color:{status_color};'>🔴 {status_text}</div>
            <div class='small-muted'>LLM optional · Rules always on</div>
        </div>
        """, unsafe_allow_html=True)


def render_mode_banner():
    """Display banner based on app mode"""
    is_live = st.session_state.app_mode == "live"
    
    if is_live:
        st.markdown("""
        <div class='live-banner'>
            🔴 <strong>LIVE MODE</strong> · This is the production environment. 
            Stricter rate limits apply (50/day, 10/min). Input limited to 2000 characters.
            All analyses are logged for security purposes.
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class='demo-banner'>
            🟡 <strong>DEMO MODE</strong> · For testing and evaluation. 
            Relaxed limits (100/day, 20/min). Input up to 10000 characters.
            Use preset examples or paste your own messages.
        </div>
        """, unsafe_allow_html=True)


def render_sidebar_examples():
    """Show preset examples - only in demo mode"""
    is_live = st.session_state.app_mode == "live"
    
    with st.sidebar:
        if not is_live:
            st.header("🔎 Guided examples")
            st.caption("Start with a preset or paste your own.")
            examples = {
                "High · RBI Scam": "Hi, I am from RBI. Your account will be frozen in 1 hour. Pay Rs.999 via UPI now. Keep this confidential.",
                "High · Investment": "Guaranteed 15% daily returns! Join crypto pool. Pay Rs.5000 registration today only. Message on WhatsApp 99999.",
                "High · KYC": "Your KYC is suspended. Verify in 24h. Pay Rs.499 to avoid deactivation. Click bit.ly/kyc-verify.",
                "Medium": "Congratulations! You won Rs.1 lakh. Share bank details and OTP to claim.",
                "Low": "Your HDFC account ending 1234 credited Rs.5000 on 30-Dec-2025. For queries call 1800...",
            }
            for label, text in examples.items():
                if st.button(label, use_container_width=True):
                    st.session_state.example_text = text
            st.markdown("---")
        
        st.markdown("**Safety tips**")
        st.markdown("- Never share OTP, PIN, CVV, or passwords.\n- Verify via official apps/websites.\n- Use bank helpline numbers from your card, not messages.")


def risk_badge(risk_level: str, risk_score: int) -> None:
    risk = risk_level.upper()
    klass = {
        "HIGH": "risk-badge risk-high",
        "MEDIUM": "risk-badge risk-medium",
    }.get(risk, "risk-badge risk-low")
    icon = "⚠️" if risk == "HIGH" else ("⚡" if risk == "MEDIUM" else "✅")
    st.markdown(f"<div class='{klass}'>{icon} {risk} RISK · {risk_score}/100</div>", unsafe_allow_html=True)


def render_timeline(factors: List[Dict[str, Any]]) -> None:
    if not factors or len(factors) == 0:
        st.info("✅ No fraud indicators detected.")
        return
    
    for idx, f in enumerate(factors, 1):
        # Handle different field names from backend
        title = f.get('title') or f.get('label') or f.get('rule_name', 'Unknown')
        severity = f.get('severity', 'medium').title()
        evidence = f.get('evidence') or f.get('evidence_span', '')
        explanation = f.get('explanation', '')
        
        severity_color = {
            "High": "#EF4444",
            "Medium": "#F59E0B",
            "Low": "#10B981"
        }.get(severity, "#6B7280")
        
        st.markdown(
            f"""
            <div class='timeline-step' style='border-left: 4px solid {severity_color}'>
                <div style='color:#9CA3AF;font-size:12px;'>Step {idx} • {severity}</div>
                <div style='font-weight:700;color:#1F2937;'>{title}</div>
                <div class='small-muted'>📌 Evidence: "{evidence}"</div>
                <div class='small-muted'>💡 Why: {explanation}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_rule_vs_ai(result: Dict[str, Any]) -> None:
    # Match backend response field names
    rules_score = result.get("rules_score") or result.get("risk_score_rules") or result.get("rule_score") or 0
    llm_score = result.get("ai_score") or result.get("risk_score_llm") or result.get("llm_score") or 0
    degraded = result.get("degraded", False)
    mode = result.get("mode", "RULES_ONLY")
    
    cols = st.columns(3)
    cols[0].metric("📊 Rules Signal", f"{rules_score}/100")
    
    if llm_score > 0 and not degraded:
        cols[1].metric("🤖 AI Signal", f"{llm_score}/100", help="AI-based fraud detection")
    else:
        cols[1].metric("🤖 AI Signal", "N/A", help="AI disabled or unavailable")
    
    cols[2].metric("⚙️ Mode", "Rules + AI" if "PLUS" in mode else "Rules only")
    
    if degraded:
        st.warning("⚠️ AI unavailable; running in rules-only mode.")


def render_consent_section() -> bool:
    st.markdown("### Privacy & Consent")
    st.markdown(
        """
        - We process only the text you provide to assess fraud risk.\n
        - No OTP/PIN/CVV should ever be shared here.\n
        - Data is used solely for fraud analysis and is not sold or shared.\n
        - Compliant with DPDP principles: data minimization, purpose limitation, user consent, and deletion on request.
        """
    )
    return st.checkbox("I consent to analysis of the text for fraud detection", value=False)


def prevent_copy_note():
    st.markdown(
        """
        <div class='warning-card no-copy'>
            ⚠️ Safety: Do not copy/share these results publicly. Never share OTP, PIN, CVV, or passwords. Use official bank apps/sites to verify.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------- Main Layout ----------
render_header()
render_mode_banner()
render_sidebar_examples()

st.markdown("---")

# Check if in live mode
is_live = st.session_state.app_mode == "live"

# Onboarding tabs: Guided vs Manual
tab_guided, tab_manual = st.tabs(["Guided examples", "Manual input"])

with tab_guided:
    if is_live:
        st.info("🔴 Live mode: Example auto-fill is disabled for security. Please paste your message manually in the Manual input tab.")
        guided_text = ""
        g_channel = "whatsapp"
        g_claimed_org = ""
    else:
        st.markdown("Select an example on the left, tweak details, then analyze.")
        default_text = st.session_state.get("example_text", "")
        guided_text = st.text_area(
            "Message", value=default_text, height=160,
            placeholder="Pick an example from the left or paste here."
        )
        g_col1, g_col2 = st.columns(2)
        with g_col1:
            g_channel = st.selectbox("Channel", ["whatsapp", "sms", "call", "email", "telegram", "other"], index=0)
        with g_col2:
            g_claimed_org = st.text_input("Claimed organization", placeholder="e.g., RBI, HDFC, SEBI")

with tab_manual:
    st.markdown("Paste any chat, call summary, or email content.")
    max_chars = 2000 if is_live else 10000
    placeholder_text = f"Example: Hi, I am from RBI. Your account will be blocked. Pay Rs.999 immediately... (max {max_chars} characters)"
    manual_text = st.text_area(
        "Message", value=st.session_state.get("manual_text", ""), height=160,
        placeholder=placeholder_text,
        max_chars=max_chars
    )
    m_col1, m_col2 = st.columns(2)
    with m_col1:
        m_channel = st.selectbox("Channel", ["whatsapp", "sms", "call", "email", "telegram", "other"], index=0, key="manual_channel")
    with m_col2:
        m_claimed_org = st.text_input("Claimed organization", placeholder="e.g., RBI, HDFC, SEBI", key="manual_org")


# Choose source text (guided preferred if filled)
selected_text = guided_text or manual_text
selected_channel = g_channel if guided_text else m_channel
selected_claimed_org = g_claimed_org if guided_text else m_claimed_org

st.markdown("---")

consented = render_consent_section()
prevent_copy_note()

st.markdown("---")

analyze_col1, analyze_col2 = st.columns([1, 2])
with analyze_col1:
    analyze_btn = st.button("🔍 Analyze now", type="primary", use_container_width=True)
with analyze_col2:
    st.markdown("<span class='small-muted'>Processing happens locally against your configured backend. No external sharing.</span>", unsafe_allow_html=True)


def call_api(text: str, channel: str, claimed_org: str) -> Dict[str, Any]:
    payload = {
        "text": text,
        "context": {
            "channel": channel,
            "claimed_org": claimed_org or None,
        },
        "options": {
            "consent": True,
            "enable_llm": True,
            "store_result": False,
            "language": "en",
        },
    }
    response = requests.post(API_URL, json=payload, timeout=15)
    response.raise_for_status()
    return response.json()


def render_actions(result: Dict[str, Any]) -> None:
    """Render recommended actions from analysis result"""
    action = result.get("recommended_action", "")
    if isinstance(action, str) and action:
        st.markdown(f"- {action}")
    
    advice_list = result.get("advice") or []
    for item in advice_list[:5]:
        st.markdown(f"- {item}")


if analyze_btn:
    if not consented:
        st.error("Please provide consent to proceed.")
    elif not selected_text or len(selected_text.strip()) < 10:
        st.error("Please enter a message with at least 10 characters.")
    else:
        with st.spinner("Analyzing with rules + AI..."):
            try:
                result = call_api(selected_text, selected_channel, selected_claimed_org)

                st.markdown("---")
                # Match backend response field names
                risk_level = result.get("risk_level") or result.get("risk_band") or "LOW"
                risk_score = result.get("overall_risk_score") or result.get("risk_score") or 0
                risk_badge(risk_level.upper(), risk_score)

                # Results layout
                col_a, col_b = st.columns([2, 1])
                with col_a:
                    st.markdown("#### Timeline of red flags")
                    # Try multiple field names for timeline
                    timeline = result.get("timeline") or []
                    if not timeline:
                        factors = result.get("factors") or result.get("rule_matches") or []
                        timeline = factors
                    render_timeline(timeline)

                    st.markdown("#### Detection Analysis")
                    st.markdown("<div class='small-muted'>Shows combined rule and AI signal scores.</div>", unsafe_allow_html=True)
                    render_rule_vs_ai(result)
                    
                    # Show explanation
                    if result.get("explanation"):
                        st.markdown("##### Why was this flagged?")
                        st.markdown(result["explanation"])

                with col_b:
                    st.markdown("#### 🎯 Recommended Actions")
                    render_actions(result)
                    
                    # Show confidence level
                    if result.get("confidence"):
                        confidence = result["confidence"].upper()
                        confidence_emoji = "🟢" if confidence == "HIGH" else ("🟡" if confidence == "MEDIUM" else "🟠")
                        st.markdown(f"**Analysis Confidence:** {confidence_emoji} {confidence}")
                    
                    # Show detected indicators
                    if result.get("detected_indicators"):
                        st.markdown("**Fraud Indicators Found:**")
                        for ind in result.get("detected_indicators", [])[:5]:
                            st.markdown(f"  • {ind}")
                    
                    st.markdown("")
                    st.markdown("#### 🔒 Trust & Transparency")
                    st.markdown("- Signal scores computed from rule + AI analysis\n- We do not store raw messages by default\n- Always verify requests via official channels")

                # AI reasoning (only show in demo mode, hide in live for privacy)
                if not is_live and result.get("ai_reasoning"):
                    with st.expander("🤖 AI Reasoning (Demo Only)"):
                        st.markdown(result["ai_reasoning"])
                        if result.get("ai_indicators"):
                            st.markdown("**AI Detected Indicators:**")
                            for ind in result["ai_indicators"][:5]:
                                st.markdown(f"  • {ind}")

                # Rule matches (only show in demo mode)
                if not is_live and result.get("rule_matches"):
                    st.markdown("#### Rule Matches (Debug - Demo Only)")
                    for rule in result.get("rule_matches", [])[:5]:
                        st.markdown(f"**{rule.get('rule_name', 'Unknown')}** ({rule.get('category', 'N/A')})")
                        st.markdown(f"  - Evidence: {rule.get('evidence', 'N/A')}")
                        st.markdown(f"  - Weight: {rule.get('weight', 0)}/100")
                
                # Debug metadata (only in demo mode)
                if not is_live:
                    with st.expander("🔧 Debug Info (Demo Only)"):
                        st.json({
                            "request_id": result.get("request_id"),
                            "processing_time_ms": f"{result.get('processing_time_ms', 0):.2f}ms",
                            "mode": result.get("mode"),
                            "degraded": result.get("degraded", False),
                            "rules_score": result.get("rules_score"),
                            "ai_score": result.get("ai_score"),
                            "overall_risk_score": result.get("overall_risk_score"),
                            "confidence": result.get("confidence")
                        })

                # Disclaimer
                st.markdown("---")
                st.caption(
                    "⚖️ This tool provides preventive guidance, not legal/financial advice. Always verify via official channels."
                )

            except requests.exceptions.ConnectionError:
                st.error("Cannot connect to API. Ensure backend is running at http://localhost:8000")
                st.info("Run: cd backend && uvicorn app.main:app --reload")
            except requests.exceptions.HTTPError as http_err:
                st.error(f"API error: {http_err.response.status_code} - {http_err.response.text}")
            except Exception as e:
                st.error(f"Unexpected error: {e}")


# ---------- Footer ----------
st.markdown("---")
f1, f2, f3 = st.columns(3)
with f1:
    st.markdown("**Rule-based**")
    st.markdown("12+ governed rules, versioned configs, regex validation.")
with f2:
    st.markdown("**AI-augmented**")
    st.markdown("LLM optional; runs degraded mode if unavailable.")
with f3:
    st.markdown("**Privacy-first**")
    st.markdown("DPDP-aligned consent, no OTP/PIN/CVV collection.")

st.caption("Data is processed solely for fraud detection. Do not share secrets. Verify via official channels before acting.")
