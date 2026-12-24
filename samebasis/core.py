"""Quote arithmetic, in Decimal. An unknown stays unknown: it widens the range."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

ONE = Decimal(1)


@dataclass(frozen=True)
class Quote:
    supplier: str
    price: Decimal                 # in your currency, for `per` units
    per: int = 1                   # units that the price covers
    from_qty: int = 1              # smallest order that gets this price
    pack: int = 1                  # sold only in multiples of this
    freight: Decimal | None = None      # flat charge per order; None = not stated
    tax_rate: Decimal | None = None     # 0.18 for 18%; None = not stated
    tax_included: bool | None = None    # None = not stated


@dataclass(frozen=True)
class Offer:
    supplier: str
    order_qty: int
    low: Decimal            # total for the order, best case
    high: Decimal | None    # worst case; None = no limit can be given
    questions: tuple[str, ...]


def _unit_range(q: Quote, recover_tax: bool) -> tuple[Decimal, Decimal | None]:
    unit = q.price / q.per
    if q.tax_rate is None:
        if recover_tax:                       # tax can only be hiding inside the price
            return (unit, unit) if q.tax_included is False else (Decimal(0), unit)
        return (unit, unit) if q.tax_included else (unit, None)
    factor = ONE + q.tax_rate
    if_included = unit / factor if recover_tax else unit
    if_added = unit if recover_tax else unit * factor
    if q.tax_included is None:
        return if_included, if_added
    return (if_included,) * 2 if q.tax_included else (if_added,) * 2


def _questions(q: Quote, recover_tax: bool) -> tuple[str, ...]:
    out = []
    if q.tax_included is None and q.tax_rate != 0:
        out.append("Is tax included in the price?")
    settled = q.tax_included is (not recover_tax)   # the rate cannot change your cost
    if q.tax_rate is None and not settled:
        out.append("What is the tax rate?")
    if q.freight is None:
        out.append("What is the delivery charge?")
    return tuple(out)


def best_offer(quotes: list[Quote], need: int, recover_tax: bool = False) -> Offer:
    """Cheapest way to get at least `need` units from one supplier.

    Ordering more to reach a price break is considered, since it can cost less.
    """
    if need < 1:
        raise ValueError("quantity must be at least 1")
    offers = []
    for q in quotes:
        packs = -(-max(need, q.from_qty) // q.pack)
        qty = packs * q.pack
        low, high = _unit_range(q, recover_tax)
        freight = q.freight or Decimal(0)
        offers.append(Offer(q.supplier, qty, low * qty + freight,
                            None if high is None or q.freight is None else high * qty + freight,
                            _questions(q, recover_tax)))
    return min(offers, key=lambda o: (o.high is None, o.high if o.high is not None else o.low, o.order_qty))


def compare(quotes: list[Quote], need: int, recover_tax: bool = False) -> list[Offer]:
    by: dict[str, list[Quote]] = {}
    for q in quotes:
        by.setdefault(q.supplier, []).append(q)
    offers = [best_offer(v, need, recover_tax) for v in by.values()]
    return sorted(offers, key=lambda o: (o.low, o.high is None, o.high or 0))


def winner(offers: list[Offer]) -> str | None:
    """The supplier that is cheapest whatever the unknowns turn out to be."""
    for o in offers:
        if o.high is not None and all(o.high < x.low for x in offers if x is not o):
            return o.supplier
    return None
