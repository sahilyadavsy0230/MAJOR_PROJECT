"""
Comprehensive Security Audit Regression Tests (PostgreSQL-backed, non-AI scope).
Verifies authentication, authorization (RBAC/BFLA/IDOR), file upload magic-byte
validation, private upload access control, path traversal protection, and security headers.
"""
import io
from backend.app.database.session import engine
from backend.app.models.user import User, UserRole
from backend.app.security.auth import (
    create_access_token,
    create_password_reset_token,
    get_password_hash,
    verify_password_reset_token,
)


def test_database_is_postgresql():
    assert engine.dialect.name == "postgresql"


def test_private_documents_require_authentication(client):
    res = client.get("/uploads/documents/1/nonexistent.pdf")
    assert res.status_code == 401


def test_static_uploads_mount_disabled(client):
    res = client.get("/uploads/letters/nonexistent.pdf")
    assert res.status_code in (401, 404)


def test_path_traversal_rejected_on_photos_and_documents(client, admin_headers):
    res1 = client.get("/uploads/photos/..%2F..%2F.env")
    assert res1.status_code in (400, 404)

    res2 = client.get("/uploads/documents/..%2F..%2F.env", headers=admin_headers)
    assert res2.status_code in (400, 404)


def test_jwt_tampered_or_none_alg_rejected(client):
    # Tampered signature
    res = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert res.status_code == 401

    # Unsigned alg=none token
    none_token = "eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.eyJzdWIiOiJhZG1pbkBwcmFzaGFudGdyb3VwaW5kaWEuaW4ifQ."
    res2 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {none_token}"})
    assert res2.status_code == 401


def test_bfla_candidate_blocked_from_admin_and_supervisor_endpoints(client, db_session):
    cand = db_session.query(User).filter(User.role == UserRole.CANDIDATE, User.is_active == True).first()
    if not cand:
        cand_token = create_access_token({"sub": "nonexistent_cand@example.com", "role": "CANDIDATE"})
        res = client.get("/api/v1/admin/dashboard/stats", headers={"Authorization": f"Bearer {cand_token}"})
        assert res.status_code in (401, 403)
        return

    cand_token = create_access_token({"sub": cand.email, "role": "CANDIDATE", "tv": getattr(cand, "token_version", 1) or 1})
    headers = {"Authorization": f"Bearer {cand_token}"}
    assert client.get("/api/v1/admin/dashboard/stats", headers=headers).status_code == 403
    assert client.get("/api/v1/admin/workers/export", headers=headers).status_code == 403
    assert client.get("/api/v1/supervisor/dashboard", headers=headers).status_code == 403


def test_weak_password_rejected_on_registration(client):
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    res = client.post(
        "/api/v1/auth/register",
        data={
            "email": "weakpass_audit_test@example.com",
            "password": "123",
            "full_name": "Weak Pass Test",
            "phone": "9999999999",
        },
        files={"profile_photo": ("photo.png", io.BytesIO(png_bytes), "image/png")},
    )
    assert res.status_code == 400
    assert "8 characters" in res.json().get("detail", "")


def test_spoofed_mime_upload_rejected_by_magic_bytes(client):
    fake_html = b"<script>alert(1)</script>"
    res = client.post(
        "/api/v1/auth/register",
        data={
            "email": "spoof_mime_audit_test@example.com",
            "password": "StrongPassword123",
            "full_name": "Spoof Test",
            "phone": "9999999999",
        },
        files={"profile_photo": ("evil.png", io.BytesIO(fake_html), "image/png")},
    )
    assert res.status_code == 400
    assert "Invalid file signature" in res.json().get("detail", "")


def test_password_reset_token_single_use_fingerprint():
    old_hash = get_password_hash("OldPass123!")
    new_hash = get_password_hash("NewPass456!")
    tok = create_password_reset_token("user@example.com", pwd_fingerprint=old_hash[-12:])
    payload = verify_password_reset_token(tok, return_payload=True)
    assert payload is not None
    assert payload.get("pwh") == old_hash[-12:]
    assert payload.get("pwh") != new_hash[-12:]


def test_security_headers_complete(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "geolocation=(self)" in (res.headers.get("Permissions-Policy") or "")
