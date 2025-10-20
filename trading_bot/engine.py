"""Trading engine orchestrating strategies, risk management, and execution."""
from __future__ import annotations

import logging
from typing import Dict, List

import pandas as pd

from .config import Config, StrategyConfig
from .data import DataClient
from .execution import ExecutionClient, OrderRequest
from .portfolio import PortfolioTracker, TradeRecord
from .risk import RiskManager
from .strategies.base import Signal, Strategy
from .utils import load_strategy_class, softmax

LOGGER = logging.getLogger(__name__)


class StrategyFactory:
    """Factory that instantiates strategy classes based on config name."""

    STRATEGY_MAP: Dict[str, str] = {
        "momentum": "trading_bot.strategies.momentum.MomentumStrategy",
        "mean_reversion": "trading_bot.strategies.mean_reversion.MeanReversionStrategy",
        "volatility_breakout": "trading_bot.strategies.volatility_breakout.VolatilityBreakoutStrategy",
    }

    @classmethod
    def build(cls, config: StrategyConfig) -> Strategy:
        path = cls.STRATEGY_MAP.get(config.name, config.name)
        strategy_cls = load_strategy_class(path)
        return strategy_cls(config.params)


class SignalBlender:
    def __init__(self, strategy_configs: List[StrategyConfig]) -> None:
        weights = [config.weight for config in strategy_configs]
        self.normalized_weights = softmax(weights)

    def blend(self, symbol: str, signals: List[Signal]) -> Signal | None:
        if not signals:
            return None
        score = 0.0
        metadata: Dict[str, float] = {}
        direction_votes = 0.0
        for weight, signal in zip(self.normalized_weights, signals):
            score += weight * signal.score
            direction_votes += weight * signal.direction
            for key, value in signal.metadata.items():
                metadata[f"{signal.direction}_{key}"] = value
        direction = 0
        if direction_votes > 0.1:
            direction = 1
        elif direction_votes < -0.1:
            direction = -1
        if direction == 0:
            return None
        return Signal(symbol=symbol, score=score, direction=direction, metadata=metadata)


class TradingEngine:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.data_client = DataClient(config.engine)
        self.execution_client = ExecutionClient(config.meta_trader.timezone)
        self.risk_manager = RiskManager(config.risk)
        self.portfolio = PortfolioTracker()
        self.strategies = [StrategyFactory.build(strategy_config) for strategy_config in config.strategies]
        self.signal_blender = SignalBlender(config.strategies)

    def initialize(self) -> None:
        LOGGER.info("Initializing trading engine")
        self.data_client.initialize(
            login=self.config.meta_trader.login,
            password=self.config.meta_trader.password,
            server=self.config.meta_trader.server,
            path=self.config.meta_trader.path,
        )

    def shutdown(self) -> None:
        LOGGER.info("Shutting down trading engine")
        self.data_client.shutdown()

    def run_cycle(self) -> None:
        LOGGER.info("Running trading cycle for %s symbols", len(self.config.engine.symbols))
        for symbol in self.config.engine.symbols:
            try:
                self._process_symbol(symbol)
            except Exception as exc:  # pragma: no cover - log unexpected issues
                LOGGER.exception("Failed processing symbol %s: %s", symbol, exc)
        self._log_performance()

    def _process_symbol(self, symbol: str) -> None:
        data = self.data_client.load_from_csv("data/sample_prices.csv")
        data = self.data_client.resample(data, self.config.engine.timeframe)
        data = self.data_client.trim(data, self.config.engine.max_bars)
        signals: List[Signal] = []
        for strategy in self.strategies:
            signal = strategy.evaluate(data)
            if signal:
                signal.symbol = symbol
                signals.append(signal)
        blended = self.signal_blender.blend(symbol, signals)
        if not blended:
            LOGGER.info("No actionable signal for %s", symbol)
            return
        latest_price = float(data["close"].iloc[-1])
        position = self.risk_manager.position_size(symbol, data, latest_price, blended.direction)
        order = OrderRequest(
            symbol=symbol,
            action="buy" if blended.direction == 1 else "sell",
            volume=position.volume,
            price=latest_price,
            stop_loss=position.stop_loss,
            take_profit=position.take_profit,
            comment=f"score={blended.score:.4f}",
        )
        result = self.execution_client.send_order(order)
        self.portfolio.record_trade(
            TradeRecord(
                symbol=symbol,
                entry_time=pd.Timestamp.utcnow(),
                exit_time=None,
                direction=blended.direction,
                entry_price=latest_price,
                exit_price=None,
                volume=position.volume,
                pnl=None,
            )
        )
        LOGGER.info("Order result: %s", result)

    def _log_performance(self) -> None:
        summary = self.portfolio.performance_summary()
        LOGGER.info("Performance summary: %s", summary)

    def backtest(self) -> Dict[str, float]:
        LOGGER.info("Running backtest between %s and %s", self.config.backtest.start, self.config.backtest.end)
        data = self.data_client.load_from_csv("data/sample_prices.csv")
        data = self.data_client.resample(data, self.config.engine.timeframe)
        data = self.data_client.trim(data, self.config.engine.max_bars)
        equity = self.config.backtest.initial_balance
        self.portfolio.update_equity(pd.Timestamp(self.config.backtest.start), equity)

        for idx in range(self.config.engine.warmup_bars, len(data)):
            window = data.iloc[: idx + 1]
            signals: List[Signal] = []
            for strategy in self.strategies:
                signal = strategy.evaluate(window)
                if signal:
                    signal.symbol = self.config.engine.symbols[0]
                    signals.append(signal)
            blended = self.signal_blender.blend(self.config.engine.symbols[0], signals)
            if not blended:
                continue
            price = float(window["close"].iloc[-1])
            direction = blended.direction
            pnl = direction * (price - float(window["close"].iloc[-2]))
            equity += pnl
            self.portfolio.update_equity(window.index[-1], equity)

        return self.portfolio.performance_summary()
