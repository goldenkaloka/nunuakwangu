import re


def normalize_phone(value):
    """Return a local-format Tanzanian phone number: 0712345678."""
    digits = re.sub(r'\D', '', value or '')
    if digits.startswith('255') and len(digits) == 12:
        return '0' + digits[3:]
    if len(digits) == 9:
        return '0' + digits
    return digits
