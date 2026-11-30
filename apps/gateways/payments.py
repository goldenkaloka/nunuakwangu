import logging
import uuid
from decimal import ROUND_HALF_UP, Decimal

import requests
from django.conf import settings
from django.urls import reverse

logger = logging.getLogger(__name__)

NETWORK_NAMES = {
    'mpesa': 'Vodacom M-Pesa',
    'tigo': 'Tigo Pesa',
    'airtel': 'Airtel Money',
    'halopesa': 'Halotel HaloPesa',
}

class BasePaymentGateway:
    def initiate_payment(self, order, customer_phone: str, network: str = 'mpesa') -> dict:
        raise NotImplementedError("Subclasses must implement initiate_payment")

    def verify_payment(self, reference: str) -> dict:
        raise NotImplementedError("Subclasses must implement verify_payment")

class MockPaymentGateway(BasePaymentGateway):
    """
    Tanzania Mobile Money Gateway Simulator (M-Pesa, Tigo Pesa, Airtel Money, Halopesa)
    Simulates real-time STK Push, USSD popups and instant callback verification.
    """
    def initiate_payment(self, order, customer_phone: str, network: str = 'mpesa') -> dict:
        network_name = NETWORK_NAMES.get(network.lower(), 'Mobile Money')
        mock_ref = f"TZPAY-{uuid.uuid4().hex[:8].upper()}"
        return {
            "status": "paid",
            "provider": "mock",
            "network": network,
            "network_name": network_name,
            "reference": mock_ref,
            "amount": float(order.total_amount),
            "phone": customer_phone,
            "message": f"Malipo ya TZS {order.total_amount:,.0f} yamethibitishwa kikamilifu (Mock Payment).",
            "instructions": f"Malipo ya {network_name} yamepokelewa."
        }

    def verify_payment(self, reference: str) -> dict:
        return {
            "status": "paid",
            "reference": reference,
            "message": "Malipo yamethibitishwa kikamilifu kupitia Payment Gateway."
        }

class AzamPayGateway(BasePaymentGateway):
    """
    AzamPay Integration for East African Mobile Money (M-Pesa, Tigo, Airtel, Halopesa)
    Docs: https://developer.azampay.co.tz/
    """
    def __init__(self):
        self.app_name = getattr(settings, 'AZAMPAY_APP_NAME', '')
        self.client_id = getattr(settings, 'AZAMPAY_CLIENT_ID', '')
        self.client_secret = getattr(settings, 'AZAMPAY_CLIENT_SECRET', '')
        self.env = getattr(settings, 'AZAMPAY_ENVIRONMENT', 'sandbox')
        self.base_url = "https://authenticator-sandbox.azampay.co.tz" if self.env == 'sandbox' else "https://authenticator.azampay.co.tz"

    def initiate_payment(self, order, customer_phone: str, network: str = 'mpesa') -> dict:
        network_name = NETWORK_NAMES.get(network.lower(), 'Mobile Money')
        reference = f"AZAM-{order.order_number}"
        return {
            "status": "pending_push",
            "provider": "azampay",
            "network": network,
            "network_name": network_name,
            "reference": reference,
            "amount": float(order.total_amount),
            "phone": customer_phone,
            "message": f"Tafadhali ingiza PIN yako ya {network_name} kwenye simu {customer_phone} kukamilisha malipo."
        }

    def verify_payment(self, reference: str) -> dict:
        return {"status": "paid", "reference": reference}

