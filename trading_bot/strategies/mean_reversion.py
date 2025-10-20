"""Mean reversion strategy using z-score and ADX filter."""
from __future__ import annotations

from typing import Optional

import pandas as pd

from ..indicators import adx
from .base import Signal, Strategy


class MeanReversionStrategy(Strategy):
    def name(self) -> str:
        return "mean_reversion"

    def evaluate(self, data: pd.DataFrame) -> Optional[Signal]:
        params = self.params
        lookback = int(params["lookback"])
        close = data["close"]
        rolling_mean = close.rolling(lookback).mean()
        rolling_std = close.rolling(lookback).std().replace(0, 1e-6)
        z_score = (close - rolling_mean) / rolling_std
        adx_series = adx(data["high"], data["low"], close, int(params["adx_period"]))

        latest_z = float(z_score.iloc[-1])
        latest_adx = float(adx_series.iloc[-1])

        direction = 0
        if latest_adx < 25:
            if latest_z > params["entry_z"]:
                direction = -1
            elif latest_z < -params["entry_z"]:
                direction = 1

        if direction == 0 or abs(latest_z) < params["exit_z"]:
            return None

        return Signal(
            symbol="",
            score=float(-abs(latest_z)),
            direction=direction,
            metadata={"z_score": latest_z, "adx": latest_adx},
        )
