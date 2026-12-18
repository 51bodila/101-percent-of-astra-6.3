"""Plain-text invoice rendering."""
from .totals import invoice_totals, line_net


def format_money(amount, currency="EUR") -> str:
    """1234.5 -> '1,234.50 EUR'."""
    return f"{amount:,.2f} {currency}"


def render_invoice(items, vat_rate, currency="EUR") -> str:
    """The invoice as plain text: one row per line, then net, VAT and total."""
    rows = []
    for item in items:
        discount = f"-{item.discount_percent:g}%" if item.discount_percent else ""
        rows.append(
            f"{item.description:<28} {item.quantity:>4} x "
            f"{format_money(item.unit_price, currency):>14} {discount:>7} "
            f"{format_money(line_net(item), currency):>14}"
        )
    totals = invoice_totals(items, vat_rate)
    rows.append("-" * 72)
    rows.append(f"Net: {format_money(totals['net'], currency)}")
    rows.append(f"VAT ({vat_rate:g}%): {format_money(totals['vat'], currency)}")
    rows.append(f"Total: {format_money(totals['total'], currency)}")
    return "\n".join(rows)
