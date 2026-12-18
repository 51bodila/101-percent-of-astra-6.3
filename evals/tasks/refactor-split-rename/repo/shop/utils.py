"""Helpers for the shop: prices, VAT and shipping.

This module grew over time, so pricing and shipping helpers live side by side.
"""
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

__all__ = [
    "CENT",
    "TAX_RATES",
    "to_money",
    "apply_discount",
    "bulk_discount_percent",
    "line_total",
    "tax_for",
    "format_price",
    "ZONES",
    "BASE_RATES",
    "PER_KG",
    "FREE_SHIPPING_THRESHOLD",
    "zone_for",
    "package_weight",
    "calc",
    "delivery_days",
    "landed_cost",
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


# Shipping zone by destination country. Everything else is "world".
ZONES = {
    "DE": "domestic",
    "AT": "eu",
    "FR": "eu",
    "NL": "eu",
    "PL": "eu",
    "CH": "europe",
    "GB": "europe",
    "NO": "europe",
}

# Base price per zone. It covers the first kilogram.
BASE_RATES = {
    "domestic": Decimal("4.90"),
    "eu": Decimal("9.90"),
    "europe": Decimal("14.90"),
    "world": Decimal("24.90"),
}

# Price for every started kilogram above the first one.
PER_KG = {
    "domestic": Decimal("0.80"),
    "eu": Decimal("1.50"),
    "europe": Decimal("2.50"),
    "world": Decimal("4.00"),
}

# Domestic standard shipping is free from this order value (goods plus VAT).
FREE_SHIPPING_THRESHOLD = Decimal("50.00")

_EXPRESS_FACTOR = Decimal("1.8")
_DELIVERY_DAYS = {"domestic": 2, "eu": 4, "europe": 6, "world": 10}


def zone_for(country):
    """Shipping zone for a country code."""
    return ZONES.get(country.upper(), "world")


def package_weight(items):
    """Weight in kg of (weight_kg, quantity) pairs, plus 0.25 kg of packaging."""
    total = Decimal("0.25")
    for weight, quantity in items:
        total += Decimal(str(weight)) * quantity
    return total


def _extra_kilos(weight_kg):
    """Started kilograms above the first one."""
    weight = Decimal(str(weight_kg))
    if weight <= 1:
        return 0
    return int((weight - 1).to_integral_value(rounding=ROUND_CEILING))


def calc(weight_kg, country, order_value=0, express=False):
    """Shipping cost for one parcel.

    Domestic standard shipping is free from FREE_SHIPPING_THRESHOLD.
    Express costs 80% more and is never free.
    """
    if Decimal(str(weight_kg)) <= 0:
        raise ValueError("weight must be positive")
    zone = zone_for(country)
    free = zone == "domestic" and Decimal(str(order_value)) >= FREE_SHIPPING_THRESHOLD
    if free and not express:
        return to_money(0)
    cost = BASE_RATES[zone] + PER_KG[zone] * _extra_kilos(weight_kg)
    if express:
        cost = cost * _EXPRESS_FACTOR
    return to_money(cost)


def delivery_days(country, express=False):
    """Promised delivery time in working days."""
    days = _DELIVERY_DAYS[zone_for(country)]
    if express:
        days = max(1, days // 2)
    return days


def landed_cost(lines, country, express=False):
    """What the customer pays in total: goods, VAT and shipping.

    lines is a list of (unit_price, quantity, weight_kg).
    """
    goods = sum((line_total(price, qty) for price, qty, _ in lines), Decimal("0.00"))
    tax = tax_for(goods, country)
    weight = package_weight([(weight, qty) for _, qty, weight in lines])
    shipping = calc(weight, country, order_value=goods + tax, express=express)
    return {"goods": goods, "tax": tax, "shipping": shipping, "total": goods + tax + shipping}
