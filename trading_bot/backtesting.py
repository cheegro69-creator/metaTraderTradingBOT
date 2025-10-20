"""Backtesting utilities."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd

from .config import Config
from .data import DataClient
from .strategies.base import Signal

LOGGER = logging.getLogger(__name__)


@dataclass
class OptimizationResult:
    params: Dict[str, float]
    score: float


class Backtester:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.data_client = DataClient(config.engine)

    def run(self) -> Dict[str, float]:
        LOGGER.info("Starting backtest")
        data = self.data_client.load_from_csv("data/sample_prices.csv")
        data = self.data_client.resample(data, self.config.engine.timeframe)
        returns = data["close"].pct_change().dropna()

        if returns.empty:
            return {"sharpe": 0.0, "cagr": 0.0, "max_drawdown": 0.0}

        sharpe = np.sqrt(252) * returns.mean() / returns.std(ddof=0)
        cumulative = (1 + returns).cumprod()
        max_drawdown = ((cumulative.cummax() - cumulative) / cumulative.cummax()).max()
        years = len(returns) / (252 * (24 * 12))
        cagr = cumulative.iloc[-1] ** (1 / max(years, 1)) - 1

        return {
            "sharpe": float(sharpe),
            "cagr": float(cagr),
            "max_drawdown": float(max_drawdown),
        }

    def walk_forward(self) -> List[OptimizationResult]:
        LOGGER.info("Running walk-forward optimization")
        data = self.data_client.load_from_csv("data/sample_prices.csv")
        data = self.data_client.resample(data, self.config.engine.timeframe)
        window_size = len(data) // max(self.config.backtest.optimization.walkforward_windows, 1)
        results: List[OptimizationResult] = []
        for idx in range(self.config.backtest.optimization.walkforward_windows):
            window = data.iloc[idx * window_size : (idx + 1) * window_size]
            if window.empty:
                continue
            returns = window["close"].pct_change().dropna()
            sharpe = np.sqrt(252) * returns.mean() / returns.std(ddof=0) if not returns.empty else 0.0
            params = {strategy.name: strategy.params for strategy in self.config.strategies}
            results.append(OptimizationResult(params=params, score=float(sharpe)))
        return results
