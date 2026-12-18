# Security Test Cases — Prashant Group (`company` branch, PostgreSQL)

Executed via `python -m pytest -v --tb=short` against PostgreSQL (`tests/test_auth_and_security.py`, `tests/test_candidate_edit.py`, `tests/test_contact_inquiries.py`, `tests/test_dossier_scenarios.py`, `tests/test_security_audit.py`):

| Test Case | Category | Expected Result |
|---|---|---|
| `test_database_is_postgresql` | Database | `engine.dialect.name == "postgresql"` |
| `test_password_hashing` | Auth | Bcrypt hash verifies correct password & rejects wrong password |
| `test_jwt_access_token_roundtrip` | Auth | Signed JWT decodes valid `sub` and `role` |
| `test_jwt_tampered_or_none_alg_rejected` | Auth / JWT | Tampered and `alg=none` tokens return `401` |
| `test_password_reset_token` | Auth | Reset token roundtrip succeeds |
| `test_password_reset_token_single_use_fingerprint` | Auth | `pwh` claim mismatches after password hash changes |
| `test_weak_password_rejected_on_registration` | Auth | `< 6` char password returns `400` |
| `test_admin_route_unauthorized` | RBAC | Unauthenticated admin route returns `401` |
| `test_bfla_candidate_blocked_from_admin_and_supervisor_endpoints` | RBAC / BFLA | Candidate gets `403` on admin & supervisor APIs |
| `test_private_documents_require_authentication` | File / Auth | Unauthenticated `/uploads/documents/...` returns `401` |
| `test_static_uploads_mount_disabled` | File / Auth | `/uploads/letters/...` returns `401`/`404` |
| `test_path_traversal_rejected_on_photos_and_documents` | File / Traversal | `..` traversal returns `400`/`404` |
| `test_spoofed_mime_upload_rejected_by_magic_bytes` | File Upload | `<script>` payload with `image/png` MIME returns `400` |
| `test_security_headers_enforced` & `test_security_headers_complete` | Headers | `nosniff`, `DENY`, `Referrer-Policy`, `Permissions-Policy` present |
| `test_tc01` – `test_tc04` | Business Logic & GPS | Candidate/Worker separation, ID cards, GPS bounds, complaints pass |
