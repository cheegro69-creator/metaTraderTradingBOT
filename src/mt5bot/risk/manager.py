"""Risk management utilities."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class PositionSizingResult:
    volume: float
    stop_loss: float
    take_profit: float


class RiskManager:
    """Position sizing and trade validation utilities."""

    def __init__(
        self,
        balance: float,
        max_risk_per_trade: float,
        max_position_size: Optional[float] = None,
        atr_multiple_stop: float = 1.5,
        atr_multiple_target: float = 2.5,
    ) -> None:
        if balance <= 0:
            raise ValueError("Balance must be positive")
        self.balance = balance
        self.max_risk_per_trade = max_risk_per_trade
        self.max_position_size = max_position_size
        self.atr_multiple_stop = atr_multiple_stop
        self.atr_multiple_target = atr_multiple_target

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        high_low = df["high"] - df["low"]
        high_close = np.abs(df["high"].shift(1) - df["close"])
        low_close = np.abs(df["low"].shift(1) - df["close"])
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        return tr.rolling(period).mean()

    def position_size(
        self,
        df: pd.DataFrame,
        entry_price: float,
        direction: str,
        contract_size: float = 1.0,
    ) -> PositionSizingResult:
        """Calculate position size based on ATR and risk settings."""

        if direction not in {"long", "short"}:
            raise ValueError("direction must be 'long' or 'short'")
        atr = self.calculate_atr(df).iloc[-1]
        if pd.isna(atr) or atr <= 0:
            raise ValueError("ATR calculation failed")

        risk_amount = self.balance * self.max_risk_per_trade
        stop_distance = atr * self.atr_multiple_stop
        volume = risk_amount / (stop_distance * contract_size)
        if self.max_position_size is not None:
            volume = min(volume, self.max_position_size)

        if direction == "long":
            stop_loss = entry_price - stop_distance
            take_profit = entry_price + atr * self.atr_multiple_target
        else:
            stop_loss = entry_price + stop_distance
            take_profit = entry_price - atr * self.atr_multiple_target

        return PositionSizingResult(volume=volume, stop_loss=stop_loss, take_profit=take_profit)


__all__ = ["RiskManager", "PositionSizingResult"]
