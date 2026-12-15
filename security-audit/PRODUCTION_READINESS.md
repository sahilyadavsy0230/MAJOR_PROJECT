# Production Readiness Assessment — Prashant Group (`company` branch)

**Overall Status:** Ready for Production Deployment **after** applying the environment/container checklist below.

## Pre-Deployment Checklist

1. **Environment Variables (`.env.production`):**
   - Set `ENVIRONMENT=production` and `DEBUG=False` (disables `/docs`, `/redoc`, `/openapi.json`, and `dev_reset_url`, and enables HSTS).
   - Replace default `SECRET_KEY` with a 64+ character cryptographically random secret.
   - Set explicit `ALLOWED_ORIGINS` (e.g., `["https://prashantgroupindia.in"]`).
   - Change the seeded default admin password (`admin@prashantgroupindia.in`) immediately on first login.
2. **Database:**
   - PostgreSQL is active and verified. Ensure automated daily `pg_dump` backups and TLS (`sslmode=require`) for remote DB connections.
3. **Container & Reverse Proxy:**
   - Terminate TLS via `nginx/prashant_group.conf` (TLS 1.2/1.3, HSTS, Nginx rate limiting).
   - Recommended: Add a non-root `USER appuser` in `Dockerfile` before production container rollout.
4. **Verification Gate:**
   - All 23 PostgreSQL-backed pytest security and functional regression tests pass.
