#!/usr/bin/env python3
"""Run the local market-making simulation and print a trading-journal snapshot."""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from imc_sim.market_maker import MarketMaker, MarketMakerConfig  # noqa: E402
from imc_sim.runner import SimulationConfig, run_simulation  # noqa: E402


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--runs", type=int, default=1, help="number of consecutive seeds")
    parser.add_argument("--half-spread", type=int, default=2)
    parser.add_argument("--quote-size", type=int, default=10)
    parser.add_argument("--inventory-limit", type=int, default=100)
    parser.add_argument("--skew-per-lot", type=float, default=0.05)
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.steps <= 0 or args.runs <= 0:
        print("error: steps and runs must be positive", file=sys.stderr)
        return 2
    rows = []
    for offset in range(args.runs):
        seed = args.seed + offset
        strategy = MarketMaker(MarketMakerConfig(
            half_spread=args.half_spread,
            quote_size=args.quote_size,
            inventory_limit=args.inventory_limit,
            skew_per_lot=args.skew_per_lot,
        ))
        result = run_simulation(SimulationConfig(steps=args.steps, seed=seed),
                                strategy)
        rows.append({
            "seed": seed,
            "pnl": round(result.total_pnl, 2),
            "max_drawdown": round(result.max_drawdown, 2),
            "fills": len(result.fills),
            "turnover": result.turnover,
            "avg_abs_inventory": round(result.avg_abs_inventory, 2),
            "max_abs_inventory": result.max_abs_inventory,
            "final_position": result.final_position,
            "final_equity": round(result.final_equity, 2),
        })

    if args.json:
        print(json.dumps(rows, indent=2))
        return 0

    print("IMC preparation · market-making simulation")
    print(f"steps={args.steps} half_spread={args.half_spread} "
          f"quote_size={args.quote_size} inventory_limit={args.inventory_limit}")
    print(f"{'seed':>6} {'pnl':>10} {'maxDD':>10} {'fills':>7} "
          f"{'turnover':>9} {'avgInv':>8} {'maxInv':>7} {'finalPos':>9}")
    for row in rows:
        print(f"{row['seed']:>6} {row['pnl']:>10.2f} "
              f"{row['max_drawdown']:>10.2f} {row['fills']:>7} "
              f"{row['turnover']:>9} {row['avg_abs_inventory']:>8.2f} "
              f"{row['max_abs_inventory']:>7} {row['final_position']:>9}")
    if len(rows) > 1:
        mean_pnl = sum(row["pnl"] for row in rows) / len(rows)
        mean_dd = sum(row["max_drawdown"] for row in rows) / len(rows)
        print(f"\nmean pnl={mean_pnl:.2f}  mean maxDD={mean_dd:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())