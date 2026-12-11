from django import template

register = template.Library()


def _format_indian_number(amount):
    """Format a float with Indian comma grouping (e.g., 12,34,567.89)."""
    sign = '-' if amount < 0 else ''
    val = abs(float(amount))
    int_part, dec_part = f"{val:.2f}".split('.')
    if len(int_part) > 3:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.append(rest)
        int_formatted = ','.join(reversed(groups)) + ',' + last3
    else:
        int_formatted = int_part
    return f"{sign}₹{int_formatted}.{dec_part}"


@register.filter
def inr_exact(value):
    """Return full Indian-comma formatted INR string, e.g. ₹12,34,567.89."""
    try:
        return _format_indian_number(float(value or 0))
    except (TypeError, ValueError):
        return '₹0.00'


@register.filter
def inr_compact(value):
    """Format INR for metric cards; compacts >= 1 Lakh to L and >= 1 Crore to Cr."""
    try:
        amount = float(value or 0)
    except (TypeError, ValueError):
        return '₹0.00'

    sign = '-' if amount < 0 else ''
    abs_val = abs(amount)
    if abs_val >= 10000000:
        return f"{sign}₹{abs_val / 10000000:.2f} Cr"
    if abs_val >= 100000:
        return f"{sign}₹{abs_val / 100000:.2f} L"
    return _format_indian_number(amount)
