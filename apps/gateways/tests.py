from django.test import TestCase, override_settings

from apps.gateways.payments import MalipoPayGateway, payment_gateway_is_live


class GatewaySafetyTests(TestCase):
    """Bila gateway halisi, hakuna malipo yanayopaswa kuonekana 'paid'."""

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
    def test_simulation_never_reports_paid(self):
        result = MalipoPayGateway().verify_payment('MPAY-TEST123')

        self.assertNotEqual(result['status'], 'paid')
        self.assertEqual(result['status'], 'pending')

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='')
    def test_gateway_is_not_live_without_token(self):
        self.assertFalse(payment_gateway_is_live())

    @override_settings(PAYMENT_GATEWAY_PROVIDER='malipopay', MALIPOPAY_API_TOKEN='live-token')
    def test_gateway_is_live_with_token(self):
        self.assertTrue(payment_gateway_is_live())
