from django import forms
from django.conf import settings

from apps.accounts.utils import normalize_phone

from .services import estimate_fare, road_distance_km

INPUT_CLASS = (
    'w-full rounded-xl border border-slate-300 px-4 py-3 '
    'focus:border-emerald-600 focus:outline-none'
)


def _input(placeholder='', **attrs):
    base = {'placeholder': placeholder, 'class': INPUT_CLASS}
    base.update(attrs)
    return base


class RideRequestForm(forms.Form):
    customer_name = forms.CharField(
        label='Name', max_length=100,
        widget=forms.TextInput(attrs=_input('Your name')),
    )
    customer_phone = forms.CharField(
        label='Phone number', max_length=20,
        widget=forms.TextInput(attrs=_input('0712 345 678', inputmode='tel')),
    )
    vehicle_type = forms.ChoiceField(
        label='Vehicle',
        choices=[(key, conf['label']) for key, conf in settings.RIDE_FARES.items()],
        initial='bajaji',
        widget=forms.RadioSelect(attrs={'class': 'peer sr-only'}),
    )
    pickup_address = forms.CharField(
        label='Where from?', max_length=240,
        widget=forms.TextInput(attrs=_input('Pick a spot on the map or type it')),
    )
    pickup_lat = forms.FloatField(widget=forms.HiddenInput(), required=False)
    pickup_lng = forms.FloatField(widget=forms.HiddenInput(), required=False)
    dropoff_address = forms.CharField(
        label='Where to?', max_length=240,
        widget=forms.TextInput(attrs=_input('Pick a spot on the map or type it')),
    )
    dropoff_lat = forms.FloatField(widget=forms.HiddenInput(), required=False)
    dropoff_lng = forms.FloatField(widget=forms.HiddenInput(), required=False)

    def clean_customer_phone(self):
        phone = normalize_phone(self.cleaned_data['customer_phone'])
        if len(phone) != 10:
            raise forms.ValidationError('Enter a valid number, e.g. 0712345678.')
        return phone

    def clean(self):
        cleaned = super().clean()
        for prefix, label in (('pickup', 'pickup'), ('dropoff', 'drop-off')):
            lat, lng = cleaned.get(f'{prefix}_lat'), cleaned.get(f'{prefix}_lng')
            if lat is None or lng is None:
                self.add_error(
                    f'{prefix}_address',
                    f'Pick the {label} point on the map to get an accurate fare.',
                )
                continue
            if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                self.add_error(f'{prefix}_address', f'The {label} point is invalid.')

        if self.errors:
            return cleaned

        distance = road_distance_km(
            cleaned['pickup_lat'], cleaned['pickup_lng'],
            cleaned['dropoff_lat'], cleaned['dropoff_lng'],
        )
        if distance < 0.05:
            self.add_error('dropoff_address', 'Pickup and drop-off cannot be the same.')
            return cleaned
        self.distance_km = round(distance, 2)
        self.fare = estimate_fare(cleaned['vehicle_type'], self.distance_km)
        return cleaned
