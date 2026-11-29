from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import User
from .utils import normalize_phone


class PhoneUtilsTests(SimpleTestCase):
    def test_local_number(self):
        self.assertEqual(normalize_phone('0712 345 678'), '0712345678')

    def test_international_number(self):
        self.assertEqual(normalize_phone('+255 712 345 678'), '0712345678')

    def test_nine_digit_number(self):
        self.assertEqual(normalize_phone('712345678'), '0712345678')


class PhoneLoginTests(TestCase):
    def test_login_with_phone(self):
        User.objects.create_user(
            username='0712345678', phone='0712345678', password='tisian123'
        )
        response = self.client.post(reverse('accounts:login'), {
            'phone': '0712 345 678',
            'password': 'tisian123',
        })
        self.assertRedirects(response, reverse('landing'))

    def test_wrong_password_stays_on_page(self):
        User.objects.create_user(
            username='0712345678', phone='0712345678', password='tisian123'
        )
        response = self.client.post(reverse('accounts:login'), {
            'phone': '0712345678',
            'password': 'wrongpass',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid phone number or password.')


class RestaurantRegistrationTests(TestCase):
    def test_registration_creates_vendor_and_restaurant(self):
        response = self.client.post(reverse('accounts:register_restaurant'), {
            'name': 'Neema Mushi',
            'phone': '0755000111',
            'password1': 'tisian123',
            'password2': 'tisian123',
            'restaurant_name': 'Neema Kitchen',
            'region': 'Dar es Salaam',
            'address': 'Sinza',
            'delivery_fee': 2000,
            'prep_time': 30,
        })
        self.assertRedirects(response, reverse('vendor:dashboard'))
        user = User.objects.get(phone='0755000111')
        self.assertEqual(user.role, User.Role.VENDOR)
        self.assertEqual(user.restaurant.name, 'Neema Kitchen')


class DriverRegistrationTests(TestCase):
    def test_registration_creates_driver_profile(self):
        response = self.client.post(reverse('accounts:register_driver'), {
            'name': 'Baraka John',
            'phone': '0755000222',
            'password1': 'tisian123',
            'password2': 'tisian123',
            'vehicle_type': 'car',
            'vehicle_model': 'Toyota Noah',
            'plate_number': 't 123 abc',
            'color': 'Nyeupe',
        })
        self.assertRedirects(response, reverse('rides:drive'))
        user = User.objects.get(phone='0755000222')
        self.assertEqual(user.role, User.Role.DRIVER)
        self.assertEqual(user.driver_profile.plate_number, 'T 123 ABC')
