"""
Unit and Integration Tests for:
1. Mobile-number based authentication (phone mandatory, email optional)
2. Marathi & English bilingual PDF generation
3. SMS text notification formatting and dispatch links
"""

import pytest
from unittest.mock import MagicMock
from backend.app.models.user import User, UserRole
from backend.app.security.auth import get_password_hash, verify_password, create_access_token
from backend.app.services.sms_service import (
    clean_phone_number,
    build_sms_url,
    format_interview_sms,
    format_offer_sms,
    dispatch_sms,
    send_sms
)
from backend.app.services.pdf_service import (
    generate_interview_letter,
    generate_offer_letter
)


def test_clean_phone_number():
    assert clean_phone_number("9822334455") == "9822334455"
    assert clean_phone_number("+91 98223 34455") == "9822334455"
    assert clean_phone_number("09822334455") == "9822334455"
    assert clean_phone_number("919822334455") == "9822334455"


def test_build_sms_url():
    url = build_sms_url("9822334455", "Hello Candidate")
    assert url.startswith("sms:+919822334455?body=")
    assert "Hello%20Candidate" in url


def test_marathi_interview_sms():
    msg = format_interview_sms(
        candidate_name="सचिन तांबडे",
        job_role="मशीन ऑपरेटर",
        company="Ark India Pvt Ltd",
        interview_date="2026-11-28",
        interview_time="11:00 AM",
        interview_venue="Baramati MIDC Gate 1",
        hr_name="Rohan Patil",
        letter_url="https://prashantgroupindia.in/download",
        language="mr"
    )
    assert "प्रशांत ग्रुप" in msg
    assert "सचिन तांबडे" in msg
    assert "Ark India Pvt Ltd" in msg
    assert "मुलाखत" in msg
    assert "Baramati MIDC" in msg


def test_english_offer_sms():
    msg = format_offer_sms(
        candidate_name="Rahul Sharma",
        worker_id="PGW-1002",
        job_role="Warehouse Associate",
        company="Amazon FC",
        joining_date="2026-12-01",
        shift="Morning",
        letter_url="https://prashantgroupindia.in/offer",
        language="en"
    )
    assert "PRASHANT GROUP" in msg
    assert "Rahul Sharma" in msg
    assert "PGW-1002" in msg
    assert "Amazon FC" in msg
    assert "Warehouse Associate" in msg


def test_sms_letter_notification_dispatch():
    res = dispatch_sms("9822334455", "Test SMS message")
    assert res["status"] in ("dispatched", "delivered_via_textbee", "delivered_via_android", "simulated", "gateway_error", "gateway_failed")
    assert res["phone"] == "+919822334455"
    assert "sms:+919822334455?body=" in res["sms_url"]


def test_generate_interview_letter_marathi_pdf():
    pdf_bytes = generate_interview_letter(
        candidate_name="सचिन तांबडे",
        candidate_email=None,  # No email provided
        candidate_phone="9822334455",
        job_role="मशीन ऑपरेटर",
        company="Ark India",
        interview_date="2026-11-28",
        interview_time="10:30 AM",
        interview_venue="Baramati MIDC",
        hr_name="Rohan Patil",
        language="mr"
    )
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 2000
    assert pdf_bytes.startswith(b"%PDF")


def test_generate_offer_letter_bilingual_pdf():
    # English
    pdf_en = generate_offer_letter(
        candidate_name="Sachin Tambade",
        candidate_email="sachin@gmail.com",
        candidate_phone="9822334455",
        worker_id="PGW-BAR01",
        job_role="Machine Operator",
        company="Ark India",
        joining_date="2026-12-01",
        shift="Day",
        salary="₹18,000",
        language="en"
    )
    assert isinstance(pdf_en, bytes)
    assert len(pdf_en) > 2000
    assert pdf_en.startswith(b"%PDF")

    # Marathi
    pdf_mr = generate_offer_letter(
        candidate_name="सचिन तांबडे",
        candidate_email=None,  # Rural candidate without email
        candidate_phone="9822334455",
        worker_id="PGW-BAR01",
        job_role="मशीन ऑपरेटर",
        company="Ark India",
        joining_date="2026-12-01",
        shift="पहिली पाळी",
        salary="₹१८,०००",
        language="mr"
    )
    assert isinstance(pdf_mr, bytes)
    assert len(pdf_mr) > 2000
    assert pdf_mr.startswith(b"%PDF")


def test_user_model_optional_email():
    hashed = get_password_hash("worker123")
    user = User(
        phone="9876543210",
        email=None,  # Optional
        hashed_password=hashed,
        role=UserRole.WORKER
    )
    assert user.phone == "9876543210"
    assert user.email is None
    assert verify_password("worker123", user.hashed_password) is True


def test_build_sms_url():
    url = build_sms_url("9822334455", "Prashant Group Interview Call Letter")
    assert url.startswith("sms:+919822334455?body=")
    assert "Prashant%20Group" in url


def test_marathi_interview_sms():
    sms = format_interview_sms(
        candidate_name="सचिन तांबडे",
        job_role="मशीन ऑपरेटर",
        company="Ark India Pvt Ltd",
        interview_date="2026-11-28",
        interview_time="11:00 AM",
        interview_venue="Baramati MIDC Gate 1",
        hr_name="Rohan Patil",
        letter_url="https://prashantgroupindia.in/download",
        language="mr"
    )
    assert "[प्रशांत ग्रुप]" in sms
    assert "सचिन तांबडे" in sms
    assert "मशीन ऑपरेटर" in sms
    assert "Ark India" in sms
    assert "2026-11-28" in sms


def test_english_offer_sms():
    sms = format_offer_sms(
        candidate_name="Rahul Sharma",
        company="Amazon FC",
        job_role="Warehouse Associate",
        worker_id="PGW-1002",
        joining_date="2026-12-01",
        shift="Morning",
        letter_url="https://prashantgroupindia.in/offer",
        language="en"
    )
    assert "[PRASHANT GROUP" in sms
    assert "Rahul Sharma" in sms
    assert "PGW-1002" in sms
    assert "Amazon FC" in sms


def test_send_sms_dispatch():
    res = send_sms("9822334455", "Test SMS Dispatch")
    assert res["status"] in ("dispatched", "delivered_via_textbee", "delivered_via_android", "simulated", "gateway_error", "gateway_failed")
    assert res["phone"] == "+919822334455"
    assert "sms:+919822334455" in res["sms_url"]


