"""Invoice totals.

Rule: each line = quantity x unit price minus its discount, rounded to cents
half up. VAT is computed on the net total (sum of the rounded lines) and
rounded to cents half up. Total = net + VAT. All math is done in Decimal.
"""
from decimal import ROUND_HALF_UP, Decimal

from .models import LineItem, to_decimal

CENT = Decimal("0.01")


def round_cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def line_net(item: LineItem) -> Decimal:
    """Net amount of one line after its discount, rounded to cents half up."""
    gross = item.quantity * item.unit_price
    return round_cents(gross * (100 - item.discount_percent) / 100)


def invoice_totals(items, vat_rate) -> dict:
    """Return {"net": ..., "vat": ..., "total": ...} as Decimals for a list of LineItem.

    vat_rate is a percentage, for example 21 for 21% VAT.
    """
    rate = to_decimal(vat_rate)
    if rate < 0:
        raise ValueError("vat_rate must not be negative")
    net = sum((line_net(item) for item in items), Decimal("0.00"))
    vat = round_cents(net * rate / 100)
    return {"net": net, "vat": vat, "total": net + vat}
