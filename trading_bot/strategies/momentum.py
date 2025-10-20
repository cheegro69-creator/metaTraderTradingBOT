"""Momentum strategy using MACD and RSI confirmation."""
from __future__ import annotations

from typing import Optional

import pandas as pd

from ..indicators import macd, rsi
from .base import Signal, Strategy


class MomentumStrategy(Strategy):
    def name(self) -> str:
        return "momentum"

    def evaluate(self, data: pd.DataFrame) -> Optional[Signal]:
        params = self.params
        macd_df = macd(data["close"], int(params["fast_ema"]), int(params["slow_ema"]), int(params["signal_ema"]))
        rsi_series = rsi(data["close"], int(params["rsi_period"]))
        macd_hist = macd_df["macd_hist"].iloc[-1]
        rsi_value = rsi_series.iloc[-1]

        direction = 0
        if macd_hist > 0 and rsi_value > params["rsi_threshold"]:
            direction = 1
        elif macd_hist < 0 and rsi_value < (100 - params["rsi_threshold"]):
            direction = -1

        score = float(macd_hist)
        if direction == 0:
            return None
        return Signal(symbol="", score=score, direction=direction, metadata={"rsi": float(rsi_value)})
