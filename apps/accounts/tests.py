import re
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from apps.accounts.forms import SimpleSellerRegistrationForm
from apps.accounts.utils import normalize_tz_phone, phones_match
from apps.accounts.views import (
    PASSWORD_RESET_SESSION_KEY,
    login_view,
    password_reset_verify_view,
    password_reset_view,
    register_view,
)
from apps.stores.models import Store

User = get_user_model()


def build_request(factory, method, url, data=None):
    """Unda request yenye session + messages kwa views zinazozihitaji."""
    request = factory.post(url, data) if method == 'POST' else factory.get(url)
    request.user = AnonymousUser()
    SessionMiddleware(lambda r: None).process_request(request)
    request.session.save()
    MessageMiddleware(lambda r: None).process_request(request)
    return request


def registration_payload(**overrides):
    payload = {
        'business_name': 'Duka la Test',
        'phone_number': '0712345678',
        'password': 'password123',
        'password_confirm': 'password123',
    }
    payload.update(overrides)
    return payload


class SellerRegistrationTests(TestCase):
    """Usajili wa muuzaji na namba ya kupokelea malipo (Lipa Namba).

    Kumbuka: hatutumii client.assertRedirects/assertFormError kwa sababu
    Django 5.1 haitumii Python 3.14 vizuri kwenye template instrumentation.
    """

    url = reverse('accounts:register')

    def test_register_without_lipa_namba_uses_whatsapp_fallback(self):
        """Bila Lipa Namba, store inaumbwa na sehemu za malipo zinabaki tupu."""
        response = self.client.post(self.url, registration_payload())

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], f"{reverse('dashboard:appearance')}?welcome=1")

        store = Store.objects.get(slug='duka-la-test')
        self.assertEqual(store.whatsapp_number, '255712345678')
        self.assertEqual(store.lipa_namba_type, '')
        self.assertEqual(store.lipa_namba_number, '')
        self.assertEqual(store.lipa_namba_name, '')

    def test_register_with_full_lipa_namba_is_saved(self):
        """Lipa Namba kamili (aina, namba, jina) inahifadhiwa kwenye store."""
        response = self.client.post(self.url, registration_payload(
            business_name='Juma Fashions',
            lipa_namba_type='M-Pesa Till',
            lipa_namba_number='543 2100',
            lipa_namba_name='JUMA FASHIONS TILL',
        ))

        self.assertEqual(response.status_code, 302)

        store = Store.objects.get(slug='juma-fashions')
        self.assertEqual(store.lipa_namba_type, 'M-Pesa Till')
        # Nafasi huondolewa kwenye namba
        self.assertEqual(store.lipa_namba_number, '5432100')
        self.assertEqual(store.lipa_namba_name, 'JUMA FASHIONS TILL')

    def test_lipa_namba_name_is_optional(self):
        """Jina la Till ni hiari — template hutumia jina la duka kama lipo wazi."""
        response = self.client.post(self.url, registration_payload(
            lipa_namba_type='Tigo Lipa',
            lipa_namba_number='0754000111',
        ))

        self.assertEqual(response.status_code, 302)

        store = Store.objects.get(slug='duka-la-test')
        self.assertEqual(store.lipa_namba_number, '0754000111')
        self.assertEqual(store.lipa_namba_name, '')


class LipaNambaFormValidationTests(TestCase):
    """Uthibitisho wa fields za malipo kwenye form yenyewe."""

    url = reverse('accounts:register')

    def test_form_is_valid_without_any_payment_details(self):
        form = SimpleSellerRegistrationForm(data=registration_payload())
        self.assertTrue(form.is_valid(), form.errors)

    def test_form_is_valid_with_full_payment_details(self):
        form = SimpleSellerRegistrationForm(data=registration_payload(
            lipa_namba_type='Airtel Money',
            lipa_namba_number='0754-000-111',
            lipa_namba_name='DUKA LA TEST',
        ))
        self.assertTrue(form.is_valid(), form.errors)
        # Dash pia huondolewa
        self.assertEqual(form.cleaned_data['lipa_namba_number'], '0754000111')

    def test_number_without_type_is_rejected(self):
        """Namba imewekwa lakini aina haijachaguliwa."""
        form = SimpleSellerRegistrationForm(data=registration_payload(
            lipa_namba_number='5432100',
        ))

        self.assertFalse(form.is_valid())
        self.assertIn('lipa_namba_type', form.errors)
        self.assertEqual(
            form.errors['lipa_namba_type'][0],
            'Chagua aina ya namba ya malipo uliyoweka.',
        )

    def test_type_without_number_is_rejected(self):
        """Aina imechaguliwa lakini namba haipo."""
        form = SimpleSellerRegistrationForm(data=registration_payload(
            lipa_namba_type='M-Pesa Till',
        ))

        self.assertFalse(form.is_valid())
        self.assertIn('lipa_namba_number', form.errors)
        self.assertEqual(
            form.errors['lipa_namba_number'][0],
            'Weka namba yako ya malipo au iondoe aina uliyochagua.',
        )

    def test_no_store_is_created_when_validation_fails(self):
        """Usajili usio sahihi hauum bi store."""
        request = RequestFactory().post(
            reverse('accounts:register'),
            registration_payload(lipa_namba_number='5432100'),
        )
        request.user = AnonymousUser()

        response = register_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Store.objects.filter(slug='duka-la-test').exists())


