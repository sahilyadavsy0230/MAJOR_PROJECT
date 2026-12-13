"""
SMS Notification Service for Prashant Group (Company Branch).
Supports TextBee Android SIM Gateway (with retry) and clean console fallback.
"""

from typing import Dict, Any
import requests
from backend.app.config import settings


def clean_phone_number(phone: str) -> str:
    if not phone:
        return ""
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if digits.startswith("91") and len(digits) == 12:
        return digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        return digits[1:]
    return digits[-10:] if len(digits) >= 10 else digits


def dispatch_sms(to_phone: str, message: str) -> Dict[str, Any]:
    clean = clean_phone_number(to_phone)
    if not clean:
        return {"status": "skipped", "gateway_status": "skipped", "phone": "", "message": message}

    full_phone = f"+91{clean}"
    textbee_key = getattr(settings, "TEXTBEE_API_KEY", "").strip()
    textbee_device_id = getattr(settings, "TEXTBEE_DEVICE_ID", "").strip()

    if textbee_key:
        url = "https://api.textbee.dev/api/v1/gateway/send-sms"
        payload: Dict[str, Any] = {"recipients": [full_phone], "message": message}
        if textbee_device_id:
            payload["deviceId"] = textbee_device_id
        headers = {"x-api-key": textbee_key, "Content-Type": "application/json"}

        for attempt in range(2):
            try:
                resp = requests.post(url, json=payload, headers=headers, timeout=15)
                try:
                    data = resp.json()
                except Exception:
                    data = {"message": resp.text}
                if resp.status_code in (200, 201) and (data.get("success") or data.get("data") or data.get("smsBatchId")):
                    print(f"[TEXTBEE SMS SENT] {full_phone}: {data}")
                    return {"status": "dispatched", "gateway_status": "delivered_via_textbee", "phone": full_phone}
                if attempt == 0 and "deviceId" in payload:
                    payload.pop("deviceId", None)
                    continue
                return {"status": "gateway_failed", "gateway_status": "gateway_failed", "phone": full_phone, "detail": str(data)}
            except requests.RequestException as err:
                if attempt == 0:
                    continue
                return {"status": "gateway_error", "gateway_status": "gateway_error", "phone": full_phone, "detail": str(err)}

    print(f"[SMS AUDIT LOG] To: {full_phone}\n{message}")
    return {"status": "dispatched", "gateway_status": "simulated", "phone": full_phone, "message": message}
