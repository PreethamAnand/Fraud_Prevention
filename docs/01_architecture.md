# System Architecture

## High-Level Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────┐   │
│  │   Web App    │  │  Mobile App  │  │  Browser Extension     │   │
│  │  (React/Next)│  │ (React Native)│  │   (WebExtension)      │   │
│  └──────────────┘  └──────────────┘  └────────────────────────┘   │
│         │                  │                      │                  │
│         └──────────────────┴──────────────────────┘                  │
│                            │                                          │
│                    HTTPS (JSON API)                                  │
└────────────────────────────┼────────────────────────────────────────┘
                             │
┌────────────────────────────┼────────────────────────────────────────┐
│                    API GATEWAY LAYER                                 │
│  ┌────────────────────────────────────────────────────────────┐    │
│  │  • Rate Limiting  • Input Validation  • Auth (JWT/API Key) │    │
│  │  • Consent Verification  • Request Logging                 │    │
│  └────────────────────────────────────────────────────────────┘    │
└────────────────────────────┼────────────────────────────────────────┘
                             │
┌────────────────────────────┼────────────────────────────────────────┐
│                   CORE ANALYSIS SERVICE                              │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                 Risk Analysis Orchestrator                    │  │
│  │         (Coordinates rules + LLM + scoring)                   │  │
│  └──────────────────────────────────────────────────────────────┘  │
│         │                        │                     │             │
│         ▼                        ▼                     ▼             │
│  ┌─────────────┐        ┌─────────────┐      ┌─────────────┐      │
│  │   Rules     │        │     LLM     │      │   Scoring   │      │
│  │   Engine    │        │  Reasoning  │      │   Engine    │      │
│  │             │        │    Layer    │      │             │      │
│  │ • Pattern   │        │ • OpenAI    │      │ • Weighted  │      │
│  │   matching  │        │ • Anthropic │      │   aggregate │      │
│  │ • Indicator │        │ • Azure     │      │ • Threshold │      │
│  │   extraction│        │   OpenAI    │      │   mapping   │      │
│  └─────────────┘        └─────────────┘      └─────────────┘      │
│                                                                       │
└───────────────────────────────────────────────────────────────────┘
                             │
┌────────────────────────────┼────────────────────────────────────────┐
│                   CONFIGURATION & DATA LAYER                         │
│                                                                       │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────┐  ┌──────────┐  │
│  │   Rules     │  │   Scoring    │  │   Advice   │  │  Audit   │  │
│  │   Config    │  │   Weights    │  │  Templates │  │   Log    │  │
│  │  (YAML)     │  │   (JSON)     │  │  (i18n)    │  │(Optional)│  │
│  └─────────────┘  └──────────────┘  └────────────┘  └──────────┘  │
│                                                                       │
└───────────────────────────────────────────────────────────────────┘
                             │
┌────────────────────────────┼────────────────────────────────────────┐
│                    EXTENSIBILITY ADAPTERS                            │
│                                                                       │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────┐  ┌──────────┐  │
│  │  Registry   │  │     UPI      │  │   Voice    │  │   Bank   │  │
│  │  Validator  │  │  Name Check  │  │ Transcript │  │ Confirm  │  │
│  │ (SEBI/RBI)  │  │   Adapter    │  │  Ingestion │  │  Adapter │  │
│  └─────────────┘  └──────────────┘  └────────────┘  └──────────┘  │
│         (Future feature hooks - plugin architecture)                │
└───────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

### Client Layer
- **Purpose**: User-facing interface for text input and result display
- **Responsibilities**:
  - Accept user-pasted text (chat logs, call summaries)
  - Explicit consent collection before analysis
  - Display risk results, scores, and advice
  - No background data access or scraping
- **Technologies**: React/Next.js (web), React Native (mobile), WebExtension API (browser)

### API Gateway
- **Purpose**: Security, validation, and request routing
- **Responsibilities**:
  - Rate limiting (per IP/user)
  - Input sanitization and size limits
  - Consent flag verification
  - Optional authentication (API keys for future B2B)
  - Request/response logging (metadata only)
- **Technologies**: FastAPI middleware, NGINX, or cloud API gateway

### Risk Analysis Service
- **Purpose**: Core fraud detection logic
- **Components**:
  1. **Rules Engine**: Deterministic pattern matching
  2. **LLM Reasoning**: AI-based contextual analysis
  3. **Scoring Engine**: Risk score aggregation and band assignment
- **Responsibilities**:
  - Normalize and preprocess input text
  - Extract fraud indicators via rules
  - Enhance analysis with LLM reasoning
  - Compute weighted risk score
  - Generate explanations and advice
- **Technologies**: Python (FastAPI), regex, LangDetect, LLM SDKs

### Configuration Layer
- **Purpose**: Externalized, version-controlled configuration
- **Components**:
  - `rules.yaml`: Pattern definitions and weights
  - `scoring.json`: Thresholds and band mappings
  - `advice.json`: Localized user guidance templates
  - Optional audit database (consent-gated)
- **Technologies**: YAML/JSON configs, Redis cache (optional), PostgreSQL (opt-in)

### Extensibility Adapters
- **Purpose**: Plugin points for future features
- **Examples**:
  - SEBI/RBI registry validation API
  - UPI name-match verification
  - Voice-to-text pipeline integration
  - Bank pre-transfer confirmation hooks
- **Design**: Interface-based adapters with feature flags

## Design Principles

1. **Privacy-First**: No data collection without explicit consent; default ephemeral processing
2. **Explainability**: Every risk score backed by cited evidence and reasoning
3. **Fail-Safe**: Rules-only fallback if LLM unavailable; graceful degradation
4. **Lightweight**: Fast response times (<1.5s p95); minimal dependencies
5. **Extensible**: Plugin architecture for future capabilities without core changes
6. **Localized**: Multi-language support for India (English, Hindi, regional)

## Security Considerations

- **No Surveillance**: User-initiated analysis only; no background monitoring
- **PII Protection**: Optional client-side redaction before server transmission
- **Rate Limiting**: Prevent abuse (100 requests/day per free user)
- **Audit Trail**: Optional anonymized logs with consent for model improvement
- **Secure Communication**: HTTPS only; no data stored in transit

## Scalability Path

- **MVP**: Single backend service, stateless, horizontally scalable
- **Phase 2**: Add Redis for caching, CDN for static assets
- **Phase 3**: Microservices split (rules service, LLM service, API gateway)
- **Phase 4**: Edge compute for low-latency regions; batch processing for analytics