class RegisterPageRenderingTests(TestCase):
    """Ukurasa wa kusajili unaonyesha fields tatu za malipo."""

    def setUp(self):
        self.factory = RequestFactory()

    def test_register_page_lists_payment_fields(self):
        request = self.factory.get(reverse('accounts:register'))
        request.user = AnonymousUser()

        response = register_view(request)
        content = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('name="lipa_namba_type"', content)
        self.assertIn('name="lipa_namba_number"', content)
        self.assertIn('name="lipa_namba_name"', content)
        self.assertIn('Namba ya Kupokelea Malipo', content)
        # Chaguo kuu za aina za namba za Tanzania
        self.assertIn('M-Pesa Till', content)
        self.assertIn('Tigo Lipa', content)


class SellerLoginTests(TestCase):
    """Kuingia dukani — hasa njia ya kosa (ilikuwa inatoa 500)."""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='muuzaji',
            password='password123',
            phone_number='0712345678',
            is_seller=True,
        )
        self.url = reverse('accounts:login')

    def test_wrong_password_returns_page_not_500(self):
        """Nenosiri baya linapaswa kuonyesha ujumbe, si 500."""
        request = build_request(
            self.factory, 'POST', self.url,
            {'username': 'muuzaji', 'password': 'nenosiri-baya'},
        )

        response = login_view(request)
        content = response.content.decode('utf-8')

        self.assertEqual(response.status_code, 200)
        self.assertIn('Namba ya simu au nenosiri si sahihi.', content)
        self.assertIn('name="username"', content)

    def test_login_with_username_redirects_to_dashboard(self):
        request = build_request(
            self.factory, 'POST', self.url,
            {'username': 'muuzaji', 'password': 'password123'},
        )

        response = login_view(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], reverse('dashboard:overview'))

    def test_login_with_phone_number_works(self):
        """Unaweza kuingia kwa namba ya simu badala ya username."""
        request = build_request(
            self.factory, 'POST', self.url,
            {'username': '0712345678', 'password': 'password123'},
        )

        response = login_view(request)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], reverse('dashboard:overview'))


class PhoneUtilsTests(TestCase):
    """Namba za simu zinarekebishwa kwenda mfumo mmoja wa 255."""

    def test_normalizes_local_and_international_formats(self):
        for raw in ('0712345678', '712345678', '+255712345678', '255 712 345 678'):
            self.assertEqual(normalize_tz_phone(raw), '255712345678', raw)

    def test_rejects_invalid_numbers(self):
        for raw in ('', '12345', '0812345678', '0754-abc-678', None):
            self.assertIsNone(normalize_tz_phone(raw), raw)

    def test_phones_match_across_formats(self):
        self.assertTrue(phones_match('0712345678', '+255712345678'))
        self.assertFalse(phones_match('0712345678', '0765432109'))


class RegistrationAntiSpamTests(TestCase):
    """Honeypot na uthibitisho wa namba ya simu wakati wa kusajili."""

    url = reverse('accounts:register')

    def setUp(self):
        self.factory = RequestFactory()

    def test_honeypot_field_blocks_registration(self):
        request = build_request(
            self.factory, 'POST', self.url,
            registration_payload(company_website='http://spam.example'),
        )

        response = register_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Store.objects.filter(slug='duka-la-test').exists())

    def test_invalid_phone_is_rejected(self):
        request = build_request(
            self.factory, 'POST', self.url,
            registration_payload(phone_number='12345'),
        )

        response = register_view(request)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(phone_number='12345').exists())

    def test_phone_is_stored_in_canonical_format(self):
        self.client.post(self.url, registration_payload(phone_number='0712 345 678'))

        user = User.objects.get(phone_number='255712345678')
        self.assertEqual(Store.objects.get(owner=user).whatsapp_number, '255712345678')


class LoginLockoutTests(TestCase):
    """Jaribio la nenosiri mara 5 mfululizo linafunga akaunti kwa muda."""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='muuzaji_lock',
            password='password123',
            phone_number='0766666666',
            is_seller=True,
        )
        self.url = reverse('accounts:login')

    def _login(self, password):
        request = build_request(
            self.factory, 'POST', self.url,
            {'username': 'muuzaji_lock', 'password': password},
        )
        return request, login_view(request)

    def test_locked_out_after_repeated_failures(self):
        for _ in range(settings.AXES_FAILURE_LIMIT):
            self._login('nenosiri-baya')

        request, response = self._login('password123')

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', request.session)


