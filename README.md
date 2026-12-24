# samebasis

**Which supplier is really cheapest at the quantity you need?**

One quote is per dozen before tax. Another is per piece with tax. A third is in rupees, sold in packs of 50, and says nothing about tax at all. samebasis puts them on the same basis, and it never fills a gap with a guess: a missing fact becomes a price range and a question for the supplier.

```
$ samebasis examples/towels.csv --qty 200 --rate INR=0.01

Supplier         Order                  Total    Per unit needed
Blue Loom          200       450.00 to 554.55       2.25 to 2.77
Harbour Linen      200                 610.00               3.05
North Mill         240                 680.64               3.40

Cheapest: Blue Loom, whatever the open questions turn out to be.

Ask before you order:
  Blue Loom: Is tax included in the price?
```

The suppliers, prices and exchange rate are invented.

## Install

You need Python 3.10 or newer. Open a terminal and run:

```bash
python3 -m pip install "git+https://github.com/vjalr/samebasis"
```

There are no other packages to install. If your shell cannot find `samebasis`, use `python3 -m samebasis` in its place.

## Your file

A CSV with one row per price. Give a supplier several rows if the price drops at larger quantities.

| Column | Meaning | If empty |
| --- | --- | --- |
| `supplier` | name | required |
| `price` | price as quoted | required |
| `currency` | such as INR | your own currency |
| `per` | units the price covers, 12 for a dozen | 1 |
| `from_qty` | smallest order that gets this price | 1 |
| `pack` | sold only in multiples of this | 1 |
| `freight` | flat delivery charge per order | unknown, becomes a question |
| `tax_rate` | in percent, such as 25.5 | unknown, becomes a question |
| `tax_included` | yes or no | unknown, becomes a question |

## Useful options

- `--up-to 400` shows which supplier wins at every quantity up to 400.
- `--recover-tax` leaves tax out, for businesses that reclaim it.
- `--currency` sets the currency to compare in. The default is EUR.

It also notices when ordering more costs less, for example 100 units at a price break instead of 90 at the full price.

## Limits

- Import duty, tax on freight, payment terms, quality and delivery time are not included.
- Exchange rates are the ones you type in.
- An empty `per`, `from_qty` or `pack` counts as 1, so check those yourself.

## Similar tools

Several exist. [open-docket](https://github.com/gencodiv/open-docket) also ranks quotes by landed cost, and [quote-compare](https://github.com/ali-dazai/quote-compare) reads quotes from PDFs and scans. samebasis is for typed-in quotes with gaps: it keeps each unknown as a range and names a winner only when no answer could change it.

## Run the tests

```bash
git clone https://github.com/vjalr/samebasis
cd samebasis
python3 -m pip install . pytest
python3 -m pytest
```

MIT licensed.
