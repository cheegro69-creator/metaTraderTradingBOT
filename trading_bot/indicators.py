"""Feature engineering and indicator calculations."""
from __future__ import annotations

import numpy as np
import pandas as pd


def ema(data: pd.Series, period: int, name: str | None = None) -> pd.Series:
    series = data.ewm(span=period, adjust=False).mean()
    series.name = name or f"ema_{period}"
    return series


def rsi(data: pd.Series, period: int, name: str | None = None) -> pd.Series:
    delta = data.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi_series = 100 - (100 / (1 + rs))
    rsi_series = rsi_series.fillna(50)
    rsi_series.name = name or f"rsi_{period}"
    return rsi_series


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    prev_close = close.shift(1)
    ranges = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    )
    return ranges.max(axis=1)


def atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    tr = true_range(high, low, close)
    atr_series = tr.rolling(window=period, min_periods=period).mean().fillna(method="bfill")
    atr_series.name = f"atr_{period}"
    return atr_series


def adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int) -> pd.Series:
    up_move = high.diff()
    down_move = low.shift(1) - low
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    tr = true_range(high, low, close)
    atr_series = tr.rolling(window=period, min_periods=period).mean().replace(0, np.nan)
    plus_di = 100 * pd.Series(plus_dm, index=high.index).rolling(window=period, min_periods=period).sum() / atr_series
    minus_di = 100 * pd.Series(minus_dm, index=high.index).rolling(window=period, min_periods=period).sum() / atr_series
    dx = (plus_di - minus_di).abs() / (plus_di + minus_di)
    adx_series = 100 * dx.rolling(window=period, min_periods=period).mean().fillna(20)
    adx_series.name = f"adx_{period}"
    return adx_series


def macd(close: pd.Series, fast: int, slow: int, signal: int) -> pd.DataFrame:
    fast_ema = ema(close, fast, name=f"ema_fast_{fast}")
    slow_ema = ema(close, slow, name=f"ema_slow_{slow}")
    macd_line = fast_ema - slow_ema
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return pd.DataFrame({
        "macd": macd_line,
        "macd_signal": signal_line,
        "macd_hist": histogram,
    })
