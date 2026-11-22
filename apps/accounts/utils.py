import re

from django.contrib.auth import get_user_model


def normalize_tz_phone(raw):
    """Return '255XXXXXXXXX' for a Tanzanian mobile number, or None."""
    digits = re.sub(r'\D', '', str(raw or ''))
    if len(digits) == 12 and digits.startswith('255'):
        remainder = digits[3:]
    elif len(digits) == 10 and digits.startswith('0'):
        remainder = digits[1:]
    elif len(digits) == 9:
        remainder = digits
    else:
        return None
    if remainder[0] not in '67':
        return None
    return '255' + remainder


def _digits(raw):
    return re.sub(r'\D', '', str(raw or ''))


def find_user_by_phone(raw):
    """Find a user whose stored phone matches the given number in any format."""
    normalized = normalize_tz_phone(raw)
    if not normalized:
        return None

    User = get_user_model()
    for user in User.objects.exclude(phone_number__isnull=True).exclude(phone_number=''):
        stored = _digits(user.phone_number)
        if len(stored) >= 9 and stored[-9:] == normalized[-9:]:
            return user
    return None


def phones_match(first, second):
    a = normalize_tz_phone(first)
    b = normalize_tz_phone(second)
    if a and b:
        return a == b
    digits_a, digits_b = _digits(first), _digits(second)
    return len(digits_a) >= 9 and len(digits_b) >= 9 and digits_a[-9:] == digits_b[-9:]
