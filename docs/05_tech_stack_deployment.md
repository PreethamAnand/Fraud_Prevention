# Tech Stack and Deployment

## Overview

This document specifies the technology choices for building and deploying the fraud prevention MVP, with a focus on speed, cost-effectiveness, and scalability.

---

## Technology Stack

### Backend

#### Primary Framework: **FastAPI (Python 3.11+)**

**Why FastAPI:**
- Fast development and execution
- Native async support for LLM calls
- Automatic OpenAPI documentation
- Type hints with Pydantic for validation
- Easy JSON handling
- Large ecosystem for NLP/ML tasks

**Key Dependencies:**
```python
# requirements.txt
fastapi==0.109.0           # Web framework
uvicorn[standard]==0.27.0  # ASGI server
pydantic==2.5.0            # Data validation
python-dotenv==1.0.0       # Environment config

# NLP & Text Processing
langdetect==1.0.9          # Language detection
regex==2023.12.25          # Advanced regex
rapidfuzz==3.6.1           # Fuzzy matching

# LLM Integration
openai==1.10.0             # OpenAI API
anthropic==0.18.1          # Anthropic API (optional)

# Utilities
httpx==0.26.0              # HTTP client
redis==5.0.1               # Caching (optional)
pyyaml==6.0.1              # Config files

# Development
pytest==7.4.4              # Testing
black==24.1.1              # Code formatting
ruff==0.1.15               # Linting
```

**Alternative**: **Node.js with NestJS** if team has stronger JS expertise

---

### Frontend

#### Web App: **Next.js 14 (React)**

**Why Next.js:**
- Server-side rendering for SEO
- API routes for simple backend needs
- Built-in optimization
- Excellent TypeScript support
- Vercel deployment (free tier)

**Key Dependencies:**
```json
{
  "dependencies": {
    "next": "14.1.0",
    "react": "18.2.0",
    "react-dom": "18.2.0",
    "tailwindcss": "3.4.1",
    "lucide-react": "0.316.0",
    "zustand": "4.5.0"
  }
}
```

**Alternative**: **Vite + React** for simpler static sites

---

#### Mobile App: **React Native + Expo**

**Why React Native:**
- Code reuse with web (React)
- Fast development cycle
- Native share sheet integration
- Good performance
- Large community

**Key Features**:
- Share extension for WhatsApp/SMS
- Offline caching of results
- Push notifications (future)
- Biometric auth (future)

**Alternative**: **Flutter** for better performance

---

#### Browser Extension: **WebExtension API**

**Why WebExtension:**
- Works across Chrome, Firefox, Edge
- Simple right-click integration
- Can analyze selected text
- Lightweight

**Structure**:
```
extension/
├── manifest.json
├── background.js
├── content.js
├── popup.html
└── icons/
```

---

### AI/LLM Layer

#### Primary Provider: **OpenAI (GPT-4o-mini)**

**Configuration**:
```python
{
    "provider": "openai",
    "model": "gpt-4o-mini",
    "temperature": 0.3,
    "max_tokens": 500,
    "timeout": 5000,
    "structured_outputs": true  # JSON mode
}
```

**Cost** (as of Dec 2025):
- Input: $0.150 per 1M tokens
- Output: $0.600 per 1M tokens
- Avg cost per analysis: ~$0.001

**Fallback Provider**: Anthropic Claude 3 Haiku

**Future**: Self-hosted option with Llama 3.1 for cost reduction at scale

---

### Database & Storage

#### MVP (No Database)

**In-Memory Only** with optional Redis cache:
- No persistent storage by default
- Redis for:
  - Rate limiting
  - Prompt caching
  - Config caching

#### Phase 2: Optional Analytics DB

**PostgreSQL 15** for consented data:
```sql
-- Anonymized logs only
CREATE TABLE analysis_logs (
    id UUID PRIMARY KEY,
    timestamp TIMESTAMPTZ,
    risk_band VARCHAR(10),
    indicators TEXT[],
    locale VARCHAR(5),
    channel VARCHAR(20)
    -- NO text column
);
```

**Alternative**: **MongoDB** for flexible schema

---

### Configuration Management

#### Storage: **YAML + JSON Files**

```
config/
├── rules.yaml          # Rule patterns
├── scoring.json        # Weights and thresholds
├── prompts/
│   ├── system.txt
│   └── user_template.txt
└── advice/
    ├── en-IN.json
    ├── hi-IN.json
    └── ta-IN.json
```

**Version Control**: Git for config changes

