import pytest

from imc_sim.book import Order, OrderBook, OrderType, Side


def order(order_id, side, quantity, price=0, type=OrderType.LIMIT, owner=""):
    return Order(order_id, side, quantity, price, type, owner)


def test_price_time_priority_and_partial_fill():
    book = OrderBook("TEST")
    book.submit(order(1, Side.SELL, 5, 100))
    book.submit(order(2, Side.SELL, 3, 100))
    fills = book.submit(order(3, Side.BUY, 6, 100))
    assert [(f.maker_id, f.quantity) for f in fills] == [(1, 5), (2, 1)]
    assert book.best_ask == 100
    assert book.depth(Side.SELL)[0].quantity == 2


def test_limit_remainder_rests_and_cancel_works():
    book = OrderBook("TEST")
    book.submit(order(1, Side.BUY, 5, 99))
    assert book.best_bid == 99
    assert book.cancel(1)
    assert book.best_bid is None
    assert not book.cancel(99)


def test_market_order_never_rests():
    book = OrderBook("TEST")
    assert book.submit(
        order(1, Side.SELL, 2, type=OrderType.MARKET)) == []
    assert book.best_ask is None


def test_crossing_limit_executes_then_rests_remainder():
    book = OrderBook("TEST")
    book.submit(order(1, Side.SELL, 4, 100))
    fills = book.submit(order(2, Side.BUY, 7, 100))
    assert sum(f.quantity for f in fills) == 4
    assert book.best_bid == 100
    assert book.depth(Side.BUY)[0].quantity == 3


def test_rejects_invalid_orders_and_duplicates():
    book = OrderBook("TEST")
    with pytest.raises(ValueError):
        book.submit(order(1, Side.BUY, 0, 100))
    with pytest.raises(ValueError):
        Order(1, Side.BUY, 5, 0)
    book.submit(order(1, Side.BUY, 5, 99))
    with pytest.raises(ValueError):
        book.submit(order(1, Side.SELL, 5, 101))


def test_depth_is_sorted_best_first():
    book = OrderBook("TEST")
    for index, price in enumerate((99, 100, 98), start=1):
        book.submit(order(index, Side.BUY, 1, price))
    assert [level.price for level in book.depth(Side.BUY, 3)] == [100, 99, 98]