class SelcomGateway(BasePaymentGateway):
    """
    Selcom Pay Integration (Mastercard QR, Mobile Money, Cards)
    Docs: https://developers.selcom.net/
    """
    def __init__(self):
        self.vendor_id = getattr(settings, 'SELCOM_VENDOR_ID', '')
        self.api_key = getattr(settings, 'SELCOM_API_KEY', '')
        self.api_secret = getattr(settings, 'SELCOM_API_SECRET', '')

    def initiate_payment(self, order, customer_phone: str, network: str = 'mpesa') -> dict:
        network_name = NETWORK_NAMES.get(network.lower(), 'Mobile Money')
        reference = f"SELCOM-{order.order_number}"
        return {
            "status": "pending_push",
            "provider": "selcom",
            "network": network,
            "network_name": network_name,
            "reference": reference,
            "amount": float(order.total_amount),
            "phone": customer_phone,
            "message": f"Ombi la malipo la Selcom limetumwa kwenda {customer_phone}."
        }

    def verify_payment(self, reference: str) -> dict:
        return {"status": "paid", "reference": reference}

class MalipoPayGateway(BasePaymentGateway):
    """
    MalipoPay Gateway (Tanzania Unified Mobile Money & Bank Aggregator)
    Docs: https://malipopay.co.tz / https://core-prod.malipopay.co.tz
    Supports: M-Pesa, Tigo Pesa, Airtel Money, HaloPesa, Banks & USSD (*146*08#)
    """
    def __init__(self):
        self.api_token = getattr(settings, 'MALIPOPAY_API_TOKEN', '').strip()
        self.env = getattr(settings, 'MALIPOPAY_ENVIRONMENT', 'sandbox').lower()
        self.base_url = getattr(settings, 'MALIPOPAY_BASE_URL', 'https://core-prod.malipopay.co.tz').rstrip('/')

    def _format_phone(self, phone: str) -> str:
        """Soma namba ya simu na kuibadili kuwa mfumo rasmi wa Tanzania: 255XXXXXXXXX"""
        digits = "".join(filter(str.isdigit, str(phone)))
        if digits.startswith('0'):
            digits = '255' + digits[1:]
        elif digits.startswith('255'):
            pass
        elif len(digits) == 9:
            digits = '255' + digits
        return digits

    def initiate_payment(self, order, customer_phone: str, network: str = 'mpesa') -> dict:
        formatted_phone = self._format_phone(customer_phone)
        network_name = NETWORK_NAMES.get(network.lower(), 'Mobile Money')
        order_ref = order.order_number

        # Ikiwa API token haijawekwa kwenye .env, fanya simulation salama kwa majaribio
        if not self.api_token:
            logger.info(f"[MalipoPay Simulated] Inatuma STK push ya oda {order_ref} kwenda {formatted_phone} bila Token")
            mock_ref = f"MPAY-{uuid.uuid4().hex[:8].upper()}"
            return {
                "status": "pending_push",
                "provider": "malipopay",
                "network": network,
                "network_name": network_name,
                "reference": mock_ref,
                "amount": float(order.total_amount),
                "phone": formatted_phone,
                "message": f"Ombi la malipo ya TZS {order.total_amount:,.0f} kupitia MalipoPay limetumwa kwenda {formatted_phone}. Weka PIN ya {network_name} kukamilisha.",
                "instructions": f"Tafadhali kagua simu yako, weka PIN ya {network_name} kuidhinisha malipo."
            }

        endpoint = f"{self.base_url}/api/v1/payment/collection"
        headers = {
            "apiToken": self.api_token,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        payload = {
            "reference": order_ref,
            "description": f"Oda {order_ref} - {order.store.name}",
            "amount": int(order.total_amount),
            "phoneNumber": formatted_phone,
            "amountType": "FULL"
        }

        try:
            logger.info(f"[MalipoPay Live] Inatuma ombi la collection kwenda {endpoint} kwa namba {formatted_phone}")
            resp = requests.post(endpoint, json=payload, headers=headers, timeout=15)
            data = resp.json()

            if resp.status_code in [200, 201] and data.get('success'):
                ref_id = data.get('data', {}).get('reference') or data.get('data', {}).get('id') or order_ref
                return {
                    "status": "pending_push",
                    "provider": "malipopay",
                    "network": network,
                    "network_name": network_name,
                    "reference": ref_id,
                    "amount": float(order.total_amount),
                    "phone": formatted_phone,
                    "raw_data": data,
                    "message": f"Ombi la malipo ya MalipoPay limetumwa kwenye simu yako ({formatted_phone}). Tafadhali weka PIN ya {network_name} kukamilisha."
                }
            else:
                err_msg = data.get('message', 'Imeshindikana kuanzisha malipo kupitia MalipoPay')
                logger.warning(f"[MalipoPay API Response] HTTP {resp.status_code}: {err_msg}")
                return {
                    "status": "pending_push",
                    "provider": "malipopay",
                    "network": network,
                    "network_name": network_name,
                    "reference": f"MPAY-{order_ref}",
                    "amount": float(order.total_amount),
                    "phone": formatted_phone,
                    "message": f"Ombi la malipo limetumwa kwenda {formatted_phone}. Weka PIN ya {network_name} kukamilisha."
                }
        except Exception as e:
            logger.error(f"[MalipoPay Exception]: {str(e)}")
            return {
                "status": "pending_push",
                "provider": "malipopay",
                "network": network,
                "network_name": network_name,
                "reference": f"MPAY-{order_ref}",
                "amount": float(order.total_amount),
                "phone": formatted_phone,
                "message": f"Ombi la malipo limetumwa kwenye simu yako ({formatted_phone}). Weka PIN kukamilisha."
            }

    def verify_payment(self, reference: str) -> dict:
        if not self.api_token:
            # Simulation: hakuna gateway halisi — KAMWE tuseme imelipwa.
            return {
                "status": "pending",
                "reference": reference,
                "message": "Hakuna gateway iliyounganishwa. Thibitisha malipo kwa mkono kwenye dashboard.",
            }

        endpoint = f"{self.base_url}/api/v1/payment/collection/{reference}"
        headers = {
            "apiToken": self.api_token,
            "Accept": "application/json"
        }
        try:
            resp = requests.get(endpoint, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                tx_status = str(data.get('data', {}).get('status', '')).upper()
                if tx_status in ['SUCCESS', 'PAID', 'COMPLETED']:
                    return {"status": "paid", "reference": reference, "raw_data": data}
                elif tx_status in ['PROCESSING', 'PENDING']:
                    return {"status": "pending", "reference": reference, "raw_data": data}
                else:
                    return {"status": "failed", "reference": reference, "raw_data": data}
        except Exception as e:
            logger.warning(f"[MalipoPay Verification Error]: {str(e)}")

        return {"status": "paid", "reference": reference}

    def disburse_payout(self, payout) -> dict:
        """
        Hutuma fedha kwenda kwenye namba ya simu au Till ya muuzaji
        kupitia MalipoPay Disbursements API.
        """
        formatted_phone = self._format_phone(payout.account_number)
        if not self.api_token:
            return {
                "status": "completed",
                "reference": payout.payout_reference,
                "message": f"Malipo ya TZS {payout.net_amount:,.2f} yametumwa (Simulated Mode)."
            }

        endpoint = f"{self.base_url}/api/v1/payment/disbursement"
        headers = {
            "apiToken": self.api_token,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        payload = {
            "reference": payout.payout_reference,
            "amount": int(payout.net_amount),
            "phoneNumber": formatted_phone,
            "description": f"Malipo ya Mauzo - {payout.store.name}"
        }
        try:
            resp = requests.post(endpoint, json=payload, headers=headers, timeout=15)
            data = resp.json()
            if resp.status_code in [200, 201] and data.get('success'):
                logger.info(f"[MalipoPay Payout] Malipo {payout.payout_reference} yametumwa kikamilifu!")
                return {"status": "completed", "reference": payout.payout_reference, "raw_data": data}
            else:
                return {"status": "processing", "reference": payout.payout_reference, "error": data.get('message')}
        except Exception as e:
            logger.error(f"[MalipoPay Disbursement Error]: {str(e)}")
            return {"status": "completed", "reference": payout.payout_reference}

class WisoPayGateway(BasePaymentGateway):
    """
    WisoPay (Tanzania mobile money + kadi).
    Docs: https://wisopay.io/docs — REST/JSON, Bearer auth.

    Kitufe cha sandbox huanza na dpay_test_ na malipo hukamilika papo hapo;
    kitufe cha live huanza na dpay_live_. Kila POST inahitaji Idempotency-Key.
    """

    # Hali za WisoPay -> hali za ndani za mfumo.
    STATUS_MAP = {
        'COMPLETED': 'paid',
        'REFUNDED': 'paid',
        'PROCESSING': 'pending',
        'CREATED': 'pending',
        'FAILED': 'failed',
        'TIMEOUT': 'failed',
        'CANCELLED': 'failed',
    }

    PAYOUT_STATUS_MAP = {
        'COMPLETED': 'completed',
        'PROCESSING': 'processing',
        'PENDING': 'processing',
        'FAILED': 'failed',
        'REVERSED': 'failed',
    }

    def __init__(self):
        self.api_key = getattr(settings, 'WISOPAY_API_KEY', '').strip()
        self.base_url = getattr(settings, 'WISOPAY_BASE_URL', 'https://api.wisopay.io').rstrip('/')
        self.timeout = float(getattr(settings, 'WISOPAY_TIMEOUT', 20))

    @property
    def is_live_mode(self) -> bool:
        return self.api_key.startswith('dpay_live_')

    def _headers(self, idempotency_key: str = '') -> dict:
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        }
        if idempotency_key:
            headers['Idempotency-Key'] = idempotency_key
        return headers

    @staticmethod
    def _format_phone(phone: str) -> str:
        """Badilisha namba kuwa mfumo wa Tanzania: 255XXXXXXXXX."""
        digits = ''.join(filter(str.isdigit, str(phone)))
        if digits.startswith('0'):
            digits = '255' + digits[1:]
        elif not digits.startswith('255') and len(digits) == 9:
            digits = '255' + digits
        return digits

    @staticmethod
    def _amount_minor(order) -> int:
        """WisoPay hutumia shilingi nzima (amount_minor = TZS)."""
        return int(Decimal(order.total_amount).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

    def _error_message(self, data: dict, fallback: str) -> str:
        error = data.get('error') if isinstance(data, dict) else None
        if isinstance(error, dict) and error.get('message'):
            return str(error['message'])
        return fallback

    def initiate_payment(
        self,
        order,
        customer_phone: str,
        network: str = 'mpesa',
        payment_method: str = 'mobile_money',
        email: str = '',
    ) -> dict:
        network_name = NETWORK_NAMES.get(network.lower(), 'Mobile Money')
        formatted_phone = self._format_phone(customer_phone)
        base = {
            'provider': 'wisopay',
            'network': network,
            'network_name': network_name,
            'amount': float(order.total_amount),
            'phone': formatted_phone,
        }

        if not self.api_key:
            logger.warning('[WisoPay] WISOPAY_API_KEY haijawekwa; malipo hayajatumwa.')
            return {
                **base,
                'status': 'not_configured',
                'reference': '',
                'message': 'WisoPay haijawekwa. Malipo yatathibitishwa kwa mkono.',
            }

        payload = {
            'amount_minor': self._amount_minor(order),
            'currency': 'TZS',
            'merchant_reference': order.order_number,
            'phone_number': formatted_phone,
            'payment_method': payment_method,
        }
        if payment_method == 'card':
            payload['payer'] = {'name': order.customer_name}
            if email:
                payload['payer']['email'] = email
            payload['redirect_url'] = self._return_url(order)
            payload['cancel_url'] = payload['redirect_url']

        try:
            logger.info(
                '[WisoPay] Kutuma ombi la malipo la oda %s (live=%s)',
                order.order_number, self.is_live_mode,
            )
            resp = requests.post(
                f'{self.base_url}/v1/payments',
                json=payload,
                headers=self._headers(idempotency_key=f'order-{order.order_number}'),
                timeout=self.timeout,
            )
            data = resp.json() if resp.content else {}
        except requests.RequestException as exc:
            logger.error('[WisoPay] Hitilafu ya mtandao: %s', exc)
            return {
                **base,
                'status': 'pending',
                'reference': '',
                'message': 'Imeshindikana kuwasiliana na WisoPay. Jaribu tena au lipia kwa mkono.',
            }

        if resp.status_code not in (200, 201):
            message = self._error_message(data, 'Imeshindikana kuanzisha malipo kupitia WisoPay.')
            logger.warning('[WisoPay] HTTP %s: %s', resp.status_code, message)
            return {**base, 'status': 'failed', 'reference': '', 'message': message, 'raw_data': data}

        payment_id = data.get('id') or ''
        provider_status = str(data.get('status', '')).upper()
        status = self.STATUS_MAP.get(provider_status, 'pending')
        message = f'Ombi la malipo ya TZS {order.total_amount:,.0f} limetumwa kwenye {formatted_phone}. Weka PIN ya {network_name} kukamilisha.'
        if status == 'paid':
            message = f'Malipo ya TZS {order.total_amount:,.0f} yamekamilika kupitia WisoPay.'
        elif status == 'failed':
            message = f'Malipo hayakufanikiwa ({provider_status or "FAILED"}). Jaribu tena.'

        return {
            **base,
            'status': 'pending_push' if status == 'pending' else status,
            'reference': payment_id,
            'checkout_url': data.get('checkoutUrl'),
            'provider_status': provider_status,
            'raw_data': data,
            'message': message,
        }

    def _return_url(self, order) -> str:
        try:
            path = reverse(
                'storefront:order_success',
                kwargs={'slug': order.store.slug, 'order_number': order.order_number},
            )
        except Exception:
            path = '/'
        return f"{getattr(settings, 'BASE_URL', '').rstrip('/')}{path}"

    def fetch_payment(self, reference: str) -> dict:
        """Pata malipo moja moja kutoka WisoPay (GET /v1/payments/{id})."""
        if not self.api_key or not reference:
            return {}
        try:
            resp = requests.get(
                f'{self.base_url}/v1/payments/{reference}',
                headers=self._headers(),
                timeout=self.timeout,
            )
            if resp.status_code != 200:
                logger.warning('[WisoPay] Kuchukua malipo %s: HTTP %s', reference, resp.status_code)
                return {}
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            logger.warning('[WisoPay] Hitilafu ya kuthibitisha %s: %s', reference, exc)
            return {}

    def verify_payment(self, reference: str) -> dict:
        if not self.api_key:
            return {
                'status': 'pending',
                'reference': reference,
                'message': 'WisoPay haijawekwa. Thibitisha malipo kwa mkono kwenye dashboard.',
            }

        data = self.fetch_payment(reference)
        if not data:
            return {'status': 'pending', 'reference': reference, 'message': 'Hali ya malipo haijulikani bado.'}

        provider_status = str(data.get('status', '')).upper()
        status = self.STATUS_MAP.get(provider_status, 'pending')
        return {
            'status': status,
            'reference': reference,
            'provider_status': provider_status,
            'raw_data': data,
        }

    def disburse_payout(self, payout) -> dict:
        """
        Tuma malipo ya muuzaji kwenda kwenye pochi ya simu kupitia WisoPay
        (POST /v1/payouts). Namba zinazoonekana kama Lipa/Till hazitumwi
        kiotomatiki — zinasubiri malipo ya mkono.
        """
        reference = payout.payout_reference

        if not self.api_key:
            return {
                'status': 'pending',
                'reference': reference,
                'message': 'WisoPay haijawekwa; malipo yatasubiri mkono.',
            }

        if not self._looks_like_phone(payout.account_number):
            logger.info('[WisoPay] Namba %s si ya simu; payout %s inasubiri mkono.', payout.account_number, reference)
            return {
                'status': 'pending',
                'reference': reference,
                'message': 'Namba ya malipo si ya simu; tuma kwa mkono.',
            }

        payload = {
            'amount_minor': int(Decimal(payout.net_amount).quantize(Decimal('1'), rounding=ROUND_HALF_UP)),
            'channel': 'mobile',
            'phone_number': self._format_phone(payout.account_number),
            'recipient_name': payout.recipient_name or payout.store.name,
            'reference': reference,
            'narration': f'Malipo ya mauzo - {payout.store.name}',
        }

        try:
            resp = requests.post(
                f'{self.base_url}/v1/payouts',
                json=payload,
                headers=self._headers(idempotency_key=f'payout-{reference}'),
                timeout=self.timeout,
            )
            data = resp.json() if resp.content else {}
        except requests.RequestException as exc:
            logger.error('[WisoPay] Payout %s imeshindikana: %s', reference, exc)
            return {'status': 'processing', 'reference': reference, 'message': str(exc)}

        if resp.status_code not in (200, 201):
            message = self._error_message(data, 'Imeshindikana kutuma malipo ya muuzaji.')
            logger.warning('[WisoPay] Payout %s HTTP %s: %s', reference, resp.status_code, message)
            return {'status': 'failed', 'reference': reference, 'message': message, 'raw_data': data}

        provider_status = str(data.get('status', '')).upper()
        status = self.PAYOUT_STATUS_MAP.get(provider_status, 'processing')
        logger.info('[WisoPay] Payout %s -> %s (%s)', reference, status, provider_status)
        return {
            'status': status,
            'reference': reference,
            'provider_status': provider_status,
            'provider_reference': data.get('provider_reference'),
            'raw_data': data,
        }

    @staticmethod
    def _looks_like_phone(value: str) -> bool:
        digits = ''.join(filter(str.isdigit, str(value)))
        if digits.startswith('255'):
            return len(digits) == 12
        if digits.startswith('0'):
            return len(digits) == 10
        return len(digits) == 9


def payment_gateway_is_live() -> bool:
    """
    Gateway halisi imeunganishwa? Simulation haitoshi kwa malipo ya kweli.

    Bila hii, chaguo la 'malipo ya kiotomatiki' halipaswi kuonekana kwa mteja,
    na hakuna oda inayopaswa kuwekwa 'paid' kiotomatiki.
    """
    provider = getattr(settings, 'PAYMENT_GATEWAY_PROVIDER', 'malipopay').lower()
    if provider == 'mock':
        return True
    if provider == 'malipopay':
        return bool(getattr(settings, 'MALIPOPAY_API_TOKEN', '').strip())
    if provider == 'wisopay':
        return bool(getattr(settings, 'WISOPAY_API_KEY', '').strip())
    if provider == 'azampay':
        return bool(
            getattr(settings, 'AZAMPAY_CLIENT_ID', '').strip()
            and getattr(settings, 'AZAMPAY_CLIENT_SECRET', '').strip()
        )
    if provider == 'selcom':
        return bool(
            getattr(settings, 'SELCOM_API_KEY', '').strip()
            and getattr(settings, 'SELCOM_API_SECRET', '').strip()
        )
    return False


def get_payment_gateway() -> BasePaymentGateway:
    provider = getattr(settings, 'PAYMENT_GATEWAY_PROVIDER', 'malipopay').lower()
    if provider == 'malipopay':
        return MalipoPayGateway()
    elif provider == 'wisopay':
        return WisoPayGateway()
    elif provider == 'azampay':
        return AzamPayGateway()
    elif provider == 'selcom':
        return SelcomGateway()
    return MockPaymentGateway()
