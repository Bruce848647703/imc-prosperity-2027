"""Cash and position accounting around a limit order book."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from .book import Fill, Order, OrderBook, Side


@dataclass
class Account:
    cash: float = 0.0
    position: int = 0
    fills: int = 0

    def equity(self, mid: float) -> float:
        return self.cash + self.position * mid


@dataclass
class Exchange:
    """One product, many accounts, one order book.

    The exchange does not enforce buying power: it is a research simulator, not
    a broker. Every fill updates both sides of the trade, so market-making PnL
    includes the inventory that taker flow leaves behind.
    """

    book: OrderBook
    fee_bps: float = 0.0
    accounts: Dict[str, Account] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.fee_bps < 0:
            raise ValueError("fee_bps must be non-negative")
        self.accounts.setdefault("strategy", Account())
        self.accounts.setdefault("noise", Account())

    def account(self, name: str = "strategy") -> Account:
        return self.accounts.setdefault(name, Account())

    def submit(self, order: Order) -> List[Fill]:
        fills = self.book.submit(order)
        for fill in fills:
            self._apply(fill.taker_owner, fill.taker_side, fill)
            self._apply(fill.maker_owner, fill.taker_side.opposite, fill)
        return fills

    def cancel(self, order_id: int) -> bool:
        return self.book.cancel(order_id)

    def _apply(self, owner: str, side: Side, fill: Fill) -> None:
        account = self.account(owner or "strategy")
        signed = fill.quantity if side is Side.BUY else -fill.quantity
        notional = fill.price * fill.quantity
        fee = abs(notional) * self.fee_bps / 10_000.0
        account.cash -= signed * fill.price + fee
        account.position += signed
        account.fills += 1


@dataclass(frozen=True)
class PortfolioSnapshot:
    account: str
    cash: float
    position: int
    equity: float
    fills: int


def snapshot(exchange: Exchange, mid: float,
             account: str = "strategy") -> PortfolioSnapshot:
    state = exchange.account(account)
    return PortfolioSnapshot(account, state.cash, state.position,
                             state.equity(mid), state.fills)
