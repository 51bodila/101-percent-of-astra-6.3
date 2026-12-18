"""Invoice line items."""
from dataclasses import dataclass


@dataclass
class LineItem:
    """One invoice line.

    quantity is a whole number of units, unit_price is the price of one unit
    before discount, discount_percent is 0 to 100. Numbers may be given as
    int, float or str (for example straight from a CSV file).
    """

    description: str
    quantity: int
    unit_price: float
    discount_percent: float = 0.0

    def __post_init__(self):
        if not str(self.description).strip():
            raise ValueError("description must not be empty")

        quantity = float(self.quantity)
        if quantity != int(quantity):
            raise ValueError("quantity must be a whole number")
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.quantity = int(quantity)

        self.unit_price = float(self.unit_price)
        if self.unit_price < 0:
            raise ValueError("unit_price must not be negative")

        self.discount_percent = float(self.discount_percent)
        if not 0 <= self.discount_percent <= 100:
            raise ValueError("discount_percent must be between 0 and 100")
