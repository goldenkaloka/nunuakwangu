import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm
from django.utils.text import slugify

User = get_user_model()

# Aina za namba za kupokelea malipo zinazotumika Tanzania
LIPA_NAMBA_CHOICES = [
    ('', '— Chagua aina ya namba —'),
    ('M-Pesa Till', 'M-Pesa Till (Vodacom)'),
    ('Tigo Lipa', 'Tigo Lipa / Mixx by Yas'),
    ('Airtel Money', 'Airtel Money'),
    ('Halopesa', 'Halopesa'),
    ('Selcom Pay', 'Selcom Pay'),
    ('CRDB Lipa', 'CRDB Bank Lipa'),
    ('NMB Lipa', 'NMB Bank Lipa'),
    ('Simu ya Kawaida', 'Namba ya Simu ya Kawaida'),
    ('Nyingine', 'Nyingine / Benki'),
]

class SimpleSellerRegistrationForm(forms.Form):
    business_name = forms.CharField(
        max_length=100,
        label="Jina la Biashara / Duka",
        widget=forms.TextInput(attrs={
            'placeholder': 'Mfano: Juma Fashions',
            'class': 'form-input',
            'autocomplete': 'organization'
        })
    )
    phone_number = forms.CharField(
        max_length=20,
        label="Namba ya Simu (WhatsApp)",
        widget=forms.TextInput(attrs={
            'placeholder': '07XXXXXXXX',
            'class': 'form-input',
            'type': 'tel',
            'autocomplete': 'tel'
        })
    )
    password = forms.CharField(
        label="Nenosiri",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Weka nenosiri lako',
            'class': 'form-input',
            'autocomplete': 'new-password'
        })
    )
    password_confirm = forms.CharField(
        label="Thibitisha Nenosiri",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Rudia nenosiri lako',
            'class': 'form-input',
            'autocomplete': 'new-password'
        })
    )

    # --- Lipa Namba / Namba ya Kupokelea Malipo (hiari) ---
    lipa_namba_type = forms.ChoiceField(
        required=False,
        label="Aina ya Namba ya Malipo",
        choices=LIPA_NAMBA_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    lipa_namba_number = forms.CharField(
        required=False,
        max_length=50,
        label="Namba ya Malipo (Lipa Namba / Till / Simu)",
        widget=forms.TextInput(attrs={
            'placeholder': 'Mfano: 5432100 au 0754XXXXXX',
            'class': 'form-input',
            'inputmode': 'numeric'
        })
    )
    lipa_namba_name = forms.CharField(
        required=False,
        max_length=100,
        label="Jina Lililosajiliwa kwenye Namba",
        widget=forms.TextInput(attrs={
            'placeholder': 'Mfano: JUMA FASHIONS',
            'class': 'form-input'
        })
    )

    def clean_lipa_namba_number(self):
        number = self.cleaned_data.get('lipa_namba_number', '')
        # Ondoa nafasi, dash na mabano — Till/Lipa namba zinatumia tarakimu tu
        return re.sub(r'[\s\-\(\)]', '', number)

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        cleaned = "".join(filter(str.isdigit, phone))
        if len(cleaned) < 9:
            raise forms.ValidationError("Weka namba sahihi ya simu.")
        return phone

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm and password != password_confirm:
            self.add_error('password_confirm', "Manenosiri hayafanani. Tafadhali rudia kwa usahihi.")

        # Lipa Namba ni hiari, lakini ikiwa umeanza kuijaza lazima ikamilike
        lipa_type = cleaned_data.get('lipa_namba_type')
        lipa_number = cleaned_data.get('lipa_namba_number')

        if lipa_number and not lipa_type:
            self.add_error('lipa_namba_type', "Chagua aina ya namba ya malipo uliyoweka.")
        elif lipa_type and not lipa_number:
            self.add_error('lipa_namba_number', "Weka namba yako ya malipo au iondoe aina uliyochagua.")

        return cleaned_data

class SellerLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Namba ya Simu au Jina la Mtumiaji",
        widget=forms.TextInput(attrs={
            'placeholder': 'Namba ya simu au username',
            'class': 'form-input',
            'autocomplete': 'username'
        })
    )
    password = forms.CharField(
        label="Nenosiri",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Nenosiri lako',
            'class': 'form-input',
            'autocomplete': 'current-password'
        })
    )
