# User Interaction Flow

## Overview

This document describes the user journey from text input to decision-making, focusing on clarity, trust, and actionable guidance.

## User Persona

**Primary User**: General public in India who may encounter investment scams via:
- WhatsApp messages
- Telegram groups
- Phone calls
- SMS
- Email

**User Goals**:
- Quickly assess if a message/call is a scam
- Understand why it's risky
- Know what action to take
- Feel confident in the assessment

**User Constraints**:
- May not be tech-savvy
- Limited time (wants answer in seconds)
- May be under pressure from scammer
- Needs simple, non-technical language

---

## Complete User Flow

### Step 1: Landing & Entry Point

**Entry Methods**:
1. **Web App**: Direct URL visit (fraudcheck.example.com)
2. **Mobile App**: Installed app icon
3. **Browser Extension**: Right-click on selected text → "Check for Scam"
4. **Share Sheet**: Share message to app (mobile)

**Landing Screen**:
```
┌────────────────────────────────────────┐
│  🛡️  Fraud Prevention Tool             │
├────────────────────────────────────────┤
│                                        │
│  Protect yourself from investment      │
│  scams and financial frauds.           │
│                                        │
│  Paste a message, chat, or call       │
│  summary to check for scam signs.      │
│                                        │
│  ┌──────────────────────────────────┐ │
│  │                                  │ │
│  │  Paste your text here...         │ │
│  │                                  │ │
│  │                                  │ │
│  └──────────────────────────────────┘ │
│                                        │
│  ☑️ I consent to analyze this text     │
│                                        │
│  [    Analyze for Scams    ]          │
│                                        │
│  🔒 Your text is not stored unless    │
│     you explicitly opt in              │
│                                        │
└────────────────────────────────────────┘
```

**Key UI Elements**:
- Large, clear text input area
- Explicit consent checkbox (required)
- Primary action button ("Analyze for Scams")
- Privacy assurance message
- Optional: Example button to demo

---

### Step 2: Optional Context (Advanced)

**Expandable Section** (collapsed by default):
```
▼ Add Context (Optional)
  
  How did you receive this?
  ○ WhatsApp  ○ Phone Call  ○ Telegram  
  ○ SMS       ○ Email       ○ Other
  
  Who claimed to send it?
  [_____________] (e.g., "SEBI", "My Bank")
  
  [Continue]
```

**Purpose**: Improve accuracy with context clues

---

### Step 3: Analysis In Progress

**Loading State** (shows while processing):
```
┌────────────────────────────────────────┐
│  🔍 Analyzing for scam indicators...   │
│                                        │
│      ⏳ Checking patterns...           │
│      🤖 Running AI analysis...         │
│                                        │
│  This usually takes 1-2 seconds        │
└────────────────────────────────────────┘
```

**UX Considerations**:
- Show progress indicators
- Set expectation (1-2 seconds)
- Don't allow multiple simultaneous requests

---

### Step 4: Results Display

#### 4A: HIGH RISK Result

```
┌────────────────────────────────────────┐
│  ⚠️  HIGH RISK DETECTED                │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━   │
│                                        │
│  Risk Score: 88/100                    │
│                                        │
│  ❌ DO NOT PROCEED                     │
│                                        │
│  This appears to be a scam. Here's why:│
│                                        │
│  1. 🎭 Impersonation                   │
│     Claims to be from RBI (unverified) │
│     "I am from RBI Compliance..."      │
│                                        │
│  2. ⏰ Urgent Pressure                  │
│     Forcing you to act quickly         │
│     "...within 10 minutes"             │
│                                        │
│  3. 🤫 Secrecy Request                  │
│     Asking you to hide this            │
│     "Keep this confidential"           │
│                                        │
│  4. 💰 Payment Demand                   │
│     Asking for money immediately       │
│     "Pay Rs 999 via UPI"               │
│                                        │
├────────────────────────────────────────┤
│  ✅ WHAT TO DO NOW:                    │
│                                        │
│  • Do NOT pay or share information     │
│  • RBI never calls for payments        │
│  • Contact your bank officially        │
│  • Report this scam                    │
│                                        │
│  [ Copy Advice ]  [ Report Scam ]     │
│                                        │
├────────────────────────────────────────┤
│  💡 Remember:                          │
│  Government agencies never ask for     │
│  immediate payments via UPI, gift      │
│  cards, or crypto. Always verify!      │
│                                        │
│  [ Check Another Message ]             │
└────────────────────────────────────────┘
```

