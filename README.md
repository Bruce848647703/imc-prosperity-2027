# IMC Prosperity 2027 preparation

A local, deterministic research lab for the IMC Prosperity trading challenge.
It is **not** an official IMC simulator and does not contain round data. It is a
practice environment for the parts that repeat every year:

- price-time-priority limit order book;
- market-making with inventory limits and skew;
- taker flow, fills, cash and mark-to-market PnL;
- a reproducible random market so every experiment has a seed;
- a small CLI report you can use for a weekly trading journal.

> Prosperity 4 finished in April 2026. Prosperity 5 dates and registration are
> not announced as of December 2026. Register at
> <https://prosperity.imc.com/> when IMC opens it; this repository only prepares
> the engineering and research.

## Quick start

```bash
python -m pytest tests -q
python scripts/run_simulation.py --steps 20000 --seed 7
```

No third-party runtime dependencies; `pytest` is only needed for tests.

## What is implemented

```text
imc_sim/
  book.py       # price-time-priority limit order book
  exchange.py   # cash, position, fills and mark-to-market
  market_maker.py
  runner.py     # deterministic random-flow simulation
  metrics.py    # PnL, drawdown, turnover, inventory summary
tests/
scripts/run_simulation.py
docs/PLAYBOOK.md
```

## Order book

- Integer prices and quantities.
- Limit, market and cancel.
- Strict price-time priority.
- Partial fills and resting remainders.
- Best bid/ask and aggregated depth.

## Market maker

The example strategy quotes around a reservation price:

```text
reservation = fair_value - inventory * skew_per_lot
bid         = reservation - half_spread
ask         = reservation + half_spread
```

It cancels and requotes every tick, shrinks the side that would increase
inventory beyond the limit, and never quotes a crossed market.

## Simulation model

Each step:

1. the synthetic mid-price moves;
2. random taker flow may hit resting quotes;
3. the strategy cancels stale quotes and posts new ones;
4. equity is marked at the new mid.

This is intentionally simple. It lets us test inventory logic and accounting
without pretending to know the real IMC round mechanics.

## Next steps for Prosperity 5

- Add product-specific fair-value models when round data is released.
- Add ETF/basket arbitrage and options Greeks modules.
- Add a manual-round log and decision journal.
- Replace the synthetic flow with recorded round order books when available.

See [docs/PLAYBOOK.md](docs/PLAYBOOK.md) for the 8-week preparation plan and a
round-by-round checklist.
