"""Compatibility layer, kept for one more release.

New code imports from shop.pricing and shop.shipping. calc is the old name of
shop.shipping.shipping_cost.
"""
from shop.pricing import (
    CENT,
    TAX_RATES,
    apply_discount,
    bulk_discount_percent,
    format_price,
    line_total,
    tax_for,
    to_money,
)
from shop.shipping import (
    BASE_RATES,
    FREE_SHIPPING_THRESHOLD,
    PER_KG,
    ZONES,
    delivery_days,
    landed_cost,
    package_weight,
    shipping_cost,
    zone_for,
)

calc = shipping_cost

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
