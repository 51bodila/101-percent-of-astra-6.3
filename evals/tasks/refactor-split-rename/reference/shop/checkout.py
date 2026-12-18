"""Checkout: turns a cart into an order summary or a quick quote."""
from shop.pricing import format_price, tax_for
from shop.shipping import delivery_days, landed_cost, shipping_cost


def summary(cart, country, express=False):
    """Everything the order page shows for a cart."""
    goods = cart.subtotal()
    tax = tax_for(goods, country)
    shipping = shipping_cost(cart.weight(), country, order_value=goods + tax, express=express)
    total = goods + tax + shipping
    return {
        "country": country.upper(),
        "goods": goods,
        "tax": tax,
        "shipping": shipping,
        "total": total,
        "delivery_days": delivery_days(country, express=express),
        "total_text": format_price(total),
    }


def quick_quote(lines, country, express=False):
    """One-line price quote for (unit_price, quantity, weight_kg) lines."""
    cost = landed_cost(lines, country, express=express)
    days = delivery_days(country, express=express)
    return (
        f"{format_price(cost['total'])} incl. "
        f"{format_price(cost['shipping'])} shipping, {days} working days"
    )