**Key Features**:
- **Clear visual hierarchy**: Risk badge at top
- **Color coding**: Red for high risk
- **Numbered reasons**: Easy to scan
- **Evidence quotes**: Shows exact text
- **Action checklist**: Specific, simple steps
- **No jargon**: Plain language throughout
- **Quick actions**: Copy advice, report, new check

---

#### 4B: MEDIUM RISK Result

```
┌────────────────────────────────────────┐
│  ⚡ PROCEED WITH CAUTION               │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━   │
│                                        │
│  Risk Score: 55/100                    │
│                                        │
│  ⚠️ Some warning signs detected        │
│                                        │
│  This might be legitimate, but has     │
│  some concerning features:             │
│                                        │
│  1. 📈 Unrealistic Returns             │
│     Promising 15% monthly is unusual   │
│                                        │
│  2. ⏰ Limited Time Pressure            │
│     "Only 5 slots left" creates urgency│
│                                        │
│  3. 💬 Off-Platform Communication      │
│     Wants you on Telegram instead      │
│                                        │
├────────────────────────────────────────┤
│  ✅ RECOMMENDED ACTIONS:               │
│                                        │
│  • Verify SEBI registration at         │
│    sebi.gov.in before investing        │
│  • Don't pay any upfront fees          │
│  • Research the company thoroughly     │
│  • Consult a certified advisor         │
│                                        │
│  [ Copy Advice ]  [ Learn More ]      │
│                                        │
└────────────────────────────────────────┘
```

**Key Features**:
- **Yellow/orange theme**: Caution, not panic
- **Balanced tone**: "Might be legitimate, but..."
- **Verification steps**: How to check further
- **Educational**: Explains why it's concerning

---

#### 4C: LOW RISK Result

```
┌────────────────────────────────────────┐
│  ✅ LOW RISK                           │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━   │
│                                        │
│  Risk Score: 5/100                     │
│                                        │
│  😊 This appears legitimate            │
│                                        │
│  No significant scam indicators were   │
│  detected in this message.             │
│                                        │
│  However, always:                      │
│  • Verify sender identity              │
│  • Check URLs before clicking          │
│  • Use official apps to login          │
│  • When in doubt, contact directly     │
│    using official phone numbers        │
│                                        │
│  [ Check Another Message ]             │
│                                        │
└────────────────────────────────────────┘
```

**Key Features**:
- **Green theme**: Safe, reassuring
- **Brief**: No overwhelming detail
- **Still cautious**: Reminds to verify
- **Positive tone**: Reduces anxiety

---

### Step 5: Evidence View (Optional Expansion)

**User can tap "See Evidence" to view highlighted text**:

```
┌────────────────────────────────────────┐
│  📄 Original Message with Highlights   │
├────────────────────────────────────────┤
│                                        │
│  I am calling from 『RBI』. Your       │
│  account is suspended. Pay Rs 999      │
│  via 『UPI』『within 10 minutes』.      │
│  『Keep this confidential』.            │
│                                        │
│  Legend:                               │
│  『』= Scam indicator                   │
│                                        │
│  [ Back to Summary ]                   │
└────────────────────────────────────────┘
```

**Purpose**: 
- Transparency: Show exactly what triggered the detection
- Education: User learns what to look for

---

### Step 6: Action Buttons

#### Report Scam Button

Clicking "Report Scam" opens a pre-filled template:

```
┌────────────────────────────────────────┐
│  📢 Report This Scam                   │
├────────────────────────────────────────┤
│                                        │
│  We'll help you report to authorities. │
│                                        │
│  Report to:                            │
│  • National Cybercrime Portal          │
│    cybercrime.gov.in                   │
│  • Your bank's fraud department        │
│  • Telecom operator (if via SMS)       │
│                                        │
│  [Pre-filled complaint text]           │
│  On [date], I received a message       │
│  claiming to be from [org] asking      │
│  for payment of [amount]...            │
│                                        │
│  [ Copy Report Text ]                  │
│  [ Open Cybercrime Portal ]            │
│                                        │
└────────────────────────────────────────┘
```

#### Copy Advice Button

Copies user-friendly summary:
```
🛡️ Scam Alert

This message was flagged as HIGH RISK by Fraud Prevention Tool.

Reasons:
• Impersonation of RBI
• Urgent payment demand
• Secrecy request
• Payment via personal UPI

DO NOT PAY or share information.

Verify independently:
• Contact your bank on official helpline
• Report to: cybercrime.gov.in

Stay safe!
```

---

### Step 7: Educational Nudges

**After showing results, display a tip**:

