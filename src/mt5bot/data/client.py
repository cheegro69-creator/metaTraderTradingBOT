"""Utilities for connecting to the MetaTrader5 terminal and fetching data."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd

try:  # pragma: no cover - dependency may not be available during tests
    import MetaTrader5 as mt5
except Exception:  # pragma: no cover
    mt5 = None  # type: ignore


@dataclass
class MT5Credentials:
    login: Optional[int] = None
    password: Optional[str] = None
    server: Optional[str] = None


class MT5Client:
    """Wrapper around the MetaTrader5 API that adds validation and caching."""

    def __init__(self, credentials: MT5Credentials, cache_dir: Optional[Path] = None) -> None:
        self._credentials = credentials
        self._cache_dir = cache_dir
        if cache_dir:
            cache_dir.mkdir(parents=True, exist_ok=True)

    def initialize(self) -> bool:
        """Initialize a connection to the running MetaTrader 5 terminal."""

        if mt5 is None:
            raise RuntimeError(
                "MetaTrader5 package is not available. Install `MetaTrader5` and "
                "ensure the terminal is running."
            )

        if not mt5.initialize():
            return False
        creds = self._credentials
        if creds.login and creds.password:
            authorized = mt5.login(creds.login, password=creds.password, server=creds.server)
            if not authorized:
                return False
        return True

    def shutdown(self) -> None:
        if mt5:
            mt5.shutdown()

    def resolve_timeframe(self, timeframe: str) -> int:
        """Return the MetaTrader5 timeframe constant for a timeframe name."""

        if mt5 is None:
            raise RuntimeError("MetaTrader5 package not available")
        attr = getattr(mt5, f"TIMEFRAME_{timeframe}", None)
        if attr is None:
            raise KeyError(f"Unsupported timeframe '{timeframe}'")
        return attr

    def fetch_rates(
        self,
        symbol: str,
        timeframe: int,
        start: dt.datetime,
        end: dt.datetime,
        fields: Iterable[str] = ("open", "high", "low", "close", "tick_volume"),
    ) -> pd.DataFrame:
        """Fetch price data from MT5 and return as a DataFrame."""

        if mt5 is None:
            raise RuntimeError("MetaTrader5 package not available")

        rates = mt5.copy_rates_range(symbol, timeframe, start, end)
        if rates is None:
            raise RuntimeError(f"Failed to fetch rates for {symbol} on timeframe {timeframe}")
        df = pd.DataFrame(rates)
        if df.empty:
            raise RuntimeError("Received empty data from MetaTrader5")
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
        columns = ["time", *fields]
        return df[columns]


__all__ = ["MT5Client", "MT5Credentials"]
