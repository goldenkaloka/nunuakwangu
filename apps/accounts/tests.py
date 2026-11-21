from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase
from django.urls import reverse

from apps.accounts.forms import SimpleSellerRegistrationForm
from apps.accounts.views import login_view, register_view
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
        self.assertEqual(response['Location'], reverse('dashboard:overview'))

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

