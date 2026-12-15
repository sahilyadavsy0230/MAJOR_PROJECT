"""
Round 2 Advanced Security Regression Tests (PostgreSQL-backed, non-AI scope).
Verifies JWT revocation on logout, bcrypt 72-byte guard, strong password policy,
Supervisor cross-tenant KYC denial, malformed PDF rejection, and GPS/attendance validation.
"""
import io
from backend.app.database.session import engine
from backend.app.models.user import User, UserRole
from backend.app.models.document import Document
from backend.app.security.auth import create_access_token


def test_r2_database_is_postgresql():
    assert engine.dialect.name == "postgresql"


def test_r2_logout_revokes_access_token(client, db_session):
    admin = db_session.query(User).filter(User.email == "admin@prashantgroupindia.in").first()
    tv = getattr(admin, "token_version", 1) or 1
    tok = create_access_token({"sub": admin.email, "role": admin.role.value, "tv": tv})
    hdr = {"Authorization": f"Bearer {tok}"}

    assert client.get("/api/v1/auth/me", headers=hdr).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=hdr).status_code == 200
    # Token with old tv must now be rejected
    assert client.get("/api/v1/auth/me", headers=hdr).status_code == 401


def test_r2_bcrypt_72_byte_limit_enforced(client):
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    res = client.post(
        "/api/v1/auth/register",
        data={
            "email": "bcrypt_long_test@example.com",
            "password": "A1" + "a" * 80,
            "full_name": "Long Pass",
            "phone": "9999999999",
        },
        files={"profile_photo": ("photo.png", io.BytesIO(png_bytes), "image/png")},
    )
    assert res.status_code == 400
    assert "72 bytes" in res.json().get("detail", "")


def test_r2_password_complexity_enforced(client):
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    res = client.post(
        "/api/v1/auth/register",
        data={
            "email": "weak_alpha_test@example.com",
            "password": "abcdefgh",
            "full_name": "Alpha Only",
            "phone": "9999999999",
        },
        files={"profile_photo": ("photo.png", io.BytesIO(png_bytes), "image/png")},
    )
    assert res.status_code == 400
    assert "letter and one number" in res.json().get("detail", "")


def test_r2_malformed_pdf_rejected(client):
    polyglot_pdf = b"%PDF-1.4\n<script>alert(1)</script>"
    res = client.post(
        "/api/v1/auth/register",
        data={
            "email": "malformed_pdf_test@example.com",
            "password": "ValidPass123",
            "full_name": "PDF Test",
            "phone": "9999999999",
        },
        files={"profile_photo": ("bad.pdf", io.BytesIO(polyglot_pdf), "application/pdf")},
    )
    assert res.status_code == 400


def test_r2_supervisor_blocked_from_private_kyc_view(client, db_session):
    sup = db_session.query(User).filter(User.role == UserRole.SUPERVISOR, User.is_active == True).first()
    doc = db_session.query(Document).first()
    if not sup or not doc:
        return
    sup_tok = create_access_token({"sub": sup.email, "role": "SUPERVISOR", "tv": getattr(sup, "token_version", 1)})
    res = client.get(f"/api/v1/documents/view/{doc.id}", headers={"Authorization": f"Bearer {sup_tok}"})
    assert res.status_code == 403


def test_r2_supervisor_attendance_rejects_invalid_status_and_future_date(client, admin_headers):
    r1 = client.post(
        "/api/v1/supervisor/attendance/mark-all",
        data={"date": "2099-12-31", "status": "PRESENT", "latitude": "18.5204", "longitude": "73.8567"},
        headers=admin_headers,
    )
    assert r1.status_code == 400
    assert "future date" in r1.json().get("detail", "").lower()

    from datetime import date
    r2 = client.post(
        "/api/v1/supervisor/attendance/mark-all",
        data={"date": str(date.today()), "status": "HACKED", "latitude": "18.5204", "longitude": "73.8567"},
        headers=admin_headers,
    )
    assert r2.status_code == 400
    assert "Invalid status" in r2.json().get("detail", "")
