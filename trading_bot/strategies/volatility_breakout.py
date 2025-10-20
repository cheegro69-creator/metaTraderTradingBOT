"""Volatility breakout strategy based on ATR channels."""
from __future__ import annotations

from typing import Optional

import pandas as pd

from ..indicators import atr
from .base import Signal, Strategy


class VolatilityBreakoutStrategy(Strategy):
    def name(self) -> str:
        return "volatility_breakout"

    def evaluate(self, data: pd.DataFrame) -> Optional[Signal]:
        params = self.params
        atr_series = atr(data["high"], data["low"], data["close"], int(params["atr_period"]))
        atr_value = float(atr_series.iloc[-1])
        lookback = int(params["lookback"])
        high = float(data["high"].rolling(lookback).max().iloc[-1])
        low = float(data["low"].rolling(lookback).min().iloc[-1])
        close = float(data["close"].iloc[-1])

        upper_channel = high + atr_value * params["atr_multiplier"]
        lower_channel = low - atr_value * params["atr_multiplier"]

        direction = 0
        if close > upper_channel:
            direction = 1
        elif close < lower_channel:
            direction = -1

        if direction == 0:
            return None
        score = (close - (upper_channel if direction == 1 else lower_channel)) / atr_value
        return Signal(
            symbol="",
            score=float(score),
            direction=direction,
            metadata={"atr": atr_value, "upper": upper_channel, "lower": lower_channel},
        )
