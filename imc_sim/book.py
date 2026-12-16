"""Price-time-priority limit order book for integer ticks and lots."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Deque, Dict, List, Optional, Tuple


class Side(Enum):
    BUY = 1
    SELL = -1

    @property
    def opposite(self) -> "Side":
        return Side.SELL if self is Side.BUY else Side.BUY


class OrderType(Enum):
    LIMIT = "limit"
    MARKET = "market"


@dataclass(frozen=True)
class Order:
    order_id: int
    side: Side
    quantity: int
    price: int = 0
    type: OrderType = OrderType.LIMIT
    owner: str = ""

    def __post_init__(self) -> None:
        if self.order_id <= 0:
            raise ValueError("order_id must be positive")
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")
        if self.type is OrderType.LIMIT and self.price <= 0:
            raise ValueError("limit orders need a positive price")


@dataclass(frozen=True)
class Fill:
    taker_id: int
    maker_id: int
    price: int
    quantity: int
    taker_side: Side
    taker_owner: str = ""
    maker_owner: str = ""


@dataclass(frozen=True)
class Level:
    price: int
    quantity: int
    orders: int


class OrderBook:
    """Single-product limit order book.

    The book is intentionally small and allocation-light enough for simulation:
    price levels are dicts of deques and order ids index their location for
    O(1) cancellation.
    """

    def __init__(self, product: str = "") -> None:
        self.product = product
        self._bids: Dict[int, Deque[Order]] = {}
        self._asks: Dict[int, Deque[Order]] = {}
        self._locations: Dict[int, Tuple[Side, int]] = {}

    @property
    def best_bid(self) -> Optional[int]:
        return max(self._bids) if self._bids else None

    @property
    def best_ask(self) -> Optional[int]:
        return min(self._asks) if self._asks else None

    @property
    def spread(self) -> Optional[int]:
        if self.best_bid is None or self.best_ask is None:
            return None
        return self.best_ask - self.best_bid

    def depth(self, side: Side, levels: int = 5) -> List[Level]:
        book = self._bids if side is Side.BUY else self._asks
        prices = sorted(book, reverse=side is Side.BUY)[:levels]
        return [
            Level(price, sum(o.quantity for o in book[price]), len(book[price]))
            for price in prices
        ]

    def contains(self, order_id: int) -> bool:
        return order_id in self._locations

    def submit(self, order: Order) -> List[Fill]:
        """Match an order and rest any limit remainder."""
        if order.order_id in self._locations:
            raise ValueError(f"duplicate order id {order.order_id}")

        fills = self._match(order)
        remaining = order.quantity - sum(fill.quantity for fill in fills)
        if remaining > 0 and order.type is OrderType.LIMIT:
            self._rest(order.order_id, order.side, order.price, remaining,
                       order.owner)
        return fills

    def cancel(self, order_id: int) -> bool:
        location = self._locations.pop(order_id, None)
        if location is None:
            return False
        side, price = location
        book = self._bids if side is Side.BUY else self._asks
        queue = book.get(price)
        if queue is None:
            return False
        for order in list(queue):
            if order.order_id == order_id:
                queue.remove(order)
                break
        if not queue:
            del book[price]
        return True

    def clear(self) -> None:
        self._bids.clear()
        self._asks.clear()
        self._locations.clear()

    def _match(self, taker: Order) -> List[Fill]:
        opposite = self._asks if taker.side is Side.BUY else self._bids
        fills: List[Fill] = []
        remaining = taker.quantity

        while remaining > 0 and opposite:
            price = min(opposite) if taker.side is Side.BUY else max(opposite)
            if taker.type is OrderType.LIMIT:
                if taker.side is Side.BUY and price > taker.price:
                    break
                if taker.side is Side.SELL and price < taker.price:
                    break
            queue = opposite[price]
            while remaining > 0 and queue:
                maker = queue[0]
                traded = min(remaining, maker.quantity)
                fills.append(Fill(taker.order_id, maker.order_id, price, traded,
                                  taker.side, taker.owner, maker.owner))
                remaining -= traded
                if traded == maker.quantity:
                    queue.popleft()
                    self._locations.pop(maker.order_id, None)
                else:
                    queue[0] = Order(
                        maker.order_id, maker.side, maker.quantity - traded,
                        maker.price, maker.type, maker.owner)
            if not queue:
                del opposite[price]
        return fills

    def _rest(self, order_id: int, side: Side, price: int, quantity: int,
              owner: str) -> None:
        book = self._bids if side is Side.BUY else self._asks
        queue = book.setdefault(price, deque())
        queue.append(Order(order_id, side, quantity, price, OrderType.LIMIT,
                           owner))
        self._locations[order_id] = (side, price)
