"""Trading pipeline orchestrating data, strategy, and risk management."""
from __future__ import annotations

import datetime as dt
import logging
from collections import defaultdict
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from .config import BotConfig, load_config
from .data.client import MT5Client, MT5Credentials
from .risk.manager import PositionSizingResult, RiskManager
from .strategies.base import Strategy
from .strategies.multi_timeframe_momentum import MultiTimeframeMomentumStrategy

TIMEFRAME_MAPPING = {
    "M1": 1,
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "H1": 60,
    "H4": 240,
    "D1": 1440,
}


class StrategyFactory:
    """Factory responsible for instantiating strategy objects by name."""

    registry = {
        "multi_timeframe_momentum": MultiTimeframeMomentumStrategy,
    }

    @classmethod
    def create(cls, name: str, symbol: str, parameters: Optional[Dict[str, float]] = None) -> Strategy:
        if name not in cls.registry:
            raise KeyError(f"Unknown strategy '{name}'")
        return cls.registry[name](symbol, parameters)


class TradingPipeline:
    """Manage the cycle of fetching data, generating signals, and placing orders."""

    def __init__(self, config: BotConfig, logger: Optional[logging.Logger] = None) -> None:
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        cache_dir = (
            Path(config.data.cache_directory).expanduser().resolve()
            if config.data.cache_directory
            else None
        )
        creds = MT5Credentials(
            login=config.account_login,
            password=config.account_password,
            server=config.account_server,
        )
        self.client = MT5Client(creds, cache_dir)

    def _fetch_timeframe_data(
        self, symbol: str, timeframe: str, lookback: int
    ) -> pd.DataFrame:
        if timeframe not in TIMEFRAME_MAPPING:
            raise KeyError(f"Unsupported timeframe {timeframe}")
        minutes = TIMEFRAME_MAPPING[timeframe]
        end = dt.datetime.utcnow()
        start = end - dt.timedelta(minutes=minutes * lookback)
        mt5_timeframe = self.client.resolve_timeframe(timeframe)
        return self.client.fetch_rates(symbol, mt5_timeframe, start, end)

    def run_once(
        self, balance: float, contract_size: float = 1.0
    ) -> Dict[str, Dict[str, PositionSizingResult]]:
        """Execute one full evaluation cycle for each configured strategy."""

        if not self.client.initialize():
            raise RuntimeError("Failed to initialize MT5 client")
        try:
            results: Dict[str, Dict[str, PositionSizingResult]] = defaultdict(dict)
            for strategy_config in self.config.strategies:
                strategy = StrategyFactory.create(
                    strategy_config.name,
                    strategy_config.symbol,
                    strategy_config.parameters,
                )
                risk = RiskManager(
                    balance=balance,
                    max_risk_per_trade=self.config.risk.max_risk_per_trade,
                    max_position_size=self.config.risk.max_position_size,
                    atr_multiple_stop=self.config.risk.stop_loss_atr_multiple,
                    atr_multiple_target=self.config.risk.take_profit_atr_multiple,
                )

                market_data = {}
                for tf_conf in strategy_config.timeframes:
                    df = self._fetch_timeframe_data(
                        symbol=strategy_config.symbol,
                        timeframe=tf_conf.timeframe,
                        lookback=tf_conf.lookback,
                    )
                    market_data[tf_conf.timeframe] = df

                signal = strategy.generate_signal(market_data)
                if signal.direction is None or signal.confidence < self.config.risk.max_risk_per_trade:
                    self.logger.info("No trade for %s", strategy.symbol)
                    continue

                latest_frame = market_data[next(iter(market_data))]
                entry_price = latest_frame["close"].iloc[-1]
                sizing = risk.position_size(latest_frame, entry_price, signal.direction, contract_size)
                strategy.on_execution(sizing)
                results[strategy.symbol][signal.direction] = sizing
            return results
        finally:
            self.client.shutdown()


def build_pipeline_from_file(path: str | Path) -> TradingPipeline:
    config = load_config(path)
    return TradingPipeline(config)


__all__ = [
    "TradingPipeline",
    "build_pipeline_from_file",
    "StrategyFactory",
]
