"""A small inventory-aware market maker."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from .book import Order, OrderType, Side
from .exchange import Exchange


@dataclass
class MarketMakerConfig:
    half_spread: int = 2
    quote_size: int = 10
    inventory_limit: int = 100
    # Shift the reservation price by this many ticks per lot of inventory.
    skew_per_lot: float = 0.05
    # Stop quoting a side when inventory is this close to the limit.
    inventory_buffer: int = 0

    def __post_init__(self) -> None:
        if self.half_spread < 1:
            raise ValueError("half_spread must be at least one tick")
        if self.quote_size <= 0:
            raise ValueError("quote_size must be positive")
        if self.inventory_limit <= 0:
            raise ValueError("inventory_limit must be positive")
        if self.skew_per_lot < 0:
            raise ValueError("skew_per_lot must be non-negative")
        if not 0 <= self.inventory_buffer < self.inventory_limit:
            raise ValueError("inventory_buffer must be below inventory_limit")


@dataclass
class MarketMaker:
    config: MarketMakerConfig = field(default_factory=MarketMakerConfig)
    next_order_id: int = 1_000_000
    bid_id: Optional[int] = None
    ask_id: Optional[int] = None

    def on_tick(self, exchange: Exchange, fair_value: float, step: int) -> None:
        """Cancel stale quotes, then post a fresh two-sided market."""
        self.cancel_quotes(exchange)
        account = exchange.account("strategy")
        reservation = fair_value - account.position * self.config.skew_per_lot
        bid = int(math.floor(reservation - self.config.half_spread))
        ask = int(math.ceil(reservation + self.config.half_spread))
        if bid >= ask:
            bid = ask - 1
        if bid <= 0:
            bid = 1

        best_bid = exchange.book.best_bid
        best_ask = exchange.book.best_ask
        if best_ask is not None and bid >= best_ask:
            bid = best_ask - 1
        if best_bid is not None and ask <= best_bid:
            ask = best_bid + 1
        if bid >= ask:
            ask = bid + 1

        limit = self.config.inventory_limit - self.config.inventory_buffer
        bid_quantity = min(self.config.quote_size, limit - account.position)
        ask_quantity = min(self.config.quote_size, limit + account.position)
        if bid_quantity > 0:
            self.bid_id = self.next_order_id
            self.next_order_id += 1
            exchange.submit(Order(self.bid_id, Side.BUY, bid_quantity, bid,
                                  OrderType.LIMIT, owner="strategy"))
        if ask_quantity > 0:
            self.ask_id = self.next_order_id
            self.next_order_id += 1
            exchange.submit(Order(self.ask_id, Side.SELL, ask_quantity, ask,
                                  OrderType.LIMIT, owner="strategy"))

    def cancel_quotes(self, exchange: Exchange) -> None:
        if self.bid_id is not None:
            exchange.cancel(self.bid_id)
            self.bid_id = None
        if self.ask_id is not None:
            exchange.cancel(self.ask_id)
            self.ask_id = None