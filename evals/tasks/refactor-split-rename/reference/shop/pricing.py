"""Money, discount and VAT helpers."""
from decimal import ROUND_HALF_UP, Decimal

__all__ = [
    "CENT",
    "TAX_RATES",
    "to_money",
    "apply_discount",
    "bulk_discount_percent",
    "line_total",
    "tax_for",
    "format_price",
]

CENT = Decimal("0.01")

# VAT by country code. Countries that are not listed pay no VAT here.
TAX_RATES = {
    "DE": Decimal("0.19"),
    "AT": Decimal("0.20"),
    "FR": Decimal("0.20"),
    "NL": Decimal("0.21"),
    "PL": Decimal("0.23"),
}


def to_money(value):
    """Round a number to cents, half up."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def apply_discount(price, percent):
    """Price after a percentage discount, rounded to cents."""
    percent = Decimal(str(percent))
    if percent < 0 or percent > 100:
        raise ValueError("discount must be between 0 and 100")
    return to_money(Decimal(str(price)) * (Decimal(100) - percent) / Decimal(100))


def bulk_discount_percent(quantity):
    """Volume discount for one line: 5% from 10 units, 10% from 50, 15% from 100."""
    if quantity >= 100:
        return 15
    if quantity >= 50:
        return 10
    if quantity >= 10:
        return 5
    return 0


def line_total(unit_price, quantity, discount_percent=None):
    """Total for one cart line. Without an explicit discount the bulk discount applies."""
    if quantity < 0:
        raise ValueError("quantity must not be negative")
    if discount_percent is None:
        discount_percent = bulk_discount_percent(quantity)
    return apply_discount(Decimal(str(unit_price)) * quantity, discount_percent)


def tax_for(amount, country):
    """VAT for an amount in a country, rounded to cents."""
    rate = TAX_RATES.get(country.upper(), Decimal("0"))
    return to_money(Decimal(str(amount)) * rate)


def format_price(amount, currency="EUR"):
    """Format an amount like 1,234.50 EUR."""
    value = to_money(amount)
    sign = "-" if value < 0 else ""
    return f"{sign}{abs(value):,.2f} {currency}"
