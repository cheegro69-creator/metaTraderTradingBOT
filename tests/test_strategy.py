import pandas as pd

from mt5bot.strategies.multi_timeframe_momentum import MultiTimeframeMomentumStrategy


def make_frame(price: float) -> pd.DataFrame:
    data = {
        "open": [price - 0.01] * 200,
        "high": [price + 0.02] * 200,
        "low": [price - 0.02] * 200,
        "close": [price + i * 0.0005 for i in range(200)],
    }
    return pd.DataFrame(data)


def test_strategy_generates_signal() -> None:
    strategy = MultiTimeframeMomentumStrategy("EURUSD")
    frames = {tf: make_frame(1.2 + idx * 0.01) for idx, tf in enumerate(strategy.required_timeframes())}
    signal = strategy.generate_signal(frames)
    assert signal.direction in {"long", "short", None}