**Hot Reload**: Watch files for updates without restart

---

### API Documentation

#### Tool: **Swagger UI (Auto-generated)**

FastAPI automatically generates:
- OpenAPI 3.0 spec
- Interactive docs at `/docs`
- ReDoc at `/redoc`

---

### Testing

#### Unit Tests: **pytest**

```python
# tests/test_rules.py
def test_urgency_detection():
    text = "Pay within 10 minutes!"
    result = rules_engine.analyze(text)
    assert any(hit.category == "urgency_pressure" 
               for hit in result.hits)
```

#### Integration Tests: **pytest + httpx**

```python
# tests/test_api.py
async def test_analyze_endpoint():
    response = await client.post("/v1/analyze", json={
        "text": "Test scam text",
        "options": {"consent": True}
    })
    assert response.status_code == 200
    assert response.json()["risk_band"] in ["low", "medium", "high"]
```

#### E2E Tests: **Playwright**

For frontend testing across browsers

---

### Monitoring & Logging

#### Structured Logging: **structlog**

```python
import structlog

logger = structlog.get_logger()
logger.info("analysis_completed", 
            risk_band="high", 
            latency_ms=850,
            request_id=request_id)
```

#### Error Tracking: **Sentry**

```python
import sentry_sdk

sentry_sdk.init(
    dsn="your-dsn",
    traces_sample_rate=0.1,
    environment="production"
)
```

#### Metrics: **Prometheus + Grafana**

Track:
- Request rate
- Latency (p50, p95, p99)
- Error rate
- LLM API cost
- Cache hit rate

---

## Development Setup

### Local Development

```bash
# Backend
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Add OPENAI_API_KEY to .env
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev

# Access
# Backend: http://localhost:8000
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
```

### Docker Setup

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    volumes:
      - ./config:/app/config
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  redis_data:
```

---

## Deployment Options

### Option 1: Cloud Run (Google Cloud) - **RECOMMENDED FOR MVP**

**Why:**
- Serverless, auto-scaling
- Pay per request
- Free tier: 2M requests/month
- Easy deployment
- Built-in HTTPS

**Setup:**
```bash
# Install gcloud CLI
gcloud auth login

# Deploy
gcloud run deploy fraud-prevention \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars OPENAI_API_KEY=your-key
```

**Cost Estimate**:
- 10,000 requests/day: ~$5/month
- 100,000 requests/day: ~$50/month

---

### Option 2: Vercel (Frontend) + Railway (Backend)

**Why:**
- Vercel excellent for Next.js
- Railway simple for backend APIs
- Both have free tiers
- Git-based deployment

**Setup:**
```bash
# Frontend (Vercel)
npm install -g vercel
vercel deploy

# Backend (Railway)
# Connect GitHub repo via Railway dashboard
# Set environment variables
# Auto-deploys on push
```

**Cost Estimate**:
- Free tier sufficient for MVP
- Paid: ~$20/month combined

---

### Option 3: AWS (Scalable Production)

**Architecture**:
- **API**: Lambda + API Gateway (serverless)
- **Frontend**: S3 + CloudFront (static hosting)
- **Cache**: ElastiCache Redis
- **Logs**: CloudWatch
- **DNS**: Route 53

**Cost Estimate**:
- Small scale: ~$50/month
- Medium scale (1M requests/month): ~$200/month

---

### Option 4: Self-Hosted (Cost-Optimized)

**For very high volume**:
- **VPS**: Hetzner, DigitalOcean ($20-50/month)
- **Kubernetes**: For multi-region
- **Self-hosted LLM**: Llama 3.1 on GPU instance

**Cost Savings**:
- Eliminate LLM API costs
- More control over infrastructure
- Requires DevOps expertise

---

## CI/CD Pipeline

### GitHub Actions Workflow

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pytest tests/

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: google-github-actions/setup-gcloud@v2
      - run: gcloud run deploy fraud-prevention --source .
```

---

## Performance Optimization

### Caching Strategy

```python
# Cache LLM prompts (save cost)
@cache(ttl=3600)
def get_system_prompt(locale: str) -> str:
    return load_prompt(f"prompts/system_{locale}.txt")

# Cache rule patterns
@cache(ttl=3600)
def load_rules() -> List[Rule]:
    return parse_yaml("config/rules.yaml")

# Cache scoring config
@cache(ttl=3600)
def get_scoring_config() -> ScoringConfig:
    return load_json("config/scoring.json")
```

### CDN for Static Assets

