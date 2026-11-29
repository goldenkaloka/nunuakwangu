from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .utils import normalize_phone


class PhoneBackend(ModelBackend):
    """Authenticate with phone number + password."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        raw = username or kwargs.get('phone')
        if not raw or password is None:
            return None
        phone = normalize_phone(raw)
        user = User.objects.filter(phone=phone).first() if phone else None
        if user is None:
            user = User.objects.filter(username=raw).first()  # staff/admin login
        if user is None:
            User().set_password(password)  # equalize timing
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
