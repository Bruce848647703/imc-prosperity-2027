"""Deterministic synthetic-flow simulation for market-making research."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import List, Optional

from .book import Fill, Order, OrderBook, OrderType, Side
from .exchange import Exchange
from .market_maker import MarketMaker


@dataclass
class SimulationConfig:
    steps: int = 20_000
    seed: int = 7
    start_mid: float = 10_000.0
    tick_vol: float = 1.0
    taker_probability: float = 0.8
    max_taker_size: int = 8
    # Mean reversion helps keep the synthetic mid in a useful range.
    mean_reversion: float = 0.0005

    def __post_init__(self) -> None:
        if self.steps <= 0:
            raise ValueError("steps must be positive")
        if self.tick_vol < 0:
            raise ValueError("tick_vol must be non-negative")
        if not 0.0 <= self.taker_probability <= 1.0:
            raise ValueError("taker_probability must be in [0, 1]")
        if self.max_taker_size <= 0:
            raise ValueError("max_taker_size must be positive")


@dataclass
class SimulationResult:
    equity_curve: List[float] = field(default_factory=list)
    final_equity: float = 0.0
    total_pnl: float = 0.0
    max_drawdown: float = 0.0
    fills: List[Fill] = field(default_factory=list)
    final_position: int = 0
    max_abs_inventory: int = 0
    avg_abs_inventory: float = 0.0
    turnover: int = 0
    steps: int = 0


def max_drawdown(equity: List[float]) -> float:
    if not equity:
        return 0.0
    peak = equity[0]
    worst = 0.0
    for value in equity:
        peak = max(peak, value)
        worst = max(worst, peak - value)
    return worst


def run_simulation(config: SimulationConfig,
                   strategy: Optional[MarketMaker] = None) -> SimulationResult:
    if config.steps <= 0:
        raise ValueError("steps must be positive")
    if config.tick_vol < 0:
        raise ValueError("tick_vol must be non-negative")
    if not 0.0 <= config.taker_probability <= 1.0:
        raise ValueError("taker_probability must be in [0, 1]")

    rng = random.Random(config.seed)
    exchange = Exchange(book=OrderBook("TEST"))
    strategy = strategy or MarketMaker()
    mid = float(config.start_mid)
    noise_id = 1
    result = SimulationResult()
    inventory_sum = 0.0

    strategy.on_tick(exchange, mid, 0)
    result.equity_curve.append(exchange.account().equity(mid))

    for step in range(1, config.steps + 1):
        mid += rng.gauss(0.0, config.tick_vol)
        mid += config.mean_reversion * (config.start_mid - mid)
        if mid <= 1.0:
            mid = 1.0

        if rng.random() < config.taker_probability:
            side = Side.BUY if rng.random() < 0.5 else Side.SELL
            quantity = rng.randint(1, config.max_taker_size)
            result.fills.extend(exchange.submit(
                Order(noise_id, side, quantity, 0, OrderType.MARKET,
                      owner="noise")))
            noise_id += 1

        strategy.on_tick(exchange, mid, step)
        account = exchange.account()
        result.equity_curve.append(account.equity(mid))
        inventory_sum += abs(account.position)
        result.max_abs_inventory = max(result.max_abs_inventory,
                                       abs(account.position))

    result.final_equity = result.equity_curve[-1]
    result.total_pnl = result.final_equity
    result.max_drawdown = max_drawdown(result.equity_curve)
    result.final_position = exchange.account().position
    result.avg_abs_inventory = inventory_sum / max(config.steps, 1)
    result.turnover = sum(fill.quantity for fill in result.fills)
    result.steps = config.steps
    return result