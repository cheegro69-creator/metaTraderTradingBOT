"""Momentum strategy combining multiple timeframes and volatility filters."""
from __future__ import annotations

from typing import Dict, Iterable, Optional

import pandas as pd

from .base import Signal, Strategy


class MultiTimeframeMomentumStrategy(Strategy):
    """Momentum strategy using exponential moving averages and ATR filter."""

    def __init__(self, symbol: str, parameters: Optional[Dict[str, float]] = None) -> None:
        super().__init__(symbol, parameters)
        self.fast_period = int(self.parameters.get("fast_period", 21))
        self.slow_period = int(self.parameters.get("slow_period", 55))
        self.atr_period = int(self.parameters.get("atr_period", 14))
        self.min_confidence = float(self.parameters.get("min_confidence", 0.55))

    def required_timeframes(self) -> Iterable[str]:
        return ("H1", "H4", "D1")

    def _ema(self, series: pd.Series, span: int) -> pd.Series:
        return series.ewm(span=span, adjust=False).mean()

    def _atr(self, df: pd.DataFrame) -> pd.Series:
        high_low = df["high"] - df["low"]
        high_close = (df["high"] - df["close"].shift(1)).abs()
        low_close = (df["low"] - df["close"].shift(1)).abs()
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return tr.rolling(self.atr_period).mean()

    def generate_signal(self, data: Dict[str, pd.DataFrame]) -> Signal:
        frames = {}
        for tf in self.required_timeframes():
            if tf not in data:
                raise ValueError(f"Missing timeframe data for {tf}")
            frames[tf] = data[tf].copy()
            frames[tf]["ema_fast"] = self._ema(frames[tf]["close"], self.fast_period)
            frames[tf]["ema_slow"] = self._ema(frames[tf]["close"], self.slow_period)
            frames[tf]["atr"] = self._atr(frames[tf])

        latest = {tf: df.iloc[-1] for tf, df in frames.items()}

        bullish = sum(float(row["ema_fast"] > row["ema_slow"]) for row in latest.values())
        bearish = sum(float(row["ema_fast"] < row["ema_slow"]) for row in latest.values())
        volatility_ok = all(row["atr"] > 0 for row in latest.values())

        if not volatility_ok:
            return Signal(direction=None, confidence=0.0)

        if bullish == len(latest):
            confidence = min(0.99, 0.5 + bullish / 10.0)
            if confidence >= self.min_confidence:
                return Signal(direction="long", confidence=confidence)
        if bearish == len(latest):
            confidence = min(0.99, 0.5 + bearish / 10.0)
            if confidence >= self.min_confidence:
                return Signal(direction="short", confidence=confidence)
        return Signal(direction=None, confidence=0.0)

    def on_execution(self, sizing) -> None:  # pragma: no cover - placeholder for integration
        pass


__all__ = ["MultiTimeframeMomentumStrategy"]
