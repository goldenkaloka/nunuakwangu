from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

from .utils import normalize_tz_phone


class PhoneOrUsernameBackend(ModelBackend):
    """Login with a phone number even when more than one account shares it.

    A phone match alone is not enough — each candidate's password must be
    checked, so duplicate legacy accounts stay reachable without guessing.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)
        username = (username or '').strip()
        if not username or password is None:
            return None

        candidates = []
        seen = set()
        try:
            matched = UserModel._default_manager.get(**{f'{UserModel.USERNAME_FIELD}__iexact': username})
        except (UserModel.DoesNotExist, UserModel.MultipleObjectsReturned):
            matched = None
        if matched is not None:
            candidates.append(matched)
            seen.add(matched.pk)

        normalized = normalize_tz_phone(username)
        if normalized:
            suffix = normalized[-9:]
            phone_users = (
                UserModel._default_manager.exclude(phone_number__isnull=True)
                .exclude(phone_number='')
                .filter(phone_number__endswith=suffix)
            )
            for phone_user in phone_users:
                digits = ''.join(filter(str.isdigit, str(phone_user.phone_number)))
                if len(digits) >= 9 and digits[-9:] == suffix and phone_user.pk not in seen:
                    candidates.append(phone_user)
                    seen.add(phone_user.pk)

        for user in candidates:
            if user.check_password(password) and self.user_can_authenticate(user):
                return user

        # Hash anyway when nothing matched, so response time does not reveal
        # whether the phone belongs to an account.
        UserModel().set_password(password)
        return None
