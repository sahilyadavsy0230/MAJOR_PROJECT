"""
SMS Notification Service for Prashant Group.
Handles SMS text notifications (bilingual Marathi & English) for interview call letters,
appointment orders, and workforce updates.
Supports:
1. TextBee Android Gateway (100% Free cellular SMS dispatched via your Android phone's SIM card).
2. Direct local Android HTTP SMS gateway.
3. Universal mobile click-to-send scheme (sms:+91...?body=...) and instant clipboard copy.
"""

import urllib.parse
import logging
from typing import Optional, Dict, Any
from backend.app.config import settings

logger = logging.getLogger(__name__)


def clean_phone_number(phone: str) -> str:
    """Normalize phone number to standard 10-digit Indian mobile format."""
    if not phone:
        return ""
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if digits.startswith("91") and len(digits) == 12:
        return digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        return digits[1:]
    return digits[-10:] if len(digits) >= 10 else digits


def build_sms_url(phone: str, message: str) -> str:
    """Generate universal mobile/desktop SMS click-to-send URI (sms:+91...?body=...)."""
    clean = clean_phone_number(phone)
    if not clean:
        return ""
    full_phone = f"+91{clean}"
    encoded_text = urllib.parse.quote(message)
    return f"sms:{full_phone}?body={encoded_text}"


def format_interview_sms(
    candidate_name: str,
    job_role: str,
    company: str,
    interview_date: str,
    interview_time: str,
    interview_venue: str,
    hr_name: str,
    letter_url: Optional[str] = None,
    language: str = "mr"
) -> str:
    """
    Generate bilingual Interview Call Letter SMS text in Marathi or English.
    """
    clean_name = candidate_name.strip()

    if language == "mr":
        msg = (
            f"[प्रशांत ग्रुप] सस्नेह नमस्कार {clean_name},\n"
            f"{company} मधील '{job_role}' पदाच्या मुलाखतीसाठी आपली निवड झाली आहे.\n"
            f"• तारीख: {interview_date}\n"
            f"• वेळ: {interview_time}\n"
            f"• स्थळ: {interview_venue}\n"
            f"• HR संपर्क: {hr_name}\n"
            f"सूचना: वेळेवर पोहोचावे, मूळ आधार व पॅन कार्ड सोबत आणावे."
        )
        if letter_url:
            msg += f"\nमुलाखत पत्र डाउनलोड: {letter_url}"
        msg += f"\nहेल्पलाइन: +91 95454 58624"
    else:
        msg = (
            f"[PRASHANT GROUP] Dear {clean_name},\n"
            f"You are shortlisted for interview for '{job_role}' at {company}.\n"
            f"• Date: {interview_date}\n"
            f"• Time: {interview_time}\n"
            f"• Venue: {interview_venue}\n"
            f"• HR: {hr_name}\n"
            f"Note: Arrive 15 min early. Carry original Aadhaar & PAN."
        )
        if letter_url:
            msg += f"\nDownload Call Letter: {letter_url}"
        msg += f"\nHelpline: +91 95454 58624"

    return msg


def format_offer_sms(
    candidate_name: str,
    company: str,
    job_role: str,
    worker_id: str,
    joining_date: str,
    shift: str,
    letter_url: Optional[str] = None,
    language: str = "mr"
) -> str:
    """
    Generate bilingual Appointment / Offer Letter SMS text in Marathi or English.
    """
    clean_name = candidate_name.strip()

    if language == "mr":
        msg = (
            f"[प्रशांत ग्रुप - नियुक्ती पत्र] अभिनंदन {clean_name}!\n"
            f"{company} मध्ये '{job_role}' पदावर आपली अधिकृत नियुक्ती झाली आहे.\n"
            f"• Worker ID: {worker_id}\n"
            f"• रुजू तारीख: {joining_date}\n"
            f"• शिफ्ट: {shift}\n"
            f"कृपया पहिल्या दिवशी वेळेवर उपस्थित राहावे."
        )
        if letter_url:
            msg += f"\nनियुक्ती पत्र डाउनलोड: {letter_url}"
        msg += f"\nप्रशांत ग्रुप हेल्पलाइन: +91 95454 58624"
    else:
        msg = (
            f"[PRASHANT GROUP - APPOINTMENT ORDER] Congratulations {clean_name}!\n"
            f"You are selected for deployment at {company} as '{job_role}'.\n"
            f"• Worker ID: {worker_id}\n"
            f"• Joining Date: {joining_date}\n"
            f"• Shift: {shift}\n"
            f"Report on-site to supervisor on joining date."
        )
        if letter_url:
            msg += f"\nDownload Offer Letter: {letter_url}"
        msg += f"\nPrashant Group Helpline: +91 95454 58624"

    return msg


