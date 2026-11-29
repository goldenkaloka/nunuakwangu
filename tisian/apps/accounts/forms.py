from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.rides.models import DriverProfile

from .utils import normalize_phone

User = get_user_model()

INPUT_CLASS = (
    'w-full rounded-xl border border-slate-300 px-4 py-3 '
    'focus:border-orange-500 focus:outline-none'
)


class PhoneLoginForm(forms.Form):
    phone = forms.CharField(
        label='Phone number',
        widget=forms.TextInput(attrs={
            'placeholder': '0712 345 678',
            'autocomplete': 'username',
            'inputmode': 'tel',
            'class': INPUT_CLASS,
        }),
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'current-password',
            'class': INPUT_CLASS,
        }),
    )

    def clean_phone(self):
        return normalize_phone(self.cleaned_data['phone'])


class BaseRegisterForm(forms.Form):
    name = forms.CharField(
        label='Your name',
        max_length=100,
        widget=forms.TextInput(attrs={
            'placeholder': 'Full name',
            'class': INPUT_CLASS,
        }),
    )
    phone = forms.CharField(
        label='Phone number',
        max_length=20,
        widget=forms.TextInput(attrs={
            'placeholder': '0712 345 678',
            'inputmode': 'tel',
            'class': INPUT_CLASS,
        }),
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': INPUT_CLASS,
        }),
    )
    password2 = forms.CharField(
        label='Confirm password',
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': INPUT_CLASS,
        }),
    )

    role = 'customer'

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data['phone'])
        if len(phone) != 10 or not phone.startswith('0'):
            raise ValidationError('Enter a valid number, e.g. 0712345678.')
        if User.objects.filter(phone=phone).exists():
            raise ValidationError('This number already has an account. Log in instead.')
        return phone

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get('password1'), cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Passwords do not match.')
        if p1:
            try:
                validate_password(p1)
            except ValidationError as exc:
                self.add_error('password1', exc)
        return cleaned

    def create_user(self):
        phone = self.cleaned_data['phone']
        name = self.cleaned_data['name'].strip()
        first, _, last = name.partition(' ')
        return User.objects.create_user(
            username=phone,
            phone=phone,
            password=self.cleaned_data['password1'],
            first_name=first[:150],
            last_name=last[:150],
            role=self.role,
        )


class RestaurantRegisterForm(BaseRegisterForm):
    role = User.Role.VENDOR

    restaurant_name = forms.CharField(
        label='Restaurant name',
        max_length=120,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Mama Asha Kitchen',
            'class': INPUT_CLASS,
        }),
    )
    region = forms.CharField(
        label='Region',
        max_length=60,
        widget=forms.TextInput(attrs={
            'placeholder': 'Dar es Salaam',
            'class': INPUT_CLASS,
        }),
    )
    address = forms.CharField(
        label='Address',
        max_length=200,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Sinza, near Kibo',
            'class': INPUT_CLASS,
        }),
    )
    delivery_fee = forms.IntegerField(
        label='Delivery fee (TZS)',
        min_value=0,
        initial=2000,
        widget=forms.NumberInput(attrs={'class': INPUT_CLASS}),
    )
    prep_time = forms.IntegerField(
        label='Prep time (minutes)',
        min_value=5,
        initial=30,
        widget=forms.NumberInput(attrs={'class': INPUT_CLASS}),
    )


class DriverRegisterForm(BaseRegisterForm):
    role = User.Role.DRIVER

    vehicle_type = forms.ChoiceField(
        label='Vehicle type',
        choices=DriverProfile.Vehicle.choices,
        widget=forms.Select(attrs={'class': INPUT_CLASS}),
    )
    vehicle_model = forms.CharField(
        label='Vehicle model',
        max_length=80,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. Toyota Noah',
            'class': INPUT_CLASS,
        }),
    )
    plate_number = forms.CharField(
        label='Plate number',
        max_length=20,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. T 123 ABC',
            'class': INPUT_CLASS,
        }),
    )
    color = forms.CharField(
        label='Colour',
        max_length=40,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g. White',
            'class': INPUT_CLASS,
        }),
    )
