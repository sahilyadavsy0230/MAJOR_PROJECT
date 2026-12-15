# Security Audit Report — Prashant Group Workforce Management Platform (`company` branch)

**Audit Date:** 2026-12-15  
**Target Branch:** `company` (Non-AI Scope)  
**Database Engine Verified:** PostgreSQL (`postgresql+psycopg2`, `engine.dialect.name == "postgresql"`)  
**Auditor Role:** Application Security & Full-Stack QA Audit  

---

## 1. Executive Summary

A full-stack security audit, architectural reconnaissance, static analysis (`bandit`), and PostgreSQL-backed dynamic regression testing were conducted on the `company` branch of the Prashant Group Workforce Recruitment & Management System (excluding AI/LLM modules per scope).

| Severity | Identified | Fixed | Remaining |
|---|---:|---:|---:|
| Critical | 1 | 1 | 0 |
| High | 3 | 3 | 0 |
| Medium | 4 | 4 | 0 |
| Low | 2 | 1 | 1 |
| Informational | 1 | 0 | 1 |

**Key Outcomes:**
- Eliminated unauthenticated public exposure of private KYC documents (`/uploads/documents/{subpath}` and blanket `/uploads` static mount).
- Enforced magic-byte file signature validation (`%PDF-`, JPEG, PNG, WebP) on all upload endpoints.
- Hardened password reset tokens to single-use via password hash fingerprinting (`pwh`), guarded `dev_reset_url` behind `ENVIRONMENT == "development" and DEBUG and not SMTP_USER`, and enforced minimum password length on registration.
- Added rate limiting across registration and password-reset endpoints, fixed CORS `allow_credentials` with wildcard origin, and added `Permissions-Policy`.

---

## 2. Application Architecture

- **Frontend:** Server-rendered Jinja2 templates (`frontend/templates/*.html`), Bootstrap 5.3.3, Bootstrap Icons, vanilla ES6 `fetch()` API client, custom Blue & White CSS (`frontend/static/css/style.css`).
- **Backend:** FastAPI (`backend/main.py`) with modular routers under `backend/app/api/v1/` (`auth.py`, `jobs.py`, `admin.py`, `deployment.py`, `worker.py`, `supervisor.py`, `documents.py`, `contact.py`).
- **Database:** PostgreSQL via SQLAlchemy 2.0 ORM (`backend/app/database/session.py`) and Alembic migrations (`backend/alembic/`).
- **Authentication & RBAC:** Stateless JWT (`HS256` via `python-jose`) + bcrypt password hashing (`passlib[bcrypt]`). Four roles: `ADMIN`, `SUPERVISOR`, `WORKER`, `CANDIDATE`.
- **Integrations:** Gmail SMTP (`email_service.py`), TextBee Android SMS Gateway (`sms_service.py`), ReportLab PDF generation (`pdf_service.py`), Sentry (`sentry-sdk`).

---

## 3. Technologies and Dependencies

Core stack from `requirements.txt`: `fastapi>=0.110.0`, `uvicorn[standard]>=0.28.0`, `sqlalchemy>=2.0.28`, `alembic>=1.13.1`, `pydantic-settings>=2.2.1`, `python-jose[cryptography]>=3.3.0`, `passlib[bcrypt]>=1.7.4`, `bcrypt<=4.0.1`, `psycopg2-binary>=2.9.9`, `reportlab>=4.0.0`, `bandit>=1.7.8`, `pytest>=8.0.0`, `httpx>=0.27.0`.

---

## 4. Authentication Security

- **Password Hashing:** `bcrypt` via `passlib.context.CryptContext`.
- **Password Policy:** Minimum 6-character length enforced on both `POST /api/v1/auth/register` and `POST /api/v1/auth/reset-password` (remediated from missing registration check).
- **JWT Security:** Signature and `exp` validated via `jwt.decode(..., algorithms=[settings.ALGORITHM])`. `alg=none` and tampered tokens rejected with `401`.
- **Password Reset:** Single-use enforcement via `pwh` (last 12 chars of `hashed_password`) embedded in reset JWT; `dev_reset_url` strictly gated to local `development` + `DEBUG` without SMTP.
- **Rate Limiting:** Sliding-window per-IP rate limiter (20 req/60s) on `/api/v1/auth/login`, `/api/v1/auth/register`, `/api/v1/auth/forgot-password`, `/api/v1/auth/reset-password`, `/api/v1/supervisor/register`, and `/api/v1/contact`.

---

## 5. Authorization Security (RBAC Matrix)

