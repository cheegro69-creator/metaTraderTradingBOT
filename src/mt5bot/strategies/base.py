"""Strategy interfaces and utilities."""
from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Dict, Iterable, Optional

import pandas as pd

from ..risk.manager import PositionSizingResult


@dataclass
class Signal:
    direction: Optional[str]
    confidence: float = 0.0
    meta: Optional[Dict[str, float]] = None


class Strategy(abc.ABC):
    symbol: str

    def __init__(self, symbol: str, parameters: Optional[Dict[str, float]] = None) -> None:
        self.symbol = symbol
        self.parameters = parameters or {}

    @abc.abstractmethod
    def required_timeframes(self) -> Iterable[str]:
        """Return MT5 timeframe names required by the strategy."""

    @abc.abstractmethod
    def generate_signal(self, data: Dict[str, pd.DataFrame]) -> Signal:
        """Produce a trading signal from the provided market data."""

    @abc.abstractmethod
    def on_execution(self, sizing: PositionSizingResult) -> None:
        """Hook called when an order is sent."""


__all__ = ["Strategy", "Signal"]
