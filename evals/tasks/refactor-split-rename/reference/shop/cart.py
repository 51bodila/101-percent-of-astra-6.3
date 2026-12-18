"""Shopping cart."""
from decimal import Decimal

from shop.pricing import format_price, line_total
from shop.shipping import package_weight


class Cart:
    """A list of lines: (sku, unit_price, quantity, weight_kg)."""

    def __init__(self):
        self.lines = []

    def add(self, sku, unit_price, quantity=1, weight_kg=0.5):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        for i, (s, price, qty, weight) in enumerate(self.lines):
            if s == sku:
                self.lines[i] = (s, price, qty + quantity, weight)
                return
        self.lines.append((sku, Decimal(str(unit_price)), quantity, Decimal(str(weight_kg))))

    def remove(self, sku):
        self.lines = [line for line in self.lines if line[0] != sku]

    def subtotal(self):
        return sum((line_total(price, qty) for _, price, qty, _ in self.lines), Decimal("0.00"))

    def weight(self):
        return package_weight([(weight, qty) for _, _, qty, weight in self.lines])

    def describe(self):
        rows = [
            f"{sku} x{qty}: {format_price(line_total(price, qty))}"
            for sku, price, qty, _ in self.lines
        ]
        rows.append(f"Subtotal: {format_price(self.subtotal())}")
        return "\n".join(rows)
