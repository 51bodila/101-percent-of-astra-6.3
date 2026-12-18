# shop

A tiny web shop backend: cart, checkout, VAT and shipping prices.

- `shop/cart.py`: the cart
- `shop/checkout.py`: order summary and quick quotes
- `shop/reports.py`: small reports for the shop team
- `shop/utils.py`: price, VAT and shipping helpers

Other services import helpers from `shop.utils`. For example, the warehouse service
calls `from shop.utils import calc` to price parcels.

## Tests

```
python -m unittest discover -s tests -t .
```

Python 3.9 or newer, standard library only.
