import logging
import time

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


def _normalize_phone(raw) -> str:
    digits = "".join(filter(str.isdigit, str(raw or '')))
    if digits.startswith('00'):
        digits = digits[2:]
    try:
        from apps.accounts.utils import normalize_tz_phone

        normalized = normalize_tz_phone(digits)
        if normalized:
            return normalized
    except Exception:
        pass
    return digits


class BaseSMSGateway:
    def send_sms(self, to_phone: str, message: str) -> dict:
        raise NotImplementedError("Subclasses must implement send_sms method")

class ConsoleSMSGateway(BaseSMSGateway):
    """
    Console logger SMS gateway for local development and testing.
    Prints the formatted SMS directly to the logs/terminal.
    """
    def send_sms(self, to_phone: str, message: str) -> dict:
        log_banner = (
            f"\n{'='*50}\n"
            f"📱 [DEV SMS GATEWAY] To: {to_phone}\n"
            f"💬 Message:\n{message}\n"
            f"{'='*50}\n"
        )
        # Windows console (cp1252) haiwezi emoji — usivunje uthibitisho wa oda
        try:
            print(log_banner)
        except UnicodeEncodeError:
            print(log_banner.encode('ascii', 'replace').decode('ascii'))
        logger.info(f"SMS Sent to {to_phone}: {message[:40]}...")
        return {"status": "success", "provider": "console", "recipient": to_phone}

class BeemSMSGateway(BaseSMSGateway):
    """
    Beem Africa SMS Gateway (Tanzania), same account/sender used by OrbitR.
    Docs: https://docs.beem.africa/
    """
    def __init__(self):
        self.api_key = getattr(settings, 'BEEM_API_KEY', '')
        self.secret_key = getattr(settings, 'BEEM_SECRET_KEY', '')
        self.sender_id = getattr(settings, 'BEEM_SENDER_ID', 'NUNUAKWANGU')
        base_url = str(getattr(settings, 'BEEM_BASE_URL', 'https://apisms.beem.africa')).rstrip('/')
        self.url = f"{base_url}/v1/send"
        self.timeout = float(getattr(settings, 'BEEM_TIMEOUT', 30))
        self.retries = max(1, int(getattr(settings, 'BEEM_RETRIES', 2)))

    def send_sms(self, to_phone: str, message: str) -> dict:
        if not self.api_key or not self.secret_key:
            logger.error("Beem SMS skipped: BEEM_API_KEY/BEEM_SECRET_KEY missing")
            return {"status": "failed", "provider": "beem", "error": "missing credentials"}
        if not self.sender_id:
            logger.error("Beem SMS skipped: BEEM_SENDER_ID missing")
            return {"status": "failed", "provider": "beem", "error": "missing sender id"}

        phone = _normalize_phone(to_phone)
        payload = {
            "source_addr": self.sender_id,
            "schedule_time": "",
            "encoding": 0,
            "message": message,
            "recipients": [{"recipient_id": 1, "dest_addr": phone}],
        }

        response = None
        last_error = None
        for attempt in range(1, self.retries + 1):
            try:
                response = requests.post(
                    self.url,
                    json=payload,
                    auth=(self.api_key, self.secret_key),
                    headers={"Content-Type": "application/json"},
                    timeout=self.timeout,
                )
                break
            except requests.RequestException as exc:
                last_error = str(exc)
                logger.error(
                    "Beem SMS request failed (attempt %s/%s): %s",
                    attempt, self.retries, exc,
                )
                if attempt < self.retries:
                    time.sleep(1)

        if response is None:
            return {"status": "failed", "provider": "beem", "error": last_error}

        try:
            data = response.json()
        except ValueError:
            data = {}
        logger.info(
            "Beem SMS response: to=%s status=%s request_id=%s body=%s",
            phone, response.status_code, data.get("request_id") if isinstance(data, dict) else None,
            response.text[:300],
        )

        if response.status_code not in (200, 201):
            return {"status": "failed", "provider": "beem", "error": f"HTTP {response.status_code}"}
        if isinstance(data, dict) and data.get("successful") is False:
            return {"status": "failed", "provider": "beem", "error": data.get("message", "rejected")}

        return {
            "status": "success",
            "provider": "beem",
            "recipient": phone,
            "request_id": data.get("request_id") if isinstance(data, dict) else None,
        }

class NextSMSGateway(BaseSMSGateway):
    """
    NextSMS Tanzania SMS Gateway integration.
    """
    def __init__(self):
        self.username = getattr(settings, 'NEXTSMS_USERNAME', '')
        self.password = getattr(settings, 'NEXTSMS_PASSWORD', '')
        self.sender_id = getattr(settings, 'NEXTSMS_SENDER_ID', 'NUNUAKWANGU')
        self.url = 'https://messaging-service.co.tz/api/sms/v1/text/single'

    def send_sms(self, to_phone: str, message: str) -> dict:
        phone = "".join(filter(str.isdigit, to_phone))
        if phone.startswith('0'):
            phone = '255' + phone[1:]

        payload = {
            "from": self.sender_id,
            "to": phone,
            "text": message
        }

        try:
            response = requests.post(
                self.url,
                json=payload,
                auth=(self.username, self.password),
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                timeout=10
            )
            return response.json()
        except Exception as e:
            logger.error(f"NextSMS Error: {e}")
            return {"status": "failed", "error": str(e)}

class AfricasTalkingGateway(BaseSMSGateway):
    """
    Africa's Talking SMS Gateway integration.
    """
    def __init__(self):
        self.username = getattr(settings, 'AFRICAS_TALKING_USERNAME', 'sandbox')
        self.api_key = getattr(settings, 'AFRICAS_TALKING_API_KEY', '')
        self.sender_id = getattr(settings, 'AFRICAS_TALKING_SENDER_ID', '')
        self.url = 'https://api.africastalking.com/version1/messaging'

    def send_sms(self, to_phone: str, message: str) -> dict:
        phone = "".join(filter(str.isdigit, to_phone))
        if phone.startswith('0'):
            phone = '+255' + phone[1:]
        elif not phone.startswith('+'):
            phone = '+' + phone

        data = {
            "username": self.username,
            "to": phone,
            "message": message,
        }
        if self.sender_id:
            data["from"] = self.sender_id

        try:
            response = requests.post(
                self.url,
                data=data,
                headers={"apiKey": self.api_key, "Accept": "application/json"},
                timeout=10
            )
            return response.json()
        except Exception as e:
            logger.error(f"AfricasTalking SMS Error: {e}")
            return {"status": "failed", "error": str(e)}

def get_sms_gateway() -> BaseSMSGateway:
    provider = getattr(settings, 'SMS_GATEWAY_PROVIDER', 'console').lower()
    if provider == 'beem':
        return BeemSMSGateway()
    elif provider == 'nextsms':
        return NextSMSGateway()
    elif provider == 'africas_talking':
        return AfricasTalkingGateway()
    return ConsoleSMSGateway()
