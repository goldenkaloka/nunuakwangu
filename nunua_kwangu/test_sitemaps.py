from django.contrib.auth.middleware import AuthenticationMiddleware
from django.contrib.auth.models import AnonymousUser
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory, TestCase, override_settings

from nunua_kwangu.seo import SITEMAPS, robots_txt, sitemap_xml
from nunua_kwangu.urls import privacy_view, returns_view, terms_view


def noop_get_response(request):
    return None


@override_settings(BASE_URL='https://example.com')
class SitemapTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def _request(self, path):
        request = self.factory.get(path)
        SessionMiddleware(noop_get_response).process_request(request)
        request.session.save()
        MessageMiddleware(noop_get_response).process_request(request)
        AuthenticationMiddleware(noop_get_response).process_request(request)
        return request

    def test_sitemap_is_served_without_noindex_header(self):
        response = sitemap_xml(self._request('/sitemap.xml'), SITEMAPS)
        response.render()

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('X-Robots-Tag', response.headers)
        self.assertIn('application/xml', response['Content-Type'])
        self.assertIn(b'<urlset', response.content)
        self.assertIn(b'<loc>', response.content)

    def test_robots_txt_points_at_sitemap(self):
        response = robots_txt(self._request('/robots.txt'))

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Sitemap: https://example.com/sitemap.xml', response.content)


@override_settings(BASE_URL='https://example.com')
class PolicyPageTests(TestCase):
    def _request(self, path):
        request = RequestFactory().get(path)
        request.user = AnonymousUser()
        SessionMiddleware(noop_get_response).process_request(request)
        request.session.save()
        MessageMiddleware(noop_get_response).process_request(request)
        AuthenticationMiddleware(noop_get_response).process_request(request)
        return request

    def test_policy_pages_render(self):
        for view, path in (
            (privacy_view, '/privacy/'),
            (terms_view, '/terms/'),
            (returns_view, '/returns/'),
        ):
            response = view(self._request(path))
            self.assertEqual(response.status_code, 200, path)

    def test_policies_are_listed_in_sitemap(self):
        response = sitemap_xml(self._request('/sitemap.xml'), SITEMAPS)
        response.render()
        content = response.content

        for path in (b'/privacy/', b'/terms/', b'/returns/'):
            self.assertIn(path + b'</loc>', content)
