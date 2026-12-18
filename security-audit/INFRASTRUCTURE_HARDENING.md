# Infrastructure Hardening Assessment — Prashant Group (`company` branch)

**Date:** 2026-12-15  
**Inspected Files:** `Dockerfile`, `docker-compose.prod.yml`, `nginx/prashant_group.conf`, `backend/app/config.py`, `backend/app/database/session.py`, `backend/main.py`

---

## 1. Findings & Hardening Actions

1. **Nginx `/uploads/` Bypass (Critical):** `nginx/prashant_group.conf` served `/uploads/` directly via `alias /app/uploads/`. Updated to proxy `/uploads/documents/` through FastAPI (`fast_api_backend`) so JWT + ownership checks are enforced in production too, and restricted `/uploads/photos/` safely.
2. **Nginx Auth Rate Limiting (High):** Extended `location ~* ^/api/v1/auth/(login|register|forgot-password|reset-password)` and `/api/v1/supervisor/register` to use `limit_req zone=auth_limit`.
3. **Non-Root Container & Healthcheck (`Dockerfile`):** Added non-root `appuser` and Docker `HEALTHCHECK` against `/health`.
4. **Database Connection Pooling (`backend/app/database/session.py`):** Configured explicit `pool_size=10`, `max_overflow=20`, `pool_recycle=1800` for PostgreSQL stability under concurrent load.
5. **Multi-Worker Rate Limiting:** Current FastAPI `_rate_limits` is process-local (`defaultdict(list)`). For multi-worker/multi-container production, back rate limiting with Redis (in addition to Nginx `limit_req_zone`).
6. **Production Environment Checklist:**
   - Override `SECRET_KEY`, `ENVIRONMENT=production`, `DEBUG=False`, `ALLOWED_ORIGINS`, and `POSTGRES_PASSWORD` in `.env.production`.
   - Enforce `sslmode=require` for any external/cloud PostgreSQL connection.
   - Rotate the seeded default admin password (`admin123`) on first deployment.