class PasswordResetFlowTests(TestCase):
    """Kubadilisha nenosiri kwa msimbo wa SMS."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='muuzaji_reset',
            password='password123',
            phone_number='0777777777',
            is_seller=True,
        )
        self.factory = RequestFactory()
        self.sent = []
        self.reset_state = None

        class FakeGateway:
            def send_sms(inner, phone, message):
                self.sent.append((phone, message))

        self.patcher = patch('apps.gateways.sms.get_sms_gateway', return_value=FakeGateway())
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def _request_reset(self, phone):
        request = build_request(
            self.factory, 'POST', reverse('accounts:password_reset'),
            {'phone_number': phone},
        )
        return request, password_reset_view(request)

    def _request_code(self):
        request, response = self._request_reset('0777777777')
        self.assertEqual(response.status_code, 302)
        self.reset_state = request.session[PASSWORD_RESET_SESSION_KEY]
        message = self.sent[-1][1]
        return re.search(r'(\d{6})', message).group(1)

    def _verify(self, code):
        request = build_request(
            self.factory, 'POST', reverse('accounts:password_reset_verify'),
            {
                'code': code,
                'password': 'NenosiriJipya2024!',
                'password_confirm': 'NenosiriJipya2024!',
            },
        )
        request.session[PASSWORD_RESET_SESSION_KEY] = self.reset_state
        return password_reset_verify_view(request)

    def test_unknown_phone_gets_same_response_without_sms(self):
        _, response = self._request_reset('0700000000')

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.sent, [])

    def test_reset_with_otp_changes_password(self):
        code = self._request_code()

        response = self._verify(code)

        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NenosiriJipya2024!'))

    def test_wrong_otp_does_not_change_password(self):
        self._request_code()

        response = self._verify('000000')

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('password123'))


class PhoneLoginTests(TestCase):
    """Ingia kwa namba ya simu hata kama akaunti za zamani zinashirikiana namba."""

    def setUp(self):
        self.golden = User.objects.create_user(
            username='golden',
            password='golden123',
            phone_number='0616622485',
        )
        self.jumanne = User.objects.create_user(
            username='jumanne',
            password='jumanne123',
            phone_number='0616622485',
        )

    def _authenticate(self, identifier, password):
        request = RequestFactory().post(reverse('accounts:login'))
        request.user = AnonymousUser()
        return authenticate(request, username=identifier, password=password)

    def test_phone_login_matches_correct_password_among_duplicates(self):
        user = self._authenticate('0616622485', 'jumanne123')

        self.assertEqual(user, self.jumanne)

    def test_phone_login_accepts_country_code_format(self):
        user = self._authenticate('+255 616 622 485', 'golden123')

        self.assertEqual(user, self.golden)

    def test_phone_login_rejects_wrong_password(self):
        self.assertIsNone(self._authenticate('0616622485', 'si-sahihi'))

    def test_username_login_still_works(self):
        self.assertEqual(self._authenticate('jumanne', 'jumanne123'), self.jumanne)

    def test_login_page_asks_for_phone_number_only(self):
        request = build_request(RequestFactory(), 'GET', reverse('accounts:login'))
        request.user = AnonymousUser()

        content = login_view(request).content.decode('utf-8')

        self.assertIn('Namba ya Simu', content)
        self.assertNotIn('au Username', content)
        self.assertIn('type="tel"', content)


class RegistrationDuplicatePhoneTests(TestCase):
    def test_phone_already_in_use_blocks_new_account(self):
        User.objects.create_user(
            username='mwenye_namba',
            password='password123',
            phone_number='0712345678',
        )

        response = self.client.post(reverse('accounts:register'), registration_payload(
            business_name='Duka Jipya',
        ))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Store.objects.filter(slug='duka-jipya').exists())
        self.assertIn('tayari ina akaunti', response.content.decode('utf-8'))


class NoCacheMiddlewareTests(TestCase):
    @override_settings(DEBUG=False)
    def test_dashboard_responses_are_not_cached(self):
        from django.http import HttpResponse

        from nunua_kwangu.middleware import NoCacheHTMLMiddleware

        middleware = NoCacheHTMLMiddleware(
            lambda request: HttpResponse('<html></html>', content_type='text/html')
        )
        request = RequestFactory().get('/dashboard/')
        request.user = AnonymousUser()

        response = middleware(request)

        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(response['Pragma'], 'no-cache')

    @override_settings(DEBUG=False)
    def test_public_anonymous_page_can_cache(self):
        from django.http import HttpResponse

        from nunua_kwangu.middleware import NoCacheHTMLMiddleware

        middleware = NoCacheHTMLMiddleware(
            lambda request: HttpResponse('<html></html>', content_type='text/html')
        )
        request = RequestFactory().get('/')
        request.user = AnonymousUser()

        response = middleware(request)

        self.assertNotIn('Cache-Control', response)

