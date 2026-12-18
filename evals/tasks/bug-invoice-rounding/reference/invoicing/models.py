"""Invoice line items."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


def to_decimal(value) -> Decimal:
    """Exact Decimal for int, str, float or Decimal input. Floats go through str, so 0.35 stays 0.35."""
    if isinstance(value, Decimal):
        result = value
    else:
        try:
            result = Decimal(str(value).strip())
        except InvalidOperation:
            raise ValueError(f"not a number: {value!r}") from None
    if not result.is_finite():
        raise ValueError(f"not a finite number: {value!r}")
    return result


@dataclass
class LineItem:
    """One invoice line.

    quantity is a whole number of units, unit_price is the price of one unit
    before discount, discount_percent is 0 to 100. Numbers may be given as
    int, float, str or Decimal; they are stored as exact Decimals.
    """

    description: str
    quantity: int
    unit_price: Decimal
    discount_percent: Decimal = Decimal("0")

    def __post_init__(self):
        if not str(self.description).strip():
            raise ValueError("description must not be empty")

        quantity = to_decimal(self.quantity)
        if quantity != quantity.to_integral_value():
            raise ValueError("quantity must be a whole number")
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        self.quantity = int(quantity)

        self.unit_price = to_decimal(self.unit_price)
        if self.unit_price < 0:
            raise ValueError("unit_price must not be negative")

        self.discount_percent = to_decimal(self.discount_percent)
        if not 0 <= self.discount_percent <= 100:
            raise ValueError("discount_percent must be between 0 and 100")
