from imc_sim.market_maker import MarketMaker, MarketMakerConfig
from imc_sim.runner import SimulationConfig, run_simulation


def test_simulation_is_deterministic():
    config = SimulationConfig(steps=2_000, seed=11)
    one = run_simulation(config)
    two = run_simulation(config)
    assert one.equity_curve == two.equity_curve
    assert one.final_position == two.final_position
    assert one.total_pnl == two.total_pnl


def test_market_maker_respects_inventory_bounds():
    config = SimulationConfig(steps=5_000, seed=3, taker_probability=0.9)
    strategy = MarketMaker(MarketMakerConfig(
        half_spread=2, quote_size=5, inventory_limit=20))
    result = run_simulation(config, strategy)
    assert result.max_abs_inventory <= 20
    assert abs(result.final_position) <= 20


def test_metrics_are_consistent():
    result = run_simulation(SimulationConfig(steps=1_000, seed=5))
    assert result.steps == 1_000
    assert len(result.equity_curve) == 1_001
    assert result.final_equity == result.equity_curve[-1]
    assert result.total_pnl == result.final_equity
    assert result.max_drawdown >= 0.0
    assert result.turnover >= 0
    assert result.avg_abs_inventory >= 0.0


def test_taker_flow_can_fill_resting_quotes():
    result = run_simulation(SimulationConfig(
        steps=2_000, seed=2, taker_probability=1.0))
    assert result.fills
    assert result.turnover > 0

def test_invalid_simulation_and_market_maker_settings_are_rejected():
    import pytest

    with pytest.raises(ValueError):
        SimulationConfig(steps=0)
    with pytest.raises(ValueError):
        SimulationConfig(tick_vol=-1)
    with pytest.raises(ValueError):
        SimulationConfig(taker_probability=1.5)
    with pytest.raises(ValueError):
        MarketMakerConfig(half_spread=0)
    with pytest.raises(ValueError):
        MarketMakerConfig(quote_size=0)
    with pytest.raises(ValueError):
        MarketMakerConfig(inventory_limit=0)
    with pytest.raises(ValueError):
        MarketMakerConfig(inventory_limit=10, inventory_buffer=10)