Use CloudFlare or similar for:
- Frontend assets
- Config files
- Public documentation

### Async LLM Calls

```python
# Parallel rules + LLM
async def analyze(text: str):
    rule_task = asyncio.create_task(run_rules(text))
    llm_task = asyncio.create_task(get_llm_analysis(text))
    
    rule_result, llm_result = await asyncio.gather(
        rule_task, 
        llm_task,
        return_exceptions=True
    )
    
    return combine_results(rule_result, llm_result)
```

---

## Security Measures

### API Security

1. **Rate Limiting**:
```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.post("/v1/analyze")
@limiter.limit("100/day")
async def analyze(request: Request):
    ...
```

2. **Input Validation**:
```python
class AnalysisRequest(BaseModel):
    text: str = Field(min_length=10, max_length=10000)
    options: Options
    
    @validator('text')
    def sanitize_text(cls, v):
        return v.strip()
```

3. **CORS**:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourfrontend.com"],
    allow_methods=["POST"],
    allow_headers=["Content-Type"]
)
```

4. **Secrets Management**:
   - Environment variables
   - AWS Secrets Manager / GCP Secret Manager
   - Never commit secrets to Git

---

## Recommended MVP Stack Summary

| Component | Technology | Reasoning |
|-----------|-----------|-----------|
| **Backend** | FastAPI (Python) | Fast dev, async, Python ecosystem |
| **Frontend** | Next.js (React) | SEO, easy deploy, modern |
| **LLM** | OpenAI GPT-4o-mini | Cost-effective, fast, reliable |
| **Database** | None (Redis optional) | Privacy-first, no persistence |
| **Deployment** | Google Cloud Run | Serverless, free tier, easy |
| **Monitoring** | Sentry + Cloud Logging | Error tracking, debugging |
| **CI/CD** | GitHub Actions | Free, integrated with repo |
| **Testing** | pytest + Playwright | Comprehensive coverage |

---

## Development Timeline

### Week 1-2: Core Backend
- [ ] FastAPI setup
- [ ] Rules engine implementation
- [ ] LLM integration
- [ ] Scoring logic
- [ ] Unit tests

### Week 3: API & Frontend Shell
- [ ] API endpoints
- [ ] OpenAPI docs
- [ ] Next.js setup
- [ ] Basic UI components
- [ ] Integration tests

### Week 4: Frontend Complete
- [ ] Results display
- [ ] Evidence highlighting
- [ ] Advice rendering
- [ ] Mobile responsive
- [ ] Accessibility

### Week 5: Polish & Deploy
- [ ] Error handling
- [ ] Loading states
- [ ] Copy/share features
- [ ] Deploy to Cloud Run
- [ ] E2E testing

### Week 6: Beta Testing
- [ ] User testing
- [ ] Bug fixes
- [ ] Performance tuning
- [ ] Documentation
- [ ] Launch

**Total MVP**: 6 weeks with 2 developers

---

## Cost Breakdown (Monthly)

### MVP Phase (1,000 users, 50,000 analyses/month)

| Item | Cost |
|------|------|
| Cloud Run (backend) | $10 |
| Vercel (frontend) | $0 (free tier) |
| OpenAI API | $50 |
| Sentry (error tracking) | $0 (free tier) |
| Domain + DNS | $2 |
| **Total** | **~$62/month** |

### Scale Phase (100,000 users, 5M analyses/month)

| Item | Cost |
|------|------|
| Cloud Run | $150 |
| Vercel Pro | $20 |
| OpenAI API | $5,000 |
| PostgreSQL | $50 |
| Redis | $30 |
| Monitoring | $50 |
| **Total** | **~$5,300/month** |

**Revenue Model** to offset:
- Freemium: 100 analyses/day free, $5/month premium
- B2B: Banks/fintech API access at $500-5000/month
- Ads (non-intrusive educational content)

---

## Next Steps

1. **Set up GitHub repo** with this structure
2. **Initialize backend** with FastAPI boilerplate
3. **Configure OpenAI API** with test key
4. **Implement rules engine** from rules.yaml
5. **Build API endpoint** per OpenAPI spec
6. **Create frontend** with Next.js
7. **Deploy MVP** to Cloud Run
8. **Gather beta feedback**
9. **Iterate and improve**

---

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Next.js Documentation](https://nextjs.org/docs)
- [OpenAI API Reference](https://platform.openai.com/docs)
- [Google Cloud Run Docs](https://cloud.google.com/run/docs)
- [React Native Setup](https://reactnative.dev/docs/environment-setup)
