from django import template
from django.utils import timezone

register = template.Library()


@register.filter
def nk_price(value):
    """Format a price with comma thousands separators: 75000 -> 75,000."""
    try:
        return f'{int(round(float(value))):,}'
    except (TypeError, ValueError):
        return value


@register.filter
def nk_timeago(value):
    """Short Swahili relative time for feed cards and comments."""
    if not value:
        return ''
    seconds = int((timezone.now() - value).total_seconds())
    if seconds < 60:
        return 'Sasa hivi'
    minutes = seconds // 60
    if minutes < 60:
        return f'dakika {minutes}'
    hours = minutes // 60
    if hours < 24:
        return f'saa {hours}'
    days = hours // 24
    if days < 7:
        return f'siku {days}'
    weeks = days // 7
    if weeks < 5:
        return f'wiki {weeks}'
    months = days // 30
    if months < 12:
        return f'miezi {months}'
    return f'miaka {days // 365}'
