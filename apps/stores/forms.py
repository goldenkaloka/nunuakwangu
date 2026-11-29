from django import forms

from apps.accounts.utils import normalize_tz_phone

from .models import Store, TrustReport


class TrustReportForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.HiddenInput, label='')

    class Meta:
        model = TrustReport
        fields = ['store', 'order_number', 'category', 'reporter_name', 'reporter_phone', 'details']
        widgets = {
            'order_number': forms.TextInput(attrs={'placeholder': 'NK-1A2B3C', 'class': 'form-input uppercase font-mono'}),
            'reporter_name': forms.TextInput(attrs={'placeholder': 'Jina lako', 'class': 'form-input'}),
            'reporter_phone': forms.TextInput(attrs={'placeholder': '0754XXXXXX', 'class': 'form-input font-mono'}),
            'details': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Eleza tatizo lilivyotokea...', 'class': 'form-input'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'store': forms.Select(attrs={'class': 'form-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['store'].queryset = Store.objects.filter(is_active=True).order_by('name')
        self.fields['store'].required = False
        self.fields['store'].empty_label = 'Chagua duka (kama lipo)'
        self.fields['order_number'].required = False
        self.fields['store'].label = 'Duka'
        self.fields['order_number'].label = 'Namba ya Oda (kama ipo)'
        self.fields['category'].label = 'Aina ya Tatizo'
        self.fields['reporter_name'].label = 'Jina Lako'
        self.fields['reporter_phone'].label = 'Namba ya Simu'
        self.fields['details'].label = 'Maelezo'

    def clean_reporter_phone(self):
        phone = normalize_tz_phone(self.cleaned_data.get('reporter_phone', ''))
        if not phone:
            raise forms.ValidationError('Weka namba sahihi ya simu (mfano 0754123456).')
        return phone

    def clean_order_number(self):
        return (self.cleaned_data.get('order_number') or '').strip().upper()
