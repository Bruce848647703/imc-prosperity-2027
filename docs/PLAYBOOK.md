# Prosperity 2027 playbook

## Status and eligibility

Prosperity 4 ended in April 2026. Prosperity 5 dates and registration were not
announced as of December 2026. Watch <https://prosperity.imc.com/>; registration
and the terms must be completed by the participating student, not by an
assistant.

Typical rules from previous editions (verify the next official rules):

- university students, often teams of 1–5;
- Python algorithms for the algorithmic rounds;
- a manual trading challenge each round;
- prizes may require proof of enrollment, age 18+ and an eligible region.

## Team roles

A team of four is easier than solo:

| Role | Responsibility |
|---|---|
| Strategist | round mechanics, fair value, risk limits |
| Engineer | Python bot, local replay, submission hygiene |
| Options/ETF | Greeks, baskets, arbitrage relationships |
| Manual trader | in-round decisions, notes, post-mortem |

With fewer people, one person can hold two roles, but keep the roles explicit.

## Eight-week preparation

### Week 1 — market microstructure

- Limit order book, price-time priority, queue position.
- Spread, inventory, adverse selection and markout.
- Read the previous Prosperity round write-ups and public post-mortems.
- Run `scripts/run_simulation.py`; change spread, size and limit.

### Week 2 — local backtester

- Record every fill, inventory and PnL point.
- Add latency and cancel/replace tests.
- Add fees and a markout metric.
- Freeze a deterministic seed set and benchmark all changes.

### Week 3 — market making

- Fair value from mid, microprice or a small alpha.
- Inventory skew and hard limits.
- Quote sizes that cannot breach the limit.
- Compare PnL, drawdown, fill count, average inventory and turnover.

### Week 4 — ETF and basket arbitrage

- Build a synthetic fair value from components.
- Handle stale quotes and one-sided books.
- Model transaction costs and hedge execution.

### Week 5 — options

- Black-Scholes, delta/gamma/vega, implied volatility.
- Market making with Greeks and inventory limits.
- Test expiry, deep ITM/OTM and zero-vol cases.

### Week 6 — manual round

- Keep a decision log: information, hypothesis, action, result.
- Practice probability calibration and position sizing.
- Do not let one manual round wipe out algorithmic PnL.

### Week 7 — integration

- One bot, one config, one submission command.
- Crash recovery: empty book, missing product, malformed input.
- Replay every previous round locally.
- Freeze a stable branch.

### Week 8 — mock competition

- Run a 2–3 hour mock with a teammate injecting failures.
- Review PnL attribution and worst decisions.
- Prepare the final submission checklist.

## Round workflow

1. Read the official round description twice; list every tradable product and
   mechanic.
2. Build a minimal local replay before optimizing anything.
3. Establish a naive baseline: passive spread, no alpha.
4. Add one improvement at a time; keep the previous result.
5. Track PnL, max drawdown, inventory, turnover and fill count.
6. Submit early; keep the last known-good version.
7. Write a five-line post-mortem after every round.

## Journal template

```text
Round:
Products:
Hypothesis:
Fair-value method:
Quotes / position limits:
Fees and slippage assumptions:
PnL:
Max drawdown:
Average / max inventory:
Turnover:
What worked:
What failed:
Next change:
```

## Metrics that matter more than raw PnL

- risk-adjusted PnL (PnL / max drawdown);
- fill count and turnover;
- average and maximum absolute inventory;
- markout at 1/5/20 ticks;
- PnL by product and by side;
- behavior on empty and one-sided books.

## Simulator limitations

The current local simulator uses synthetic taker flow and a single product. It
is for inventory and accounting discipline, not for predicting a specific IMC
round. When round data arrives, replace the synthetic flow with a recorded
order-book replay and keep the same metrics and journal.
