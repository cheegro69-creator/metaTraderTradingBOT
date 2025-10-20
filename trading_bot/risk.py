"""Risk and position sizing utilities."""
from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import RiskSettings
from .indicators import atr

LOGGER = logging.getLogger(__name__)


@dataclass
class PositionSizingResult:
    volume: float
    stop_loss: float
    take_profit: float


class RiskManager:
    def __init__(self, settings: RiskSettings) -> None:
        self.settings = settings

    def position_size(self, symbol: str, data: pd.DataFrame, entry_price: float, direction: int) -> PositionSizingResult:
        if direction not in (1, -1):
            raise ValueError("direction must be 1 (long) or -1 (short)")

        atr_series = atr(data["high"], data["low"], data["close"], self.settings.atr_period)
        latest_atr = float(atr_series.iloc[-1])
        if np.isfinite(latest_atr) and latest_atr > 0:
            stop_distance = latest_atr * self.settings.atr_multiplier
        else:
            LOGGER.warning("ATR unavailable for %s; using fallback stop distance", symbol)
            stop_distance = entry_price * 0.005

        stop_loss = entry_price - direction * stop_distance
        take_profit = entry_price + direction * stop_distance * 2

        pip_value = 0.0001 if "JPY" not in symbol else 0.01
        slippage = self.settings.slippage_pips * pip_value
        risk_per_trade = self.settings.account_equity_risk_pct / 100
        risk_amount = risk_per_trade
        volume = risk_amount / max(stop_distance + slippage, pip_value)
        volume = min(volume, self.settings.max_leverage)

        LOGGER.debug(
            "Position sizing for %s: entry=%s, stop_loss=%s, take_profit=%s, volume=%s",
            symbol,
            entry_price,
            stop_loss,
            take_profit,
            volume,
        )
        return PositionSizingResult(volume=volume, stop_loss=stop_loss, take_profit=take_profit)

    def filter_active_positions(self, current_positions: int) -> bool:
        allowed = current_positions < self.settings.max_positions
        if not allowed:
            LOGGER.info("Max positions reached: %s", self.settings.max_positions)
        return allowed
