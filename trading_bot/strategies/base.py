"""Strategy abstraction."""
from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Dict, Optional

import pandas as pd


@dataclass
class Signal:
    symbol: str
    score: float
    direction: int  # 1 long, -1 short, 0 flat
    metadata: Dict[str, float]


class Strategy(abc.ABC):
    def __init__(self, params: Dict[str, float]) -> None:
        self.params = params

    @abc.abstractmethod
    def evaluate(self, data: pd.DataFrame) -> Optional[Signal]:
        """Return trading signal."""

    @abc.abstractmethod
    def name(self) -> str:
        """Human readable strategy name."""