| Endpoint Group | Unauth | Candidate | Worker | Supervisor | Admin |
|---|---|---|---|---|---|
| `/api/v1/jobs/` (GET) | Allow | Allow | Allow | Allow | Allow |
| `/api/v1/jobs/{id}/apply` (POST) | 401 | Allow (1 active job) | 403 | 403 | 403 |
| `/api/v1/documents/applications/{id}/upload` | 401 | Own + SELECTED/edit perm | 403 | 403 | Allow |
| `/uploads/documents/{subpath}` | 401 | Own docs only | 403 | Allow | Allow |
| `/api/v1/worker/*` | 401 | 403 | Allow (own) | 403 | 403 |
| `/api/v1/supervisor/*` | 401 | 403 | 403 | Allow (approved) | Allow |
| `/api/v1/admin/*` | 401 | 403 | 403 | 403 | Allow |

---

## 6. API Security

- Pydantic schemas and FastAPI `Form`/`Query`/`Path` typing prevent mass assignment and type confusion.
- Input validation covers GPS coordinate bounds (`-90..90`, `-180..180`), email validation, and strict enum transitions.
- CORS `allow_credentials` is disabled when `ALLOWED_ORIGINS == ["*"]`.

---

## 7. Database Security

- Verified active connection dialect is `postgresql`.
- All application queries use SQLAlchemy ORM parameterized bindings; `text()` is used only for static startup `ALTER TABLE ... ADD COLUMN IF NOT EXISTS` statements and `SELECT 1` health checks.
- No raw string-concatenated SQL queries exist in non-AI routers.

---

## 8. Frontend Security

- Security headers enforced via FastAPI middleware: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(self), camera=(), microphone=()`.
- `escapeHtml()` helper used across dynamic template rendering in dashboards.
- Modal stacking-context issue fixed so Bootstrap backdrops never lock out navigation.

---

## 9. File Handling Security

- **Fixed Critical Exposure:** Removed unauthenticated `app.mount("/uploads", ...)` and added `Depends(get_current_active_user)` + ownership check + `..` path-traversal blocking on `/uploads/documents/{subpath:path}` and `/uploads/photos/{filename}`.
- **Fixed MIME Spoofing:** Added magic-byte signature validation (`%PDF-`, JPEG `\xff\xd8\xff`, PNG `\x89PNG\r\n\x1a\n`, WebP `RIFF....WEBP`) in `documents.py` and `auth.py`.

---

## 10. Business Logic Security

- Enforced 1-active-application-per-candidate rule on `POST /api/v1/jobs/{job_id}/apply`.
- Enforced pre-deployment KYC rule: Aadhaar & PAN must be uploaded and `VERIFIED` by Admin before `POST /api/v1/deployment/deploy/{app_id}` succeeds.
- Enforced post-selection document upload gating: candidates cannot upload/edit KYC documents until `SELECTED` or granted `can_edit_documents` by Admin.
- Vacancy count decrements on `SELECTED` and restores `+1` if a `SELECTED` application is `REJECTED`.

---

## 11. WebSocket Security

Not applicable — the application does not use WebSockets (uses REST polling for supervisor GPS pings).

---

## 12. AI/LLM Security

Excluded per explicit user instruction ("avoid ai wala part").

---

## 13. Infrastructure Security

- `nginx/prashant_group.conf` enforces TLS 1.2/1.3, HSTS, OCSP stapling, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and Nginx rate-limit zones.
- **Remaining:** `Dockerfile` runs Uvicorn as `root` (recommend adding a non-root `USER`); `.env.production` must override `SECRET_KEY`, `DEBUG=False`, `ENVIRONMENT=production`, and `ALLOWED_ORIGINS`.

---

## 14. Dependency Vulnerabilities

- `bandit -r backend -x backend/app/api/v1/ai.py,backend/alembic` reported 0 High-severity issues; Medium findings were `B108` (`/tmp/uploads` serverless fallback for Vercel/Lambda read-only filesystem).

---

## 15. Privacy Assessment

- Sensitive PII (Aadhaar Card, PAN Card, phone numbers, GPS coordinates) is stored in PostgreSQL and restricted to authenticated owners, assigned supervisors (for attendance), and admins.
- Public `/uploads` static exposure was eliminated so KYC documents are never accessible without a valid JWT.

---

## 16. Application Reliability and Safety

- `/health` verifies live PostgreSQL connectivity (`SELECT 1`).
- Database sessions use `try/finally: db.close()` and FastAPI `Depends(get_db)`.

---

## 17–20. Evidence, Remediation, Regression & Remaining Risks

See accompanying logs:
- `security-audit/VULNERABILITY_LOG.md`
- `security-audit/REMEDIATION_LOG.md`
- `security-audit/SECURITY_TEST_CASES.md`
- `security-audit/PRODUCTION_READINESS.md`
