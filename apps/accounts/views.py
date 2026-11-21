import re
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.utils.text import slugify
from django.contrib.auth import get_user_model
from apps.stores.models import Store
from .forms import SimpleSellerRegistrationForm, SellerLoginForm

User = get_user_model()

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:overview')

    if request.method == 'POST':
        form = SimpleSellerRegistrationForm(request.POST)
        if form.is_valid():
            business_name = form.cleaned_data['business_name'].strip()
            phone_number = form.cleaned_data['phone_number'].strip()
            password = form.cleaned_data['password']

            # Clean phone
            cleaned_phone = "".join(filter(str.isdigit, phone_number))
            if cleaned_phone.startswith('0'):
                cleaned_phone = '255' + cleaned_phone[1:]

            # Generate unique slug from business name
            base_slug = slugify(business_name) or "duka"
            slug = base_slug
            counter = 1
            while Store.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            # Generate unique username from slug
            base_username = slugify(business_name).replace('-', '') or f"user{cleaned_phone[-4:]}"
            username = base_username
            user_counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{user_counter}"
                user_counter += 1

            # Create User
            user = User.objects.create_user(
                username=username,
                password=password,
                phone_number=phone_number,
                is_seller=True
            )

            # Create Store
            Store.objects.create(
                owner=user,
                name=business_name,
                slug=slug,
                whatsapp_number=cleaned_phone,
                bio=f"Karibu kwenye duka rasmi la {business_name}!",
                lipa_namba_type=form.cleaned_data.get('lipa_namba_type', ''),
                lipa_namba_number=form.cleaned_data.get('lipa_namba_number', ''),
                # Acha wazi kama hakuna jina — template itatumia jina la duka
                lipa_namba_name=form.cleaned_data.get('lipa_namba_name', '').strip(),
            )

            # Login immediately
            login(request, user)
            messages.success(request, f"Duka lako la '{business_name}' liko tayari!")
            return redirect('dashboard:overview')
    else:
        initial_name = request.GET.get('name') or request.GET.get('handle') or ''
        form = SimpleSellerRegistrationForm(initial={'business_name': initial_name})

    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:overview')

    if request.method == 'POST':
        # Unda form mara moja ili kosa la kuingia lisiwe 500
        form = SellerLoginForm(request, data=request.POST)
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # Attempt login by username first
        user = authenticate(request, username=identifier, password=password)

        # If failed, attempt login by phone number
        if user is None:
            user_by_phone = User.objects.filter(phone_number=identifier).first()
            if user_by_phone and user_by_phone.check_password(password):
                user = user_by_phone

        if user is not None:
            login(request, user)
            messages.success(request, "Karibu tena!")
            next_url = request.GET.get('next', 'dashboard:overview')
            return redirect(next_url)
        else:
            messages.error(request, "Namba ya simu au nenosiri si sahihi.")
    else:
        form = SellerLoginForm()

    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    logout(request)
    return redirect('accounts:login')
