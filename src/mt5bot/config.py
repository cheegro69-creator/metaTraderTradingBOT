"""Configuration loading utilities for the MetaTrader 5 trading bot."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


@dataclass
class TimeframeConfig:
    """Configuration for a single timeframe used by a strategy."""

    timeframe: str
    lookback: int
    indicators: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class RiskConfig:
    """Configuration data for risk and trade management."""

    max_risk_per_trade: float = 0.01
    max_daily_drawdown: float = 0.05
    max_position_size: Optional[float] = None
    stop_loss_atr_multiple: float = 1.5
    take_profit_atr_multiple: float = 2.5


@dataclass
class StrategyConfig:
    """Configuration describing a trading strategy."""

    name: str
    symbol: str
    timeframes: List[TimeframeConfig]
    parameters: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DataConfig:
    """Configuration for fetching and caching market data."""

    refresh_interval_sec: int = 60
    history_days: int = 30
    cache_directory: Optional[str] = None


@dataclass
class BotConfig:
    """Top level configuration object for the bot."""

    strategies: List[StrategyConfig]
    risk: RiskConfig = field(default_factory=RiskConfig)
    data: DataConfig = field(default_factory=DataConfig)
    account_login: Optional[int] = None
    account_password: Optional[str] = None
    account_server: Optional[str] = None


def _load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_config(path: str | Path) -> BotConfig:
    """Load configuration from a YAML file."""

    resolved = Path(path).expanduser().resolve()
    raw = _load_yaml(resolved)

    strategies = [
        StrategyConfig(
            name=item["name"],
            symbol=item["symbol"],
            timeframes=[
                TimeframeConfig(
                    timeframe=tf["timeframe"],
                    lookback=tf.get("lookback", 250),
                    indicators=tf.get("indicators", []),
                )
                for tf in item.get("timeframes", [])
            ],
            parameters=item.get("parameters", {}),
        )
        for item in raw.get("strategies", [])
    ]

    risk_cfg = RiskConfig(**raw.get("risk", {}))
    data_cfg = DataConfig(**raw.get("data", {}))

    return BotConfig(
        strategies=strategies,
        risk=risk_cfg,
        data=data_cfg,
        account_login=raw.get("account", {}).get("login"),
        account_password=raw.get("account", {}).get("password"),
        account_server=raw.get("account", {}).get("server"),
    )


__all__ = [
    "BotConfig",
    "RiskConfig",
    "StrategyConfig",
    "TimeframeConfig",
    "DataConfig",
    "load_config",
]
