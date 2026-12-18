# Round 2 Security Audit Report — Prashant Group (`company` branch)

**Audit Date:** 2026-12-15  
**Target Branch:** `company` (Non-AI Scope)  
**Database Engine Verified:** PostgreSQL (`postgresql+psycopg2`)  

---

## Executive Summary

Round 2 independently re-verified Round 1 controls and audited deeper architectural, session, Nginx/Docker, GPS/attendance, file-handling, database, and business-logic layers.

| Severity | Confirmed Findings | Theoretical / Operational Risks |
|---|---:|---:|
| Critical | 1 | 0 |
| High | 5 | 1 |
| Medium | 5 | 2 |
| Low | 2 | 1 |

---

## Confirmed Vulnerabilities (With Evidence)

### R2-CRIT-01 — Nginx `/uploads/` Alias Bypasses FastAPI Document Authentication
- **Severity:** Critical (CVSS 9.1)
- **File & Location:** `nginx/prashant_group.conf:91-95`, `docker-compose.prod.yml:67`
- **Root Cause:** Even though FastAPI removed `app.mount("/uploads", ...)` and added JWT auth to `/uploads/documents/{subpath:path}`, Nginx mounts `app_uploads:/app/uploads:ro` and serves `location /uploads/ { alias /app/uploads/; }` directly from disk without proxying to FastAPI or checking authentication.
- **Expected vs Actual:** Private KYC documents (Aadhaar, PAN, offer letters) must require authentication; in production Docker/Nginx deployment, Nginx serves them publicly to unauthenticated clients.
- **Remediation:** Remove/deny direct Nginx `location /uploads/documents/` (or `internal;` with `X-Accel-Redirect` / proxy `/uploads/documents/` to `fast_api_backend`).

