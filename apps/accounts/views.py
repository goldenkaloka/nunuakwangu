import logging
import secrets
import time

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    get_user_model,
    login,
    logout,
    password_validation,
)
from django.contrib.auth.hashers import check_password, make_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import slugify

from apps.stores.models import Store

from .forms import (
    PasswordResetRequestForm,
    PasswordResetVerifyForm,
    SellerLoginForm,
    SimpleSellerRegistrationForm,
)
from .utils import find_user_by_phone, normalize_tz_phone

logger = logging.getLogger(__name__)

User = get_user_model()

PASSWORD_RESET_SESSION_KEY = 'account_password_reset'
PASSWORD_RESET_TTL = 600
PASSWORD_RESET_MAX_ATTEMPTS = 5


def _turnstile_ok(request):
    """Verify Cloudflare Turnstile when it is configured; allow otherwise."""
    secret = getattr(settings, 'TURNSTILE_SECRET_KEY', '').strip()
    if not secret:
        return True

    token = request.POST.get('cf-turnstile-response', '')
    if not token:
        return False

    try:
        response = requests.post(
            'https://challenges.cloudflare.com/turnstile/v0/siteverify',
            data={
                'secret': secret,
                'response': token,
                'remoteip': request.META.get('REMOTE_ADDR', ''),
            },
            timeout=5,
        )
        return bool(response.json().get('success'))
    except Exception:
        logger.exception('Turnstile verification failed')
        return False


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:overview')

    if request.method == 'POST':
        form = SimpleSellerRegistrationForm(request.POST)
        if form.is_valid() and not _turnstile_ok(request):
            messages.error(request, "Uthibitisho wa usalama umeshindikana. Tafadhali jaribu tena.")
        elif form.is_valid():
            business_name = form.cleaned_data['business_name'].strip()
            phone_number = form.cleaned_data['phone_number']
            password = form.cleaned_data['password']

            # Generate unique slug from business name
            base_slug = slugify(business_name) or "duka"
            slug = base_slug
            counter = 1
            while Store.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            # Generate unique username from slug
            base_username = slugify(business_name).replace('-', '') or f"user{phone_number[-4:]}"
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
                whatsapp_number=phone_number,
                bio=f"Karibu kwenye duka rasmi la {business_name}!",
                lipa_namba_type=form.cleaned_data.get('lipa_namba_type', ''),
                lipa_namba_number=form.cleaned_data.get('lipa_namba_number', ''),
                # Acha wazi kama hakuna jina — template itatumia jina la duka
                lipa_namba_name=form.cleaned_data.get('lipa_namba_name', '').strip(),
            )

            # Login immediately
            login(request, user, backend='apps.accounts.backends.PhoneOrUsernameBackend')
            messages.success(
                request,
                f"Duka lako la '{business_name}' liko tayari! Chagua muonekano wa duka lako."
            )
            return redirect(f"{reverse('dashboard:appearance')}?welcome=1")
    else:
        initial_name = request.GET.get('name') or request.GET.get('handle') or ''
        form = SimpleSellerRegistrationForm(initial={'business_name': initial_name})

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:overview')

    if request.method == 'POST':
        form = SellerLoginForm(request, data=request.POST)
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=identifier, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, "Karibu tena!")
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('dashboard:overview')
        else:
            messages.error(request, "Namba ya simu au nenosiri si sahihi.")
    else:
        form = SellerLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('accounts:login')


def password_reset_view(request):
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            user = find_user_by_phone(form.cleaned_data['phone_number'])
            code = f"{secrets.randbelow(1000000):06d}"

            # Store a hashed code even when the phone is unknown, so the flow
            # does not reveal which phone numbers have accounts.
            request.session[PASSWORD_RESET_SESSION_KEY] = {
                'user_id': user.pk if user else None,
                'code': make_password(code if user else secrets.token_hex(16)),
                'expires': int(time.time()) + PASSWORD_RESET_TTL,
                'attempts': 0,
            }

            if user:
                phone = normalize_tz_phone(user.phone_number) or str(user.phone_number)
                try:
                    from apps.gateways.sms import get_sms_gateway
                    get_sms_gateway().send_sms(
                        phone,
                        f"Nunua Kwangu: msimbo wako wa kubadilisha nenosiri ni {code}. "
                        "Unaisha baada ya dakika 10.",
                    )
                except Exception:
                    logger.exception('Could not send password reset SMS')

            messages.info(
                request,
                "Kama namba hiyo imesajiliwa, tumetuma msimbo wa uthibitisho kwa SMS.",
            )
            return redirect('accounts:password_reset_verify')
    else:
        form = PasswordResetRequestForm()

    return render(request, 'accounts/password_reset.html', {'form': form})


def password_reset_verify_view(request):
    reset = request.session.get(PASSWORD_RESET_SESSION_KEY)
    if not reset:
        messages.error(request, "Hakuna ombi la kubadilisha nenosiri. Anza tena.")
        return redirect('accounts:password_reset')

    if time.time() > reset.get('expires', 0):
        request.session.pop(PASSWORD_RESET_SESSION_KEY, None)
        messages.error(request, "Msimbo umeisha muda. Tafadhali anza tena.")
        return redirect('accounts:password_reset')

    if request.method == 'POST':
        form = PasswordResetVerifyForm(request.POST)
        if form.is_valid():
            if reset.get('attempts', 0) >= PASSWORD_RESET_MAX_ATTEMPTS:
                request.session.pop(PASSWORD_RESET_SESSION_KEY, None)
                messages.error(request, "Umejaribu mara nyingi. Tafadhali anza tena.")
                return redirect('accounts:password_reset')

            if not check_password(form.cleaned_data['code'], reset.get('code', '')):
                reset['attempts'] = reset.get('attempts', 0) + 1
                request.session[PASSWORD_RESET_SESSION_KEY] = reset
                messages.error(request, "Msimbo si sahihi. Tafadhali jaribu tena.")
            else:
                user = User.objects.filter(pk=reset.get('user_id')).first()
                if user is None:
                    request.session.pop(PASSWORD_RESET_SESSION_KEY, None)
                    messages.error(request, "Msimbo si sahihi. Tafadhali anza tena.")
                    return redirect('accounts:password_reset')
                try:
                    password_validation.validate_password(
                        form.cleaned_data['password'], user=user
                    )
                except ValidationError as exc:
                    for error in exc.messages:
                        form.add_error('password', error)
                else:
                    user.set_password(form.cleaned_data['password'])
                    user.save(update_fields=['password'])
                    request.session.pop(PASSWORD_RESET_SESSION_KEY, None)
                    messages.success(request, "Nenosiri lako limebadilishwa. Ingia na nenosiri jipya.")
                    return redirect('accounts:login')
    else:
        form = PasswordResetVerifyForm()

    return render(request, 'accounts/password_reset_verify.html', {'form': form})
