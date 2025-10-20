"""Configuration loading utilities."""
from __future__ import annotations

import dataclasses
import pathlib
from typing import Any, Dict, List

import yaml


@dataclasses.dataclass
class MetaTraderSettings:
    login: int
    password: str
    server: str
    path: str | None
    timezone: str


@dataclasses.dataclass
class StrategyConfig:
    name: str
    weight: float
    params: Dict[str, Any]


@dataclasses.dataclass
class EngineSettings:
    symbols: List[str]
    timeframe: str
    warmup_bars: int
    max_bars: int
    polling_interval_seconds: int
    max_parallel_symbols: int
    cache_data: bool


@dataclasses.dataclass
class RiskSettings:
    account_equity_risk_pct: float
    max_positions: int
    atr_period: int
    atr_multiplier: float
    max_leverage: float
    slippage_pips: float


@dataclasses.dataclass
class OptimizationSettings:
    walkforward_windows: int
    scoring_metric: str
    top_k: int


@dataclasses.dataclass
class BacktestSettings:
    start: str
    end: str
    initial_balance: float
    commission_per_lot: float
    optimization: OptimizationSettings


@dataclasses.dataclass
class Config:
    meta_trader: MetaTraderSettings
    engine: EngineSettings
    risk: RiskSettings
    strategies: List[StrategyConfig]
    backtest: BacktestSettings


def load_config(path: str | pathlib.Path) -> Config:
    """Load configuration from YAML file."""
    config_path = pathlib.Path(path)
    with config_path.open("r", encoding="utf-8") as fh:
        raw: Dict[str, Any] = yaml.safe_load(fh)

    return Config(
        meta_trader=MetaTraderSettings(**raw["meta_trader"]),
        engine=EngineSettings(**raw["engine"]),
        risk=RiskSettings(**raw["risk"]),
        strategies=[StrategyConfig(**entry) for entry in raw["strategies"]],
        backtest=BacktestSettings(
            **{k: v for k, v in raw["backtest"].items() if k != "optimization"},
            optimization=OptimizationSettings(**raw["backtest"]["optimization"]),
        ),
    )
