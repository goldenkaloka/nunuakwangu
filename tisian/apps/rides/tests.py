from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.accounts.models import User

from .models import DriverProfile, Ride
from .services import estimate_fare, haversine_km


class FareTests(SimpleTestCase):
    def test_haversine_known_distance(self):
        # Dar es Salaam city centre to Julius Nyerere airport is ~12 km straight line.
        distance = haversine_km(-6.7924, 39.2083, -6.8780, 39.2026)
        self.assertAlmostEqual(distance, 9.5, delta=0.5)

    def test_estimate_fare_hits_minimum(self):
        self.assertEqual(estimate_fare('bodaboda', 0.2), 1500)

    def test_estimate_fare_rounds_to_500(self):
        self.assertEqual(estimate_fare('bajaji', 10.0), 9000)


class RideFlowTests(TestCase):
    def setUp(self):
        self.driver_user = User.objects.create_user(
            username='0777000001', phone='0777000001', password='tisian123',
            role=User.Role.DRIVER, first_name='Baraka',
        )
        self.driver = DriverProfile.objects.create(
            user=self.driver_user, vehicle_type='car',
            vehicle_model='Toyota Noah', plate_number='T 123 ABC',
            is_online=True,
        )

    def _request_ride(self):
        return self.client.post(reverse('rides:request'), {
            'customer_name': 'Amina Hassan',
            'customer_phone': '0712 345 678',
            'vehicle_type': 'car',
            'pickup_address': 'Kariakoo',
            'pickup_lat': '-6.7924',
            'pickup_lng': '39.2083',
            'dropoff_address': 'Mikocheni',
            'dropoff_lat': '-6.7500',
            'dropoff_lng': '39.2600',
        })

    def test_request_creates_ride_and_track_page(self):
        response = self._request_ride()
        ride = Ride.objects.get()
        self.assertEqual(ride.status, Ride.Status.REQUESTED)
        self.assertEqual(ride.customer_phone, '0712345678')
        self.assertGreater(ride.fare, 0)
        self.assertRedirects(response, reverse('rides:track', args=[ride.token]))
        self.assertEqual(
            self.client.get(reverse('rides:track', args=[ride.token])).status_code,
            200,
        )
        payload = self.client.get(
            reverse('rides:status', args=[ride.token])
        ).json()
        self.assertEqual(payload['status'], 'requested')
        self.assertIsNone(payload['driver'])

    def test_driver_accepts_and_completes(self):
        self._request_ride()
        ride = Ride.objects.get()
        self.client.force_login(self.driver_user)

        self.client.post(reverse('rides:accept', args=[ride.pk]))
        ride.refresh_from_db()
        self.assertEqual(ride.status, Ride.Status.ACCEPTED)
        self.assertEqual(ride.driver, self.driver)

        for action, expected in (
            ('arrived', Ride.Status.ARRIVED),
            ('start', Ride.Status.IN_PROGRESS),
            ('complete', Ride.Status.COMPLETED),
        ):
            self.client.post(
                reverse('rides:driver_status', args=[ride.pk]), {'action': action}
            )
            ride.refresh_from_db()
            self.assertEqual(ride.status, expected)

        self.assertIsNotNone(ride.completed_at)

    def test_invalid_transition_is_rejected(self):
        self._request_ride()
        ride = Ride.objects.get()
        self.client.force_login(self.driver_user)
        self.client.post(reverse('rides:accept', args=[ride.pk]))
        self.client.post(
            reverse('rides:driver_status', args=[ride.pk]), {'action': 'complete'}
        )
        ride.refresh_from_db()
        self.assertEqual(ride.status, Ride.Status.ACCEPTED)

    def test_customer_can_cancel(self):
        self._request_ride()
        ride = Ride.objects.get()
        self.client.post(reverse('rides:cancel', args=[ride.token]))
        ride.refresh_from_db()
        self.assertEqual(ride.status, Ride.Status.CANCELLED)

    def test_driver_cannot_accept_wrong_vehicle(self):
        self._request_ride()  # car
        ride = Ride.objects.get()
        bike_user = User.objects.create_user(
            username='0777000002', phone='0777000002', password='tisian123',
            role=User.Role.DRIVER,
        )
        DriverProfile.objects.create(
            user=bike_user, vehicle_type='bodaboda',
            vehicle_model='Honda CG', plate_number='MC 123 XY', is_online=True,
        )
        self.client.force_login(bike_user)
        self.client.post(reverse('rides:accept', args=[ride.pk]))
        ride.refresh_from_db()
        self.assertEqual(ride.status, Ride.Status.REQUESTED)
