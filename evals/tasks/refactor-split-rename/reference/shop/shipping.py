"""Shipping zones, parcel prices and delivery times."""
from decimal import ROUND_CEILING, Decimal

from shop.pricing import line_total, tax_for, to_money

__all__ = [
    "ZONES",
    "BASE_RATES",
    "PER_KG",
    "FREE_SHIPPING_THRESHOLD",
    "zone_for",
    "package_weight",
    "shipping_cost",
    "delivery_days",
    "landed_cost",
]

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


def shipping_cost(weight_kg, country, order_value=0, express=False):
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
    shipping = shipping_cost(weight, country, order_value=goods + tax, express=express)
    return {"goods": goods, "tax": tax, "shipping": shipping, "total": goods + tax + shipping}
