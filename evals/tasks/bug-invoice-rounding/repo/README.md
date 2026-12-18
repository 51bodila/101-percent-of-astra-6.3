# invoicing

Small helpers we use to print customer invoices.

```
python -m invoicing.cli samples/order-1042.csv --vat 21
```

- `LineItem(description, quantity, unit_price, discount_percent=0)`: one invoice line. Numbers can be int, float or str (for example straight from a CSV).
- `line_net(item)`: the line amount after its discount.
- `invoice_totals(items, vat_rate)`: a dict with `net`, `vat` and `total`. `vat_rate` is a percentage, for example 21.
- `format_money(amount, currency="EUR")` and `render_invoice(items, vat_rate, currency="EUR")`: plain-text output.

Order CSV columns: `description,quantity,unit_price,discount_percent`.

Run the tests from this folder:

```
python -m unittest discover -s tests -t .
```
