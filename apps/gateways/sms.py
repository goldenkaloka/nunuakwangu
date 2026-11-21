import logging
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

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
    Beem Africa SMS Gateway integration (Tanzania & East Africa).
    Docs: https://docs.beem.africa/
    """
    def __init__(self):
        self.api_key = getattr(settings, 'BEEM_API_KEY', '')
        self.secret_key = getattr(settings, 'BEEM_SECRET_KEY', '')
        self.sender_id = getattr(settings, 'BEEM_SENDER_ID', 'NUNUAKWANGU')
        self.url = 'https://apisms.beem.africa/v1/send'

    def send_sms(self, to_phone: str, message: str) -> dict:
        # Format phone to international e.g. 255XXXXXXXXX
        phone = "".join(filter(str.isdigit, to_phone))
        if phone.startswith('0'):
            phone = '255' + phone[1:]

        payload = {
            "source_addr": self.sender_id,
            "encoding": 0,
            "schedule_time": "",
            "message": message,
            "recipients": [{"recipient_id": 1, "dest_addr": phone}]
        }
        
        try:
            response = requests.post(
                self.url,
                json=payload,
                auth=(self.api_key, self.secret_key),
                headers={"Content-Type": "application/json"},
                timeout=10
            )
            return response.json()
        except Exception as e:
            logger.error(f"Beem SMS Error: {e}")
            return {"status": "failed", "error": str(e)}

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
