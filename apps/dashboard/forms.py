from django import forms

from apps.products.models import Category, Product
from apps.stores.models import Banner, Store

MAX_GALLERY_IMAGES = 6


class MultipleImageInput(forms.FileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultipleImageInput(attrs={'accept': 'image/*'}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_clean(item, initial) for item in data]
        return single_clean(data, initial)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Mfano: Viatu, Nguo, Simu'}),
        }

    def __init__(self, *args, store=None, **kwargs):
        self.store = store
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = ' '.join(self.cleaned_data['name'].split())
        if not name:
            raise forms.ValidationError("Weka jina la kategoria.")
        duplicates = Category.objects.filter(store=self.store, name__iexact=name)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("Kategoria hii tayari ipo kwenye duka lako.")
        return name


class ProductForm(forms.ModelForm):
    new_category = forms.CharField(
        required=False,
        max_length=60,
        label="Kategoria Mpya",
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Mfano: Viatu vya Wanawake'}),
    )
    gallery_images = MultipleImageField(
        required=False,
        label="Picha za Ziada",
        widget=MultipleImageInput(attrs={'class': 'form-input', 'accept': 'image/*'}),
    )

    def __init__(self, *args, store=None, **kwargs):
        self.store = store
        self.removed_gallery_ids = []
        super().__init__(*args, **kwargs)
        if store:
            self.fields['category'].queryset = Category.objects.filter(store=store).order_by('name')
        if self.is_bound:
            self.removed_gallery_ids = [
                int(raw) for raw in self.data.getlist('remove_gallery') if str(raw).isdigit()
            ]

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

    def clean(self):
        cleaned = super().clean()
        new_files = cleaned.get('gallery_images') or []
        existing = self.instance.gallery_images.count() if self.instance.pk else 0
        remaining = max(existing - len(self.removed_gallery_ids), 0)
        if remaining + len(new_files) > MAX_GALLERY_IMAGES:
            raise forms.ValidationError(
                f"Bidhaa moja inaweza kuwa na picha za ziada hadi {MAX_GALLERY_IMAGES}. "
                "Futa picha zisizohitajika kwanza."
            )
        return cleaned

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
