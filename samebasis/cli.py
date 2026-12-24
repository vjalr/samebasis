from __future__ import annotations

import argparse
import csv
import sys
from decimal import Decimal, InvalidOperation

from .core import Quote, compare, winner

COLUMNS = {"supplier", "price", "currency", "per", "from_qty", "pack", "freight", "tax_rate", "tax_included"}


def read(path: str, home: str, rates: dict[str, Decimal]) -> list[Quote]:
    quotes = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = csv.DictReader(f)
        names = set(rows.fieldnames or [])
        if not {"supplier", "price"} <= names:
            raise ValueError("the file needs at least 'supplier' and 'price'")
        if names - COLUMNS:
            raise ValueError("unknown columns: " + ", ".join(sorted(names - COLUMNS)))
        for line, row in enumerate(rows, 2):
            get = lambda k: (row.get(k) or "").strip()

            def number(key: str, default=None):
                if not get(key):
                    return default
                try:
                    value = Decimal(get(key).rstrip("%"))
                except InvalidOperation:
                    raise ValueError(f"line {line}: {key} is not a number") from None
                if not value.is_finite() or value < 0:
                    raise ValueError(f"line {line}: {key} must be zero or more")
                return value

            def whole(key: str) -> int:
                value = number(key, Decimal(1))
                if value < 1 or value != int(value):
                    raise ValueError(f"line {line}: {key} must be a whole number above zero")
                return int(value)

            currency = (get("currency") or home).upper()
            if currency not in rates:
                raise ValueError(f"line {line}: add --rate {currency}=... (how many {home} one {currency} buys)")
            price, freight, tax = number("price"), number("freight"), number("tax_rate")
            if not get("supplier") or price is None:
                raise ValueError(f"line {line}: supplier or price is empty")
            word = get("tax_included").lower()
            if word not in ("", "yes", "no"):
                raise ValueError(f"line {line}: tax_included must be yes, no or empty")
            quotes.append(Quote(get("supplier"), price * rates[currency], whole("per"), whole("from_qty"),
                                whole("pack"), None if freight is None else freight * rates[currency],
                                None if tax is None else tax / 100, {"": None, "yes": True, "no": False}[word]))
    if not quotes:
        raise ValueError("the file has no quotes")
    return quotes


def switches(quotes: list[Quote], top: int, recover: bool) -> list[tuple[int, int, str | None]]:
    out: list[tuple[int, int, str | None]] = []
    for n in range(1, top + 1):
        w = winner(compare(quotes, n, recover))
        if out and out[-1][2] == w:
            out[-1] = (out[-1][0], n, w)
        else:
            out.append((n, n, w))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="samebasis", description="Compare supplier quotes on the same basis.")
    p.add_argument("file", help="CSV of quotes")
    p.add_argument("--qty", type=int, required=True, help="units you need")
    p.add_argument("--currency", default="EUR", help="currency to compare in (default EUR)")
    p.add_argument("--rate", action="append", default=[], metavar="INR=0.01", help="value of one unit in your currency")
    p.add_argument("--recover-tax", action="store_true", help="you reclaim the tax, so leave it out")
    p.add_argument("--up-to", type=int, metavar="N", help="also show who wins at every quantity up to N")
    a = p.parse_args(argv)
    home = a.currency.upper()
    try:
        rates = {home: Decimal(1)}
        for r in a.rate:
            code, _, value = r.partition("=")
            try:
                rates[code.upper()] = Decimal(value)
            except InvalidOperation:
                raise ValueError(f"--rate {r} should look like INR=0.01") from None
            if not rates[code.upper()].is_finite() or rates[code.upper()] <= 0:
                raise ValueError("--rate must be above zero")
        if a.up_to is not None and not 1 <= a.up_to <= 20000:
            raise ValueError("--up-to must be from 1 to 20000")
        quotes = read(a.file, home, rates)
        offers = compare(quotes, a.qty, a.recover_tax)
        spans = switches(quotes, a.up_to, a.recover_tax) if a.up_to else []
    except (OSError, ValueError) as e:
        print(f"samebasis: {e}", file=sys.stderr)
        return 2
    print(f"To get {a.qty} units, in {home}, tax {'left out' if a.recover_tax else 'included'}\n")
    width = max(8, *(len(o.supplier) for o in offers))
    print(f"{'Supplier':<{width}}  {'Order':>7}  {'Total':>21}  {'Per unit needed':>17}")
    for o in offers:
        def span(d: int) -> str:
            if o.high is None:
                return f"{o.low / d:.2f} or more"
            return f"{o.low / d:.2f}" if o.low == o.high else f"{o.low / d:.2f} to {o.high / d:.2f}"
        print(f"{o.supplier:<{width}}  {o.order_qty:>7}  {span(1):>21}  {span(a.qty):>17}")
    w = winner(offers)
    if len(offers) == 1:
        print("\nOnly one supplier, so there is nothing to compare.")
    else:
        print(f"\nCheapest: {w}, whatever the open questions turn out to be." if w and any(o.questions for o in offers)
              else f"\nCheapest: {w}" if w else "\nCannot say who is cheapest yet.")
    asks = [f"  {o.supplier}: {q}" for o in offers for q in o.questions]
    if asks:
        print("\nAsk before you order:\n" + "\n".join(asks))
    if spans:
        print("\nWho wins at each quantity:")
        for lo, hi, who in spans:
            print(f"  {lo if lo == hi else f'{lo} to {hi}'}: {who or 'cannot say yet, or a tie'}")
    return 0
