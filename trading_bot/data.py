"""Data acquisition and management."""
from __future__ import annotations

import datetime as dt
import logging
import pathlib
from dataclasses import dataclass
from typing import Iterable, Optional

import numpy as np
import pandas as pd

try:
    import MetaTrader5 as mt5
except Exception:  # pragma: no cover - allows docs/tests without MT5
    mt5 = None  # type: ignore

from .config import EngineSettings

LOGGER = logging.getLogger(__name__)


@dataclass
class PriceCache:
    path: pathlib.Path

    def load(self, symbol: str) -> Optional[pd.DataFrame]:
        file_path = self.path / f"{symbol}.parquet"
        if not file_path.exists():
            return None
        LOGGER.debug("Loading cached prices for %s", symbol)
        return pd.read_parquet(file_path)

    def store(self, symbol: str, data: pd.DataFrame) -> None:
        self.path.mkdir(parents=True, exist_ok=True)
        file_path = self.path / f"{symbol}.parquet"
        LOGGER.debug("Storing cached prices for %s", symbol)
        data.to_parquet(file_path)


class DataClient:
    """Retrieves OHLC data from MetaTrader 5 with optional caching."""

    def __init__(self, engine_settings: EngineSettings, cache_dir: str | pathlib.Path = "./.cache/data") -> None:
        self.engine_settings = engine_settings
        self.cache = PriceCache(pathlib.Path(cache_dir)) if engine_settings.cache_data else None

    def initialize(self, login: int, password: str, server: str, path: str | None = None) -> None:
        if mt5 is None:
            LOGGER.warning("MetaTrader5 package unavailable; running in offline mode")
            return
        if not mt5.initialize(path=path, login=login, password=password, server=server):
            raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")
        LOGGER.info("MetaTrader5 initialized for server %s", server)

    def shutdown(self) -> None:
        if mt5 is not None:
            mt5.shutdown()

    def get_rates(self, symbol: str, start: dt.datetime | None = None, end: dt.datetime | None = None) -> pd.DataFrame:
        cached = self.cache.load(symbol) if self.cache else None
        if cached is not None:
            LOGGER.debug("Using cached data for %s", symbol)
            return cached

        if mt5 is None:
            raise RuntimeError("MetaTrader5 package not available; cannot fetch live data")

        timeframe = getattr(mt5, f"TIMEFRAME_{self.engine_settings.timeframe}")
        LOGGER.info("Fetching %s data for %s", self.engine_settings.timeframe, symbol)
        rates = mt5.copy_rates_range(symbol, timeframe, start, end)
        if rates is None:
            raise RuntimeError(f"Failed to fetch rates for {symbol}: {mt5.last_error()}")

        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
        df.set_index("time", inplace=True)
        if self.cache:
            self.cache.store(symbol, df)
        return df

    def load_from_csv(self, path: str | pathlib.Path) -> pd.DataFrame:
        LOGGER.info("Loading data from CSV %s", path)
        df = pd.read_csv(path)
        df["time"] = pd.to_datetime(df["time"], utc=True)
        return df.set_index("time")

    @staticmethod
    def resample(data: pd.DataFrame, timeframe: str) -> pd.DataFrame:
        mapping = {
            "M1": "1min",
            "M5": "5min",
            "M15": "15min",
            "M30": "30min",
            "H1": "1H",
            "H4": "4H",
            "D1": "1D",
        }
        rule = mapping.get(timeframe)
        if rule is None:
            raise ValueError(f"Unsupported timeframe: {timeframe}")
        LOGGER.debug("Resampling data to %s", timeframe)
        ohlc_dict = {"open": "first", "high": "max", "low": "min", "close": "last", "tick_volume": "sum"}
        return data.resample(rule).agg(ohlc_dict).dropna(how="any")

    @staticmethod
    def trim(data: pd.DataFrame, max_rows: int) -> pd.DataFrame:
        if len(data) <= max_rows:
            return data
        LOGGER.debug("Trimming data from %s to %s rows", len(data), max_rows)
        return data.iloc[-max_rows:]

    @staticmethod
    def combine_features(base: pd.DataFrame, features: Iterable[pd.Series]) -> pd.DataFrame:
        df = base.copy()
        for feature in features:
            df[feature.name] = feature
        return df.dropna()

    @staticmethod
    def normalize_returns(prices: pd.Series, window: int = 20) -> pd.Series:
        returns = prices.pct_change().fillna(0.0)
        rolling_std = returns.rolling(window=window).std().replace(0, np.nan)
        return (returns / rolling_std).fillna(0.0)
