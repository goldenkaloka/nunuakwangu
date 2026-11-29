from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Store, TrustReport

User = get_user_model()


class TrustReportTests(TestCase):
    def setUp(self):
        owner = User.objects.create_user(
            username='mmiliki_ripoti',
            password='password123',
            phone_number='0766000111',
        )
        self.store = Store.objects.create(
            owner=owner,
            name='Duka la Ripoti',
            slug='duka-la-ripoti',
            whatsapp_number='0766000111',
        )

    def test_trust_center_renders(self):
        response = self.client.get(reverse('trust_center'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nunua Salama')

    def test_report_form_renders_with_store_prefill(self):
        response = self.client.get(reverse('report_problem'), {'duka': self.store.slug})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ripoti Tatizo')

    def test_valid_report_is_saved(self):
        response = self.client.post(reverse('report_problem'), {
            'store': self.store.pk,
            'order_number': 'nk-abc123',
            'category': 'not_received',
            'reporter_name': 'Mteja',
            'reporter_phone': '0712345678',
            'details': 'Mzigo haujafika wiki mbili.',
            'website': '',
        })
        self.assertEqual(response.status_code, 302)
        report = TrustReport.objects.get()
        self.assertEqual(report.order_number, 'NK-ABC123')
        self.assertEqual(report.store_name, self.store.name)
        self.assertEqual(report.reporter_phone, '255712345678')

    def test_honeypot_blocks_bots(self):
        response = self.client.post(reverse('report_problem'), {
            'store': self.store.pk,
            'category': 'other',
            'reporter_name': 'Bot',
            'reporter_phone': '0712345678',
            'details': 'spam',
            'website': 'http://spam.example',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(TrustReport.objects.count(), 0)


class LandingTrustTests(TestCase):
    def test_landing_carries_trust_message(self):
        response = self.client.get(reverse('landing'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'BUSINESS IS BUILT ON TRUST AND SIMPLICITY.')
        self.assertContains(response, 'NUNUA KWANGU GIVES YOU BOTH.')
        self.assertContains(response, 'Biashara hujengwa na uaminifu na urahisi,')
        self.assertContains(response, 'Nunua Kwangu inakupa hayo yote.')
        self.assertContains(response, 'Soko lililojengwa kwa uaminifu na urahisi')
        self.assertContains(response, 'Uaminifu hujengwa kwa matendo')
        self.assertContains(response, 'The same rule protects the buyer.')
        self.assertContains(response, 'Utaratibu huo huo unakulinda.')
        self.assertContains(response, 'Pay inside the checkout.')
        self.assertContains(response, 'Confirm with your code.')
        self.assertContains(response, 'Keep the record.')
        self.assertContains(response, 'Your whole shop, one link.')
        self.assertContains(response, 'No limit on the number of products you list')
        self.assertContains(response, 'One permanent link for your whole shop')
        self.assertContains(response, 'Why it\'s safe here.')
        self.assertContains(response, 'We verify the business.')
        self.assertContains(response, 'We keep the record.')
        self.assertContains(response, 'We review concerns.')
        self.assertContains(response, 'We take no side.')
        self.assertContains(response, 'These are not favours.')
        self.assertContains(response, 'Payment is held until the buyer confirms receipt')
        self.assertContains(response, 'Three steps, the same for every order.')
        self.assertContains(response, 'Payment is held')
        self.assertContains(response, 'Receipt is confirmed')
        self.assertContains(response, 'Funds are released')
        self.assertContains(response, 'Start selling today. One link is all it takes.')
        self.assertContains(response, 'no app, no fuss')
        self.assertContains(response, 'Anza kuuza leo. Link moja inatosha.')
        self.assertContains(response, 'Our promise')
        self.assertContains(response, 'Ahadi yetu')
        self.assertContains(response, 'Malipo yanatunzwa kwa muda hadi mteja athibitishe kuwa amepokea bidhaa.')
        self.assertContains(response, 'Pesa zinatunzwa kwa muda')
        self.assertContains(response, 'Kila oda inapata ulinzi huu.')
        self.assertNotContains(response, 'inapata haya')
        self.assertNotContains(response, 'kushikiliwa')
        self.assertContains(response, 'Bidhaa zako zote, link moja.')
        self.assertContains(response, 'Kwa nini uko salama hapa.')
        self.assertContains(response, 'Tunahakiki biashara.')
        self.assertContains(response, 'Thibitisha kwa code yako.')
        self.assertContains(response, 'Usilipe kwa namba unayotumiwa kwenye chat.')
        self.assertContains(response, reverse('accounts:register'))
        self.assertContains(response, reverse('accounts:login'))
        self.assertContains(response, reverse('trust_center'))
        self.assertContains(response, reverse('report_problem'))
        self.assertContains(response, reverse('returns'))
        self.assertContains(response, reverse('privacy'))
        self.assertContains(response, reverse('terms'))
        self.assertNotContains(response, 'Learn More')
        self.assertContains(response, 'lang="en"')
        self.assertNotContains(response, 'Tracked orders for buyers')
        self.assertNotContains(response, 'One permanent storefront link')
        self.assertNotContains(response, 'The handshake left the marketplace.')
        self.assertNotContains(response, 'Every transaction follows three clear steps.')
        self.assertNotContains(response, 'Trust has two sides.')
        self.assertNotContains(response, 'A standing that is visible.')
        self.assertNotContains(response, 'How we give trust.')


class LandingSessionTests(TestCase):
    def test_logged_in_seller_gets_dashboard_link(self):
        user = User.objects.create_user(
            username='mwenye_duka',
            password='password123',
            phone_number='0766000333',
        )
        self.client.force_login(user)
        response = self.client.get(reverse('landing'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'My dashboard')
        self.assertContains(response, reverse('dashboard:overview'))
        self.assertContains(response, 'Keep selling today. Your shop is ready.')
        self.assertContains(response, 'Endelea kuuza leo. Duka lako lipo tayari.')
        self.assertContains(response, 'Add products and check orders from your dashboard.')
        self.assertNotContains(response, 'Open a storefront')
        self.assertNotContains(response, 'Sign in')

    def test_anonymous_visitor_gets_register_link(self):
        response = self.client.get(reverse('landing'))
        self.assertContains(response, reverse('accounts:register'))
        self.assertContains(response, 'Open a storefront')
