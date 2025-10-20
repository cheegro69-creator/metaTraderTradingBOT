"""Portfolio analytics and performance tracking."""
from __future__ import annotations

import dataclasses
import logging
from typing import Dict, List

import numpy as np
import pandas as pd

LOGGER = logging.getLogger(__name__)


@dataclasses.dataclass
class TradeRecord:
    symbol: str
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp | None
    direction: int
    entry_price: float
    exit_price: float | None
    volume: float
    pnl: float | None


class PortfolioTracker:
    def __init__(self) -> None:
        self.trades: List[TradeRecord] = []
        self.equity_curve: pd.Series | None = None

    def record_trade(self, record: TradeRecord) -> None:
        LOGGER.debug("Recording trade %s", record)
        self.trades.append(record)

    def update_equity(self, timestamp: pd.Timestamp, equity: float) -> None:
        if self.equity_curve is None:
            self.equity_curve = pd.Series([equity], index=[timestamp])
        else:
            self.equity_curve.loc[timestamp] = equity

    def performance_summary(self) -> Dict[str, float]:
        if not self.trades:
            return {"total_trades": 0, "win_rate": 0.0, "avg_return": 0.0, "sharpe": 0.0}
        pnl = np.array([trade.pnl or 0.0 for trade in self.trades])
        wins = pnl[pnl > 0]
        losses = pnl[pnl <= 0]
        avg_return = pnl.mean() if len(pnl) else 0.0
        win_rate = len(wins) / len(pnl)
        sharpe = 0.0
        if self.equity_curve is not None and len(self.equity_curve) > 1:
            returns = self.equity_curve.pct_change().dropna()
            if not returns.empty:
                sharpe = np.sqrt(252) * returns.mean() / returns.std(ddof=0)
        return {
            "total_trades": int(len(pnl)),
            "avg_return": float(avg_return),
            "win_rate": float(win_rate),
            "max_drawdown": float(self._max_drawdown()),
            "sharpe": float(sharpe),
        }

    def _max_drawdown(self) -> float:
        if self.equity_curve is None or len(self.equity_curve) == 0:
            return 0.0
        cumulative = self.equity_curve.cummax()
        drawdowns = (self.equity_curve - cumulative) / cumulative
        return float(drawdowns.min())
