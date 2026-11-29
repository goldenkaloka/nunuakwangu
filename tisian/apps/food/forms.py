from django import forms

from apps.accounts.utils import normalize_phone

from .models import FoodOrder, MenuCategory, MenuItem, Restaurant


def _input(placeholder='', **attrs):
    base = {
        'placeholder': placeholder,
        'class': (
            'w-full rounded-xl border border-slate-300 px-4 py-3 '
            'focus:border-orange-500 focus:outline-none'
        ),
    }
    base.update(attrs)
    return base


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        label='Name', max_length=100,
        widget=forms.TextInput(attrs=_input('Your name')),
    )
    customer_phone = forms.CharField(
        label='Phone number', max_length=20,
        widget=forms.TextInput(attrs=_input('0712 345 678', inputmode='tel')),
    )
    region = forms.CharField(
        label='Region', max_length=60, initial='Dar es Salaam',
        widget=forms.TextInput(attrs=_input('Dar es Salaam')),
    )
    delivery_address = forms.CharField(
        label='Delivery address', max_length=240,
        widget=forms.TextInput(attrs=_input('Pin on the map — or type the street, house, landmark')),
    )
    notes = forms.CharField(
        label='Notes (optional)', max_length=240, required=False,
        widget=forms.TextInput(attrs=_input('e.g. no chilli')),
    )
    payment_method = forms.ChoiceField(
        label='Pay with',
        choices=FoodOrder.Payment.choices,
        initial=FoodOrder.Payment.MPESA,
        widget=forms.Select(attrs={
            'class': (
                'w-full rounded-xl border border-slate-300 px-4 py-3 '
                'focus:border-orange-500 focus:outline-none'
            ),
        }),
    )
    lat = forms.FloatField(required=False, widget=forms.HiddenInput)
    lng = forms.FloatField(required=False, widget=forms.HiddenInput)

    def clean_customer_phone(self):
        phone = normalize_phone(self.cleaned_data['customer_phone'])
        if len(phone) != 10:
            raise forms.ValidationError('Enter a valid number, e.g. 0712345678.')
        return phone

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('lat') is None or cleaned.get('lng') is None:
            raise forms.ValidationError('Tap the map to pin your delivery location.')
        return cleaned


class RestaurantSettingsForm(forms.ModelForm):
    class Meta:
        model = Restaurant
        fields = [
            'name', 'description', 'phone', 'region', 'address',
            'image', 'delivery_fee', 'min_order', 'prep_time',
        ]
        labels = {
            'name': 'Restaurant name',
            'description': 'Description',
            'phone': 'Phone',
            'region': 'Region',
            'address': 'Address',
            'image': 'Cover photo',
            'delivery_fee': 'Delivery fee (TZS)',
            'min_order': 'Minimum order (TZS)',
            'prep_time': 'Prep time (minutes)',
        }
        widgets = {
            'name': forms.TextInput(attrs=_input()),
            'description': forms.Textarea(attrs=_input(rows=3)),
            'phone': forms.TextInput(attrs=_input('0712 345 678')),
            'region': forms.TextInput(attrs=_input('Dar es Salaam')),
            'address': forms.TextInput(attrs=_input('Street / area')),
            'delivery_fee': forms.NumberInput(attrs=_input()),
            'min_order': forms.NumberInput(attrs=_input()),
            'prep_time': forms.NumberInput(attrs=_input()),
        }


class MenuCategoryForm(forms.ModelForm):
    class Meta:
        model = MenuCategory
        fields = ['name']
        labels = {'name': 'Category name'}
        widgets = {'name': forms.TextInput(attrs=_input('e.g. Home cooking'))}


class MenuItemForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['category', 'name', 'description', 'price', 'image', 'is_available']
        labels = {
            'name': 'Name',
            'description': 'Description',
            'price': 'Price (TZS)',
            'image': 'Photo',
            'is_available': 'Available',
        }
        widgets = {
            'category': forms.Select(attrs={
                'class': (
                    'w-full rounded-xl border border-slate-300 px-4 py-3 '
                    'focus:border-orange-500 focus:outline-none'
                ),
            }),
            'name': forms.TextInput(attrs=_input('e.g. Rice and beans')),
            'description': forms.TextInput(attrs=_input('Short description (optional)')),
            'price': forms.NumberInput(attrs=_input('e.g. 5000')),
        }

    def __init__(self, *args, restaurant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if restaurant is not None:
            self.fields['category'].queryset = restaurant.categories.all()
