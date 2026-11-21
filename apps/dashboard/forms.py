from django import forms
from apps.products.models import Product, Category
from apps.stores.models import Store, Banner

class ProductForm(forms.ModelForm):
    def __init__(self, *args, store=None, **kwargs):
        super().__init__(*args, **kwargs)
        if store:
            self.fields['category'].queryset = Category.objects.filter(store=store)

    class Meta:
        model = Product
        fields = ['name', 'category', 'price', 'discount_price', 'stock', 'main_image', 'description', 'is_active', 'is_featured', 'display_order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Mfano: Air Jordan 4 Retro'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': '50000'}),
            'discount_price': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': '40000 (Acha wazi kama hakuna ofa)'}),
            'stock': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': '10'}),
            'description': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 4, 'placeholder': 'Maelezo ya bidhaa, size zinazopatikana, rangi, n.k.'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': '1', 'min': '1'}),
        }

class BannerForm(forms.ModelForm):
    def __init__(self, *args, store=None, **kwargs):
        super().__init__(*args, **kwargs)
        if store:
            self.fields['product'].queryset = Product.objects.filter(store=store)

    class Meta:
        model = Banner
        fields = ['title', 'subtitle', 'image', 'product', 'cta_text', 'is_active', 'display_order']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Mfano: FLASH SALE YA IJUMAA - 30% OFF'}),
            'subtitle': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Ofa ya muda mfupi tu!'}),
            'product': forms.Select(attrs={'class': 'form-select'}),
            'cta_text': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Nunua Sasa'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': '0'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }

class StoreSettingsForm(forms.ModelForm):
    class Meta:
        model = Store
        fields = [
            'name', 'slug', 'logo', 'bio', 'location', 
            'whatsapp_number', 'phone_number', 'instagram_handle', 'tiktok_handle',
            'theme_color', 'lipa_namba_type', 'lipa_namba_number', 'lipa_namba_name'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'slug': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'juma-fashions'}),
            'bio': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
            'location': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Kariakoo, Dar es Salaam'}),
            'whatsapp_number': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '2557XXXXXXXX'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-input'}),
            'instagram_handle': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '@juma_fashions'}),
            'tiktok_handle': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '@jumafashions'}),
            'theme_color': forms.TextInput(attrs={'class': 'form-input', 'type': 'color'}),
            'lipa_namba_type': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Mfano: M-Pesa Till / Tigo Lipa / Selcom'}),
            'lipa_namba_number': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '5432100'}),
            'lipa_namba_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'JUMA FASHIONS TILL'}),
        }
