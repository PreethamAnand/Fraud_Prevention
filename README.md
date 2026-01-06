# Fraud Prevention System - MVP Design

## 🎯 Project Overview

A **privacy-first fraud detection system** that analyzes text messages, chat logs, and call summaries to detect investment scams and financial frauds **before** money is transferred. Designed for the Indian market with global adaptability.

### The Problem

People lose money daily to:
- WhatsApp/Telegram investment scams
- Phone call impersonation (RBI, SEBI, banks)
- "Guaranteed return" schemes
- Fake KYC/account suspension threats

These scams exploit **psychology, not technology** — users need a tool to **detect risk early and get actionable advice**.

---

## 🧠 Solution: Preventive Decision-Support Tool

### Key Features

✅ **Text Analysis**: Paste chat/message/call summary → Get instant risk assessment  
✅ **Multi-Layer Detection**: Rules engine + AI reasoning  
✅ **Explainable Results**: Shows WHY it's risky with evidence  
✅ **Actionable Advice**: Clear steps (don't pay, verify, report)  
✅ **Privacy-First**: No data storage without explicit consent  
✅ **Fast**: Results in <1.5 seconds  
✅ **India-Focused**: Patterns for SEBI, RBI, UPI, Aadhaar scams  

---

## 📦 Deliverables (Complete)

This repository contains **implementation-ready** documentation and code for:

1. ✅ **High-Level Architecture** ([docs/01_architecture.md](docs/01_architecture.md))
2. ✅ **Data Flow Diagrams** ([docs/02_data_flow.md](docs/02_data_flow.md))
3. ✅ **Rule Indicators & Patterns** ([config/rules.yaml](config/rules.yaml))
4. ✅ **Scoring System** ([config/scoring.json](config/scoring.json))
5. ✅ **AI Prompts & Safeguards** ([docs/03_ai_prompts_safeguards.md](docs/03_ai_prompts_safeguards.md))
6. ✅ **API Contract (OpenAPI)** ([api/openapi.yaml](api/openapi.yaml))
7. ✅ **User Interaction Flow** ([docs/04_user_interaction_flow.md](docs/04_user_interaction_flow.md))
8. ✅ **Tech Stack & Deployment** ([docs/05_tech_stack_deployment.md](docs/05_tech_stack_deployment.md))
9. ✅ **Privacy & Consent Plan** ([docs/06_privacy_consent_logging.md](docs/06_privacy_consent_logging.md))
10. ✅ **Extensibility Roadmap** ([docs/07_extensibility_production_evolution.md](docs/07_extensibility_production_evolution.md))

---

## 🏗️ System Architecture

```
┌─────────────────┐
│   Web/Mobile    │ ← User pastes text
│      Client     │
└────────┬────────┘
         │ HTTPS
         ▼
┌─────────────────┐
│  API Gateway    │ ← Rate limit, validation
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Risk Analysis   │
│   Service       │
│                 │
│ ┌─────┐ ┌─────┐│
│ │Rules│ │ LLM ││ ← Parallel processing
│ │Engine│ │ AI  ││
│ └─────┘ └─────┘│
│       │         │
│   ┌───┴───┐    │
│   │Scoring│    │
│   └───────┘    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Risk Report    │ ← High/Medium/Low + Advice
└─────────────────┘
```

### Core Components

1. **Rules Engine**: Pattern matching for known fraud indicators
2. **LLM Reasoning**: Contextual analysis via GPT-4o-mini/Claude
3. **Scoring Engine**: Weighted aggregation → Risk band
4. **Privacy Layer**: Ephemeral processing, no storage by default

---

## 🔍 How It Works

### Input
```
"I am from RBI. Your account is suspended. 
Pay Rs 999 via UPI within 10 minutes. 
Keep this confidential."
```

### Analysis

**Rules Engine detects**:
- 🎭 Impersonation: "from RBI" 
- ⏰ Urgency: "within 10 minutes"
- 🤫 Secrecy: "Keep this confidential"
- 💰 Payment: "Pay Rs 999 via UPI"

**LLM Reasoning**:
> "Authority impersonation + urgency + secrecy + UPI fee request match classic scam patterns. RBI never contacts individuals for payments."

**Scoring**: Rule score (95) × 0.6 + LLM score (90) × 0.4 = **93/100**

### Output
```json
{
  "risk_band": "high",
  "risk_score": 93,
  "factors": [
    {"label": "impersonation_authority", "weight": 25},
    {"label": "payment_request", "weight": 30},
    {"label": "urgency_pressure", "weight": 20},
    {"label": "secrecy_offplatform", "weight": 25}
  ],
  "advice": [
    "Do not pay or share information",
    "RBI never calls for payments",
    "Contact your bank via official helpline",
    "Report to cybercrime.gov.in"
  ]
}
```

---

## 🛠️ Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| **Backend** | FastAPI (Python 3.11) | Fast, async, type-safe |
| **Frontend** | Next.js 14 (React) | SEO, easy deploy |
| **AI/LLM** | OpenAI GPT-4o-mini | Cost-effective, reliable |
| **Deployment** | Google Cloud Run | Serverless, free tier |
| **Testing** | pytest, Playwright | Coverage + E2E |
| **Monitoring** | Sentry, Prometheus | Errors + metrics |

**No database** by default (privacy-first). Optional Redis for caching.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+ (for frontend)
- OpenAI API key

### Backend Setup

```bash
# Clone repo
git clone https://github.com/PreethamAnand/Fraud_Prevention.git
cd Fraud_Prevention

# Backend
cd backend
python -m venv venv
.\venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Configure
cp .env.example .env
# Add OPENAI_API_KEY to .env

# Run
uvicorn app.main:app --reload

# Visit http://localhost:8000/docs for API docs
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev

# Visit http://localhost:3000
```

---

## 📊 Project Structure

```
FRAUD_DETCT/
├── api/
│   └── openapi.yaml              # API specification
├── config/
│   ├── rules.yaml                # Detection patterns
│   ├── scoring.json              # Weights & thresholds
│   └── advice/
│       └── en-IN.json            # User advice templates
├── docs/
│   ├── 01_architecture.md
│   ├── 02_data_flow.md
│   ├── 03_ai_prompts_safeguards.md
│   ├── 04_user_interaction_flow.md
│   ├── 05_tech_stack_deployment.md
│   ├── 06_privacy_consent_logging.md
│   └── 07_extensibility_production_evolution.md
├── backend/                      # FastAPI implementation
│   ├── app/
│   │   ├── main.py
│   │   ├── models/
│   │   ├── services/
│   │   │   ├── rules_engine.py
│   │   │   ├── llm_analyzer.py
│   │   │   └── scoring_engine.py
│   │   └── api/
│   │       └── routes.py
│   ├── tests/
│   └── requirements.txt
├── frontend/                     # Next.js app
│   ├── app/
│   ├── components/
│   └── package.json
└── README.md                     # This file
```

---

## 🔐 Privacy & Security

### Privacy-First Design

✅ **No surveillance**: User-initiated analysis only  
✅ **Explicit consent**: Required before processing  
✅ **Ephemeral processing**: Default in-memory, no storage  
✅ **Optional logging**: Anonymized indicators only (with consent)  
✅ **PII redaction**: Optional client-side masking  
✅ **90-day retention**: Auto-delete stored data  
✅ **GDPR/DPDP compliant**: User rights respected  

See [docs/06_privacy_consent_logging.md](docs/06_privacy_consent_logging.md) for details.

---

## 📈 Roadmap

### Phase 1: MVP (Weeks 1-6) ← **Current**
- [x] Core backend with rules + LLM
- [x] Web frontend
- [x] Basic scoring
- [ ] Deploy to Cloud Run
- [ ] Beta testing (1,000 users)

### Phase 2: Enhanced (Months 2-3)
- [ ] SEBI/RBI registration verification
- [ ] Browser extension
- [ ] Hindi language support
- [ ] User accounts (optional)

### Phase 3: Multi-Channel (Months 4-6)
- [ ] Voice call analysis (speech-to-text)
- [ ] Mobile apps (iOS, Android)
- [ ] Image OCR (screenshot analysis)
- [ ] Regional languages

### Phase 4: Ecosystem (Months 7-12)
- [ ] Bank integration (pre-transfer warnings)
- [ ] B2B API for fintech
- [ ] Advanced analytics
- [ ] Revenue generation

See [docs/07_extensibility_production_evolution.md](docs/07_extensibility_production_evolution.md) for full roadmap.

---

## 🧪 Testing

### Run Tests

```bash
# Backend unit tests
cd backend
pytest tests/ -v

# Frontend tests
cd frontend
npm test

# E2E tests
npx playwright test
```

### Example Test Cases

✅ **High Risk**: RBI impersonation + urgency + payment  
✅ **Medium Risk**: Unrealistic returns + off-platform  
✅ **Low Risk**: Legitimate bank notification  
✅ **Edge Cases**: Empty text, very long text, special chars  

---

## 💰 Cost Estimate

### MVP (10,000 analyses/month)
- Cloud Run: $10/month
- OpenAI API: $10/month
- Total: **~$20/month**

### Scale (1M analyses/month)
- Infrastructure: $150/month
- OpenAI API: $1,000/month
- Total: **~$1,150/month**

Revenue models: Freemium, B2B API, non-intrusive ads.

---

## 🤝 Contributing

We welcome contributions! Please:

1. Read the [docs/](docs/) to understand the system
2. Check [issues](https://github.com/PreethamAnand/Fraud_Prevention/issues) for tasks
3. Fork, create a branch, submit PR
4. Follow code style (black, ruff for Python)

---

## 📄 License

MIT License - See [LICENSE](LICENSE) for details.

---

## 📧 Contact

- **Author**: Preetham Anand
- **GitHub**: [@PreethamAnand](https://github.com/PreethamAnand)
- **Project**: [Fraud_Prevention](https://github.com/PreethamAnand/Fraud_Prevention)

---

## 🙏 Acknowledgments

Built to protect people from financial scams. Inspired by real-world fraud cases affecting millions in India.

**Key Principles**:
- 🔒 Privacy first
- 📊 Explainability over black boxes
- 🚀 Speed and simplicity
- 💡 Empower users to spot scams themselves

---

## 📚 Documentation Index

1. [Architecture](docs/01_architecture.md) - System components and design
2. [Data Flow](docs/02_data_flow.md) - End-to-end processing pipeline
3. [Rules](config/rules.yaml) - 40+ fraud detection patterns
4. [Scoring](config/scoring.json) - Risk calculation methodology
5. [AI Prompts](docs/03_ai_prompts_safeguards.md) - LLM integration & safety
6. [API Spec](api/openapi.yaml) - RESTful API documentation
7. [User Flow](docs/04_user_interaction_flow.md) - UX design & wireframes
8. [Tech Stack](docs/05_tech_stack_deployment.md) - Implementation guide
9. [Privacy](docs/06_privacy_consent_logging.md) - Data protection policies
10. [Roadmap](docs/07_extensibility_production_evolution.md) - Future features

---

**Status**: ✅ MVP Design Complete | 🚧 Implementation In Progress

**Last Updated**: December 30, 2025
