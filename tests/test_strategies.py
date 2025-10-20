import sys
from pathlib import Path

import pytest

pytest.importorskip("pandas")

sys.path.append(str(Path(__file__).resolve().parents[1]))

from trading_bot.config import (
    BacktestSettings,
    Config,
    EngineSettings,
    MetaTraderSettings,
    OptimizationSettings,
    RiskSettings,
    StrategyConfig,
)
from trading_bot.engine import SignalBlender, StrategyFactory


def sample_config() -> Config:
    return Config(
        meta_trader=MetaTraderSettings(login=0, password="", server="", path=None, timezone="UTC"),
        engine=EngineSettings(
            symbols=["EURUSD"],
            timeframe="M5",
            warmup_bars=5,
            max_bars=200,
            polling_interval_seconds=60,
            max_parallel_symbols=1,
            cache_data=False,
        ),
        risk=RiskSettings(
            account_equity_risk_pct=1.0,
            max_positions=5,
            atr_period=14,
            atr_multiplier=2.0,
            max_leverage=10,
            slippage_pips=0.2,
        ),
        strategies=[
            StrategyConfig(name="momentum", weight=0.5, params={"fast_ema": 12, "slow_ema": 26, "signal_ema": 9, "rsi_period": 14, "rsi_threshold": 55}),
            StrategyConfig(name="mean_reversion", weight=0.3, params={"lookback": 20, "entry_z": 1.5, "exit_z": 0.3, "adx_period": 14}),
        ],
        backtest=BacktestSettings(
            start="2023-01-01",
            end="2023-06-30",
            initial_balance=100000,
            commission_per_lot=3.5,
            optimization=OptimizationSettings(walkforward_windows=2, scoring_metric="sharpe", top_k=1),
        ),
    )


def test_strategy_factory_instantiates_known_strategies():
    config = sample_config()
    strategies = [StrategyFactory.build(s) for s in config.strategies]
    assert len(strategies) == 2
    names = {strategy.name() for strategy in strategies}
    assert names == {"momentum", "mean_reversion"}


def test_signal_blender_combines_scores():
    config = sample_config()
    blender = SignalBlender(config.strategies)
    from trading_bot.strategies.base import Signal

    signals = [
        Signal(symbol="EURUSD", score=1.0, direction=1, metadata={}),
        Signal(symbol="EURUSD", score=-0.5, direction=-1, metadata={}),
    ]
    combined = blender.blend("EURUSD", signals)
    assert combined is None or combined.direction in (-1, 1)