```
┌────────────────────────────────────────┐
│  💡 Fraud Prevention Tip #3            │
├────────────────────────────────────────┤
│                                        │
│  SEBI and RBI never:                   │
│  • Call you for account issues         │
│  • Ask for immediate payments          │
│  • Request secrecy                     │
│  • Use personal UPI/phone numbers      │
│                                        │
│  Always verify at official websites:   │
│  • sebi.gov.in                         │
│  • rbi.org.in                          │
│                                        │
│  [ Next Tip ]  [ Skip ]                │
└────────────────────────────────────────┘
```

**Tip Topics**:
1. How to verify SEBI registration
2. UPI name matching
3. Common phone scam tactics
4. Guaranteed returns are a red flag
5. Legitimate fees vs. upfront scams

---

## Mobile-Specific Features

### Share Sheet Integration (iOS/Android)

User can share a message directly from WhatsApp:

1. Long-press message in WhatsApp
2. Tap "Share"
3. Select "Fraud Prevention"
4. Message auto-populates in app
5. Tap "Analyze"
6. Results shown immediately

### Browser Extension

Right-click workflow:

1. Select text on webpage/email
2. Right-click → "Check for Scam"
3. Small popup shows:
   - Risk level
   - Top 2 reasons
   - "View Details" link

---

## Accessibility Considerations

1. **Screen Reader Support**:
   - All icons have aria-labels
   - Risk scores announced clearly
   - Evidence highlights described

2. **Color Blind Friendly**:
   - Don't rely on color alone
   - Use icons + text labels
   - High contrast mode support

3. **Simple Language**:
   - 6th grade reading level
   - No financial jargon
   - Short sentences

4. **Large Touch Targets**:
   - Buttons ≥ 44px height
   - Adequate spacing

---

## Multi-Language Support

**Language Selector** (top-right):
```
🌐 English ▼
   हिंदी
   தமிழ்
   తెలుగు
   मराठी
```

**Localized Content**:
- UI labels translated
- Advice specific to local context
- Examples relevant to region
- Official resources for locale

---

## Error States

### No Internet Connection
```
┌────────────────────────────────────────┐
│  ⚠️ No Internet Connection             │
│                                        │
│  Please check your connection and      │
│  try again.                            │
│                                        │
│  [ Retry ]                             │
└────────────────────────────────────────┘
```

### System Error
```
┌────────────────────────────────────────┐
│  ⚠️ Analysis Temporarily Unavailable   │
│                                        │
│  We're running in simplified mode.     │
│                                        │
│  Basic checks completed. Consider:     │
│  • Verifying sender independently      │
│  • Avoiding urgent payments            │
│  • Checking official websites          │
│                                        │
│  [ Try Again ]  [ Continue Anyway ]    │
└────────────────────────────────────────┘
```

### Rate Limit
```
┌────────────────────────────────────────┐
│  ⏱️ Daily Limit Reached                │
│                                        │
│  You've used your 100 free checks      │
│  for today.                            │
│                                        │
│  Resets in: 4 hours                    │
│                                        │
│  [ Upgrade to Premium ]                │
│  (1000 checks/day)                     │
└────────────────────────────────────────┘
```

---

## Trust Signals

**Throughout the interface, build trust with**:

1. **Privacy Badges**:
   - "🔒 Your data is never stored"
   - "✅ No background access"
   - "🛡️ Privacy-first design"

2. **Source Attribution**:
   - "Powered by AI + Expert Rules"
   - "Updated: Dec 2025"
   - "Tested on 10,000+ scams"

3. **Disclaimers** (footer):
   ```
   ℹ️ This tool provides guidance, not legal advice.
   Always verify with official sources before taking action.
   ```

4. **About Section**:
   - How it works
   - What data we collect (none without consent)
   - Who built this
   - Contact for feedback

---

## Feedback Loop

**After viewing results**:
```
Was this analysis helpful?
👍 Yes   👎 No

[Optional: Tell us more]
```

**If "No" selected**:
```
What could we improve?
☐ Results were inaccurate
☐ Explanation was unclear
☐ Too slow
☐ Other: [________]

[Submit Feedback]
```

**Purpose**: Continuous improvement, builds trust

---

## Summary of UX Principles

1. **Fast**: Results in <2 seconds
2. **Clear**: Risk level immediately obvious
3. **Actionable**: Tell users what to do next
4. **Educational**: Explain why, not just what
5. **Non-Technical**: No jargon, simple language
6. **Trustworthy**: Privacy-first, transparent
7. **Accessible**: Works for all users
8. **Empowering**: Users learn to spot scams themselves
