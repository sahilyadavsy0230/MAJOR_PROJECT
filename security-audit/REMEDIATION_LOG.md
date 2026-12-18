# Remediation Log — Prashant Group (`company` branch)

| Vuln ID | Root Cause | Implemented Fix | Verification |
|---|---|---|---|
| VULN-001 | `serve_upload_documents` lacked auth; `app.mount("/uploads")` exposed all uploaded files publicly. | Added `Depends(get_current_active_user)` + ownership/RBAC check + `..` traversal rejection on `/uploads/documents/{subpath:path}`; removed `app.mount("/uploads")`. | `test_private_documents_require_authentication`, `test_static_uploads_mount_disabled` PASSED |
| VULN-002 | `dev_reset_url` was returned whenever `ENVIRONMENT == "development"` OR `SMTP_USER` was empty. | Restricted `dev_reset_url` strictly to `ENVIRONMENT == "development" and DEBUG and not SMTP_USER`. | Code inspection + `test_password_reset_token` PASSED |
| VULN-003 | Password reset JWT remained valid after password change. | Added `pwh` (`hashed_password[-12:]`) fingerprint claim and verified it in `verify-reset-token` and `reset-password`. | `test_password_reset_token_single_use_fingerprint` PASSED |
| VULN-004 | Upload handlers trusted client `Content-Type` header. | Enforced magic-byte validation (`%PDF-`, `\xff\xd8\xff`, `\x89PNG\r\n\x1a\n`, `RIFF....WEBP`) in `documents.py` and `auth.py`. | `test_spoofed_mime_upload_rejected_by_magic_bytes` PASSED |
| VULN-005 | `allow_credentials=True` was enabled with `ALLOWED_ORIGINS=["*"]`. | Set `allow_credentials=(settings.ALLOWED_ORIGINS != ["*"])` and added `Permissions-Policy`. | `test_security_headers_complete` PASSED |
| VULN-006 | `register_candidate` did not validate password length. | Enforced `len(password.strip()) >= 6` on registration. | `test_weak_password_rejected_on_registration` PASSED |
| VULN-007 | Rate limiter only covered 3 POST routes. | Extended rate limiter to `/api/v1/auth/register`, `/api/v1/auth/reset-password`, and `/api/v1/supervisor/register`. | Verified in `backend/main.py` |
| VULN-008 | `serve_profile_photo` did not reject `..` or path separators. | Added `..` / `/` / `\` check and `os.path.basename` sanitization. | `test_path_traversal_rejected_on_photos_and_documents` PASSED |
| VULN-009 | `datetime.utcnow()` deprecated in Python 3.14. | Replaced with `datetime.now(timezone.utc)` in `backend/app/security/auth.py`. | `test_jwt_access_token_roundtrip` PASSED |
