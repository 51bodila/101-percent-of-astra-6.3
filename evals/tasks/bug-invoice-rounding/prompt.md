A customer says our invoice for order 1042 is wrong, and after checking by hand I agree. Their order is in samples/order-1042.csv. `python -m invoicing.cli samples/order-1042.csv --vat 21` prints Net 21.82, VAT 4.58, Total 26.40 EUR, but the correct invoice is Net 21.83, VAT 4.58, Total 26.41 EUR: the desk lamp line is 19.90 minus 25% = 14.925, which must become 14.93.

Our rule for every invoice: each line is quantity times unit price minus its discount, rounded to cents half up. VAT is computed on the net total (the sum of the rounded lines) and rounded to cents half up. Total = net + VAT.

Please fix the package so every invoice follows this rule exactly. Other code calls LineItem, line_net, invoice_totals and the CLI, so keep those working the same way.