def dispatch_sms(to_phone: str, message: str) -> Dict[str, Any]:
    """
    Dispatch SMS notification to candidate's mobile number.
    Priority 1: TextBee Android Gateway (free cellular dispatch via Android phone SIM card).
    Priority 2: Local Android HTTP SMS Gateway (e.g. Termux or HTTP SMS app).
    Fallback / Default: System Simulation & Audit Mode (logs message and provides mobile click-to-send URI).
    """
    clean = clean_phone_number(to_phone)
    if not clean:
        print("[SMS NOTICE] No valid mobile number for recipient.")
        return {
            "status": "skipped",
            "reason": "Missing or invalid phone number",
            "phone": "",
            "message": message,
            "sms_url": "",
            "has_gateway": False,
        }

    full_phone = f"+91{clean}"
    sms_url = build_sms_url(clean, message)

    textbee_key = getattr(settings, "TEXTBEE_API_KEY", "").strip()
    textbee_device_id = getattr(settings, "TEXTBEE_DEVICE_ID", "").strip()
    android_url = getattr(settings, "ANDROID_GATEWAY_URL", "").strip()

    gateway_status = "simulated"
    gateway_response = None
    gateway_name = "none"
    gateway_message = ""

    # Priority 1: TextBee Android Gateway (https://textbee.dev)
    if textbee_key:
        gateway_name = "textbee"
        try:
            import requests
            url = "https://api.textbee.dev/api/v1/gateway/send-sms"
            payload: Dict[str, Any] = {
                "recipients": [full_phone],
                "message": message
            }
            if textbee_device_id:
                payload["deviceId"] = textbee_device_id

            headers = {
                "x-api-key": textbee_key,
                "Content-Type": "application/json"
            }
            resp = None
            for attempt in range(2):
                try:
                    resp = requests.post(url, json=payload, headers=headers, timeout=15)
                    try:
                        gateway_response = resp.json()
                    except Exception:
                        gateway_response = {"message": resp.text}
                    if resp.status_code in (200, 201) and (gateway_response.get("success") or gateway_response.get("data") or gateway_response.get("smsBatchId")):
                        break
                    # If deviceId failed on attempt 0, retry without deviceId so TextBee uses default online phone
                    if attempt == 0 and "deviceId" in payload:
                        payload.pop("deviceId", None)
                        continue
                except requests.RequestException:
                    if attempt == 0:
                        continue
                    raise

            if resp and resp.status_code in (200, 201) and (gateway_response.get("success") or gateway_response.get("data") or gateway_response.get("smsBatchId")):
                gateway_status = "delivered_via_textbee"
                gateway_message = "SMS dispatched to phone queue via TextBee Android Gateway."
                print(f"[TEXTBEE SUCCESS] SMS queued for mobile dispatch: {gateway_response}")
            else:
                gateway_status = "gateway_failed"
                raw_msg = gateway_response.get("message") or gateway_response.get("error") if isinstance(gateway_response, dict) else str(gateway_response)
                gateway_message = raw_msg or f"TextBee HTTP {resp.status_code if resp else 'N/A'}"
                print(f"[TEXTBEE WARNING] Gateway rejected ({resp.status_code if resp else 'N/A'}): {gateway_message}")
        except Exception as err:
            gateway_status = "gateway_error"
            gateway_message = f"Connection error: {err}"
            print(f"[TEXTBEE ERROR] Failed connecting to TextBee: {err}")

    # Priority 2: Direct local Android HTTP SMS gateway (Termux / HTTP SMS app)
    elif android_url:
        gateway_name = "android_http"
        try:
            import requests
            endpoint = android_url.rstrip("/") + "/send-sms"
            payload = {
                "to": full_phone,
                "phone": clean,
                "message": message
            }
            resp = requests.post(endpoint, json=payload, timeout=8)
            if resp.status_code in (200, 201, 204):
                gateway_status = "delivered_via_android"
                gateway_message = "SMS dispatched via local Android HTTP gateway."
                print(f"[ANDROID SMS SUCCESS] Sent via local phone gateway to {full_phone}")
            else:
                gateway_status = "gateway_failed"
                gateway_message = f"Android gateway responded HTTP {resp.status_code}"
        except Exception as err:
            gateway_status = "gateway_error"
            gateway_message = f"Local Android gateway unreachable: {err}"
            print(f"[ANDROID SMS ERROR] Could not reach {android_url}: {err}")

    # Fallback: Developer Simulation / Audit Mode
    else:
        gateway_message = "Running in simulated mode. Message logged to console; 1-click copy available."
        print(f"\n==================== [SMS AUDIT LOG] ====================")
        print(f"To: {full_phone}")
        print(f"Message:\n{message}")
        print(f"SMS URI (Mobile Devices): {sms_url}")
        print(f"Tip: Set TEXTBEE_API_KEY in .env to deliver 100% free cellular SMS via your Android phone.")
        print(f"==========================================================\n")

    return {
        "status": "dispatched" if gateway_status in ("delivered_via_textbee", "delivered_via_android", "simulated") else gateway_status,
        "gateway_status": gateway_status,
        "gateway_name": gateway_name,
        "gateway_message": gateway_message,
        "has_gateway": bool(textbee_key or android_url),
        "phone": full_phone,
        "message": message,
        "sms_url": sms_url,
    }


# Alias
send_sms = dispatch_sms
