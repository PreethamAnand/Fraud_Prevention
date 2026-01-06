# Production Deployment Plan

This plan targets a small-scale public launch with a FastAPI backend and a Streamlit frontend deployed separately. No database is required initially.

## 1) Backend (FastAPI) deployment

- **Container build**
  - Context: `backend/`
  - Dockerfile: `backend/Dockerfile`
  - Build: `docker build -t fraud-backend:latest backend`
- **Railway** (simple, HTTPS managed)
  - Create new service → Deploy Dockerfile
  - Set PORT env to `8000` (Railway sets `PORT`, so use `${PORT}` in start command if needed)
  - Add env vars (see checklist)
- **Fly.io** (edge, anycast)
  - `flyctl launch --no-deploy --copy-config`
  - `flyctl deploy --image fraud-backend:latest`
  - Ensure `internal_port = 8000` in fly.toml and `force_https = true`
- **GCP Cloud Run** (serverless, per-request)
  - Build: `gcloud builds submit --tag gcr.io/<PROJECT>/fraud-backend`
  - Deploy: `gcloud run deploy fraud-backend --image gcr.io/<PROJECT>/fraud-backend --platform managed --allow-unauthenticated --region <REGION> --port 8000`
  - Add `--set-env-vars KEY=VALUE,...`
- **CORS**
  - Allow only your Streamlit origin(s) (prod + staging).
- **HTTPS**
  - Railway, Fly.io, and Cloud Run provide TLS termination by default.
- **Command**
  - Default CMD: `python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips *`

## 2) Frontend (Streamlit) deployment

- **Container build**
  - Context: `frontend/`
  - Dockerfile: `frontend/Dockerfile`
  - Build: `docker build -t fraud-frontend:latest frontend`
- **Railway**
  - New service → Deploy Dockerfile; set `PORT` to `8501` if Railway expects it.
- **Fly.io**
  - `flyctl deploy --image fraud-frontend:latest` with `internal_port = 8501`.
- **Cloud Run**
  - Build: `gcloud builds submit --tag gcr.io/<PROJECT>/fraud-frontend frontend`
  - Deploy: `gcloud run deploy fraud-frontend --image gcr.io/<PROJECT>/fraud-frontend --platform managed --allow-unauthenticated --region <REGION> --port 8501`
- **Secure backend URL**
  - Set `BACKEND_API_URL` in frontend env to the HTTPS backend URL.
  - Enforce HTTPS-only links in the app; do not accept plain HTTP origins.

## 3) Observability

- **Logs**: Use platform logs (Railway/Fly/Cloud Run). Ship to a log store if needed.
- **Uptime**: Configure an external monitor (e.g., BetterStack, UptimeRobot, or Fly checks) hitting `/health` or `/docs`.
- **Error alerting**: Add Sentry DSN env var; instrument FastAPI and Streamlit (sentry-sdk with `FastApiIntegration`).

## 4) Abuse protection

- **Rate limits / IP throttling**
  - For FastAPI, add a middleware like `slowapi` or `fastapi-limiter` backed by in-memory in small-scale (or Redis later). Start with per-IP limits (e.g., 60 req/5min) and a burst limit (e.g., 10 req/min for high-risk endpoints).
  - At the platform level, enable request limits if supported (Fly/Cloud Run concurrency = 1-5 to throttle).
  - Enforce payload size limits (FastAPI/uvicorn `--limit-concurrency` and `--limit-max-requests` if needed).

## 5) Environment variable checklist

- **Backend**
  - `APP_ENV=production`
  - `PORT=8000`
  - `CORS_ALLOW_ORIGINS=https://your-frontend.example.com,https://staging-frontend.example.com`
  - `ALLOWED_HOSTS=your-frontend.example.com`
  - `SENTRY_DSN=<optional>`
  - `ENABLE_LLM=true` (or `false` to run rules-only)
  - `MODEL_PROVIDER` (if applicable)
  - `API_AUTH_TOKEN` (if using simple token auth)

- **Frontend**
  - `BACKEND_API_URL=https://your-backend.example.com`
  - `STREAMLIT_SERVER_ADDRESS=0.0.0.0`
  - `STREAMLIT_SERVER_PORT=8501`
  - `STREAMLIT_BROWSER_GATHER_USAGE_STATS=false`

## 6) Deployment commands (quick reference)

- Backend build/push (Cloud Run example):
  - `gcloud builds submit --tag gcr.io/<PROJECT>/fraud-backend backend`
  - `gcloud run deploy fraud-backend --image gcr.io/<PROJECT>/fraud-backend --platform managed --allow-unauthenticated --region <REGION> --port 8000 --set-env-vars CORS_ALLOW_ORIGINS=...,APP_ENV=production`

- Frontend build/push (Cloud Run example):
  - `gcloud builds submit --tag gcr.io/<PROJECT>/fraud-frontend frontend`
  - `gcloud run deploy fraud-frontend --image gcr.io/<PROJECT>/fraud-frontend --platform managed --allow-unauthenticated --region <REGION> --port 8501 --set-env-vars BACKEND_API_URL=https://...`

- Fly.io (after `flyctl launch --no-deploy`):
  - Backend: `flyctl deploy --image fraud-backend:latest`
  - Frontend: `flyctl deploy --image fraud-frontend:latest`

- Railway: point each service to its Dockerfile, set env vars, and deploy.

## 7) Pre-launch tests

- Unit/integration: `pytest` in backend.
- Contract: hit `/v1/analyze` with sample payloads (low/medium/high) and check responses.
- CORS: verify browser calls from the deployed frontend succeed.
- Security: ensure no HTTP (redirect to HTTPS at platform), confirm no secrets leak in responses.
- Load smoke: 20–50 requests via `hey`/`k6` to confirm stability.
- Frontend: manual UX check + Lighthouse for basic perf/accessibility.

## 8) Rollback plan

- Keep previous image tags; deploy with `--revision-name` (Cloud Run) or `--image` pin (Fly/Railway).
- Maintain `:staging` and `:prod` tags; revert by re-deploying the previous tag.
- If errors spike, scale to zero or pause the new revision and route traffic back.

## 9) Post-launch monitoring steps

- Watch error rates and p95 latency for first 24–48 hours.
- Check rate-limit blocks for abusive IPs; tune limits if noisy.
- Confirm Sentry alerts flow; adjust alert thresholds.
- Review logs daily for false positives/negatives and tune rules/LLM flags.
- Schedule weekly dependency updates and image rebuilds.

## 10) GO LIVE checklist

- [ ] Backend image built and deployed (HTTPS)
- [ ] Frontend image built and deployed with `BACKEND_API_URL` set
- [ ] CORS restricted to trusted origins
- [ ] Sentry/alerts configured
- [ ] Rate limiting enabled
- [ ] Health checks/uptime monitors active
- [ ] Smoke tests passed against production endpoints
- [ ] Rollback target (previous image/revision) identified
- [ ] Environment variables documented and stored securely
- [ ] Secrets not in repo (verified)
