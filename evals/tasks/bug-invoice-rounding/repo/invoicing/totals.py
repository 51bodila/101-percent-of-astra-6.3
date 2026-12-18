"""Invoice totals."""
from .models import LineItem


def line_net(item: LineItem) -> float:
    """Net amount of one line after its discount, rounded to cents."""
    gross = item.quantity * item.unit_price
    return round(gross * (1 - item.discount_percent / 100), 2)


def invoice_totals(items, vat_rate) -> dict:
    """Return {"net": ..., "vat": ..., "total": ...} for a list of LineItem.

    vat_rate is a percentage, for example 21 for 21% VAT.
    """
    vat_rate = float(vat_rate)
    if vat_rate < 0:
        raise ValueError("vat_rate must not be negative")
    net = sum(line_net(item) for item in items)
    vat = round(net * vat_rate / 100, 2)
    return {"net": round(net, 2), "vat": vat, "total": round(net + vat, 2)}