### R2-HIGH-01 — Cross-Tenant Supervisor Access to Private KYC Documents
- **Severity:** High (CVSS 7.8)
- **File & Location:** `backend/app/api/v1/documents.py:91` (`view_document`), `backend/main.py:187` (`serve_upload_documents`)
- **Root Cause:** `CANDIDATE` ownership is checked, but `SUPERVISOR` is implicitly allowed to view **any** candidate's private Aadhaar/PAN document across the entire database, even if the candidate is not deployed under that supervisor.
- **Expected vs Actual:** Only `ADMIN` or the owning `CANDIDATE` should view private KYC documents (`Aadhaar`, `PAN`).
- **Remediation:** Restrict `view_document` and `serve_upload_documents` to `ADMIN` or owning `CANDIDATE` (deny `SUPERVISOR` and `WORKER` access to other users' KYC).

### R2-HIGH-02 — Logout & Password Reset Do Not Revoke Active Access Tokens
- **Severity:** High (CVSS 7.5)
- **File & Location:** `backend/app/api/v1/auth.py:286-296` (`logout_user`), `backend/app/security/auth.py:49-74` (`get_current_user`)
- **Test & Actual Result:** Calling `POST /api/v1/auth/logout` returned `200`, and immediately calling `GET /api/v1/auth/me` with the same Bearer JWT still returned `200` (`LOGOUT_JWT_STILL_VALID: 200 200`).
- **Expected Result:** Logout and password reset should invalidate previously issued access tokens.
- **Remediation:** Add `token_version` integer column on `User`, embed `tv` claim in JWTs, verify `payload["tv"] == user.token_version` in `get_current_user`, and increment `user.token_version` on `logout` and `reset_password`.

### R2-HIGH-03 — Supervisor Attendance Batch Endpoint Lacks Status & Date Validation and Defaults Empty Company Scope to "ALL"
- **Severity:** High (CVSS 7.6)
- **File & Location:** `backend/app/api/v1/supervisor.py:317, 298, 408, 412` (`mark_single_attendance`, `mark_all_attendance`)
- **Test & Actual Result:** `POST /api/v1/supervisor/attendance/mark-all` with `date=2099-12-31` and `status=HACKED_STATUS` returned `200` and wrote `HACKED_STATUS` for `2099-12-31` into PostgreSQL (`CLEANED_ROWS: 4`). Additionally, `(not sup.assigned_company ...)` in `mark_single_attendance` grants unassigned supervisors access to all workers.
- **Expected Result:** Reject invalid statuses (`400`), reject future dates / unreasonable backdating (`400`), and deny attendance marking if `sup.assigned_company` is unset unless explicitly `"ALL"`.
- **Remediation:** Validate `status_upper in {"PRESENT", "ABSENT", "HALF_DAY", "LEAVE"}` in `mark_all_attendance`, restrict attendance dates to today (or within a 7-day window, never future dates), and remove `not sup.assigned_company` wildcard fallback.

### R2-HIGH-04 — Process-Local Rate Limiter Bypassable Under Multi-Worker / Proxy Deployment
- **Severity:** High (CVSS 7.3)
- **File & Location:** `backend/main.py:64-99`, `nginx/prashant_group.conf:98`
- **Root Cause:** `_rate_limits` is an in-memory `defaultdict(list)` per Python process (ineffective across multiple Uvicorn workers/replicas), uses `request.client.host` (all proxied traffic appears as `127.0.0.1` unless proxy headers are handled carefully), and Nginx `location ~* ^/api/v1/auth/(login|forgot-password|reset-password)` omits `/api/v1/auth/register` and `/api/v1/supervisor/register`.
- **Remediation:** Extend Nginx `auth_limit` to `register` and `supervisor/register`, and document Redis-backed rate limiting for multi-worker production scaling.

### R2-HIGH-05 — Weak 6-Character Password Minimum & Bcrypt 72-Byte Silent Truncation
- **Severity:** High (CVSS 7.1)
- **File & Location:** `backend/app/api/v1/auth.py:107, 625`, `backend/app/security/auth.py:18-19`
- **Test & Actual Result:** `get_password_hash('A' * 100)` silently truncated at 72 bytes (`BCRYPT_100_BYTES: TRUNCATED_OR_OK 60`), and 6-char passwords like `123456` are accepted.
- **Remediation:** Enforce 8+ character password with letter + digit complexity on new registrations/resets (while keeping login compatible with existing accounts) and reject passwords > 72 bytes (`len(password.encode("utf-8")) > 72`).

### R2-MED-01 — Substring `ilike(f"%{filename}")` Document Lookup & Missing Symlink Containment Check
- **Severity:** Medium (CVSS 5.8)
- **File & Location:** `backend/main.py:143, 180-195`
- **Root Cause:** `Document.file_path.ilike(f"%{filename}")` can match unintended records if filenames share suffixes, and `local_p.resolve()` is not verified to remain inside `uploads_dir.resolve()` (symlink traversal risk).
- **Remediation:** Verify `local_p.resolve().is_relative_to(uploads_dir.resolve())` and match exact `clean_subpath` / `uploads/documents/{clean_subpath}`.

### R2-MED-02 — Malformed / Polyglot PDF Upload Risk (Magic-Byte Only)
- **Severity:** Medium (CVSS 5.4)
- **File & Location:** `backend/app/api/v1/documents.py:45-52`
- **Root Cause:** Checking only `content.startswith(b"%PDF-")` does not verify PDF trailer (`%%EOF`) or scan for embedded malware/JS. Magic-byte validation is **not** equivalent to antivirus scanning.
- **Remediation:** Enforce basic PDF structural check (`b"%%EOF"` in tail) and integrate ClamAV (`clamd`) before production launch.

### R2-MED-03 — JWT Accepted in URL Query String (`?token=`)
- **Severity:** Medium (CVSS 5.3)
- **File & Location:** `backend/app/security/auth.py:60`
- **Root Cause:** `token: Optional[str] = Query(None)` exposes bearer JWTs in Nginx access logs, browser history, and Referer headers.
- **Remediation:** Migrate frontend document viewers to `fetch()` with `Authorization: Bearer` header or short-lived single-purpose download tokens; deprecate `?token=` query auth.

### R2-MED-04 — Missing MFA for Admin Accounts & Seeded Default `admin123`
- **Severity:** Medium (CVSS 6.2)
- **File & Location:** `backend/main.py:259-265`
- **Root Cause:** Admin account has no TOTP MFA and is auto-seeded with `admin123` if missing.
- **Remediation:** Require immediate password change on first login and implement TOTP MFA for `ADMIN` before production.

### R2-MED-05 — GPS Spoofing Inherent Limitation
- **Severity:** Medium (Architectural / Theoretical)
- **File & Location:** `backend/app/api/v1/supervisor.py:74-97`
- **Assessment:** Browser `navigator.geolocation` coordinates are client-supplied and can be spoofed via DevTools or mock-GPS apps. Server-side bounds (`-90..90`, `-180..180`) only catch malformed values, not spoofed valid coordinates. Adding site geofence radius validation + immutable audit logs narrows abuse, but browser GPS alone cannot cryptographically prevent spoofing.

### R2-LOW-01 & R2-LOW-02 — Container `root` Execution & Missing SQLAlchemy Pool Bounds
- **Files:** `Dockerfile`, `backend/app/database/session.py:12-16`
- **Remediation:** Add non-root `USER` and `HEALTHCHECK` in `Dockerfile`, and explicit `pool_size=10, max_overflow=20, pool_recycle=1800` in `session.py`.
