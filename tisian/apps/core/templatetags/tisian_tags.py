from django import template

register = template.Library()


@register.filter
def tzs(value):
    try:
        return f'TZS {int(value):,}'
    except (TypeError, ValueError):
        return value


@register.filter
def initials(value):
    parts = [p for p in str(value).split() if p]
    return ''.join(p[0] for p in parts[:2]).upper() or 'T'
