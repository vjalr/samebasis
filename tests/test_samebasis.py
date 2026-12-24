from decimal import Decimal as D

from samebasis import Quote, best_offer, compare, winner
from samebasis.cli import main


def q(name="A", price="10", **k):
    base = dict(freight=D(0), tax_rate=D(0), tax_included=False)
    return Quote(name, D(price), **{**base, **k})


def test_price_per_dozen():
    assert best_offer([q(price="120", per=12)], 24).low == 240


def test_pack_size_rounds_up():
    o = best_offer([q(pack=50)], 60)
    assert (o.order_qty, o.low) == (100, 1000)


def test_buying_more_can_cost_less():
    o = best_offer([q(), q(price="8", from_qty=100)], 90)
    assert (o.order_qty, o.low) == (100, 800)


def test_tax_both_ways():
    added, included = q(tax_rate=D("0.25")), q(tax_rate=D("0.25"), tax_included=True)
    assert best_offer([added], 1).low == D("12.5")
    assert best_offer([included], 1).low == 10
    assert best_offer([added], 1, recover_tax=True).low == 10
    assert best_offer([included], 1, recover_tax=True).low == 8


def test_unknown_tax_gives_a_range_and_a_question():
    o = best_offer([q(tax_rate=D("0.25"), tax_included=None)], 1)
    assert (o.low, o.high) == (10, D("12.5")) and "tax" in o.questions[0]


def test_unknown_freight_never_wins():
    offers = compare([q("A", "1", freight=None), q("B", "10")], 1)
    assert offers[0].supplier == "A" and winner(offers) is None


def test_winner_can_be_certain_despite_unknowns():
    assert winner(compare([q("A", "10", tax_rate=D("0.2"), tax_included=None), q("B", "13")], 1)) == "A"


def test_tie_has_no_winner():
    assert winner(compare([q("A"), q("B")], 1)) is None


def test_missing_rate_only_asked_when_it_matters():
    assert not best_offer([q(tax_rate=None, tax_included=True)], 1).questions
    assert not best_offer([q(tax_rate=None, tax_included=False)], 1, recover_tax=True).questions
    assert best_offer([q(tax_rate=None, tax_included=False)], 1).high is None


def test_cli(tmp_path, capsys):
    f = tmp_path / "q.csv"
    f.write_text("supplier,price,currency\nA,100,INR\n")
    assert main([str(f), "--qty", "1"]) == 2
    assert "--rate INR" in capsys.readouterr().err
    assert main([str(f), "--qty", "1", "--rate", "inr=0.01"]) == 0
    assert "delivery charge" in capsys.readouterr().out
