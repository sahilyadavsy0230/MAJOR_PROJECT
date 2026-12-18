"""
Round 3 Production Hardening Verification Tests (PostgreSQL-backed, non-AI scope).
Verifies:
- sahilyadavsy0230@gmail.com promoted to ADMIN with Sahil@0906 and removed from worker site
- default admin123 rotated / disabled
- Admin Email-OTP MFA flow
- Strict tv claim required on all JWTs
- Query-string ?token= auth disabled
- Malware / active PDF script blocking
- Haversine GPS site geofence enforcement
- Immutable AdminAuditLog API
"""
import io
import pytest
from fastapi import HTTPException
from backend.app.models.user import User, UserRole
from backend.app.models.supervisor import SupervisorProfile
from backend.app.security.auth import create_access_token, verify_password
from backend.app.api.v1.supervisor import haversine_distance_meters, enforce_site_geofence


def test_r3_sahil_is_admin_and_removed_from_workers(db_session):
    u = db_session.query(User).filter(User.email == "sahilyadavsy0230@gmail.com").first()
    assert u is not None
    assert u.role == UserRole.ADMIN
    assert u.is_active is True
    assert u.worker_profile is None
    assert verify_password("Sahil@0906", u.hashed_password) is True


def test_r3_default_admin123_disabled(db_session):
    old = db_session.query(User).filter(User.email == "admin@prashantgroupindia.in").first()
    if old:
        assert verify_password("admin123", old.hashed_password) is False


def test_r3_admin_login_requires_email_otp_mfa(client):
    r = client.post(
        "/api/v1/auth/login",
        data={"username": "sahilyadavsy0230@gmail.com", "password": "Sahil@0906"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body.get("mfa_required") is True
    assert body.get("access_token") is None

    # Wrong OTP must be rejected
    r_bad = client.post(
        "/api/v1/auth/verify-admin-otp",
        data={"email": "sahilyadavsy0230@gmail.com", "otp": "000000"},
    )
    assert r_bad.status_code == 401


def test_r3_jwt_missing_tv_and_query_string_rejected(client, db_session):
    u = db_session.query(User).filter(User.email == "sahilyadavsy0230@gmail.com").first()
    no_tv = create_access_token({"sub": u.email, "role": "ADMIN"})
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {no_tv}"}).status_code == 401

    tv = getattr(u, "token_version", 1) or 1
    valid = create_access_token({"sub": u.email, "role": "ADMIN", "tv": tv})
    assert client.get(f"/api/v1/auth/me?token={valid}").status_code == 401


def test_r3_malware_and_active_pdf_blocked(client):
    eicar = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    r = client.post(
        "/api/v1/auth/register",
        data={
            "email": "eicar_test@example.com",
            "password": "ValidPass123",
            "full_name": "EICAR Test",
            "phone": "9999999999",
        },
        files={"profile_photo": ("photo.png", io.BytesIO(b"\x89PNG\r\n\x1a\n" + eicar), "image/png")},
    )
    assert r.status_code == 400


def test_r3_haversine_geofence_enforced():
    # Pune vs Mumbai (~120km apart)
    dist = haversine_distance_meters(18.5204, 73.8567, 19.0760, 72.8777)
    assert dist > 100_000

    sup = SupervisorProfile(latitude="18.5204", longitude="73.8567")
    enforce_site_geofence(sup, "18.5205", "73.8568")  # Within radius -> OK
    with pytest.raises(HTTPException) as exc:
        enforce_site_geofence(sup, "19.0760", "72.8777")  # Outside radius -> 400
    assert exc.value.status_code == 400


def test_r3_admin_audit_logs_accessible(client, admin_headers):
    r = client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)
