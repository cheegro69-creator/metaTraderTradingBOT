import pandas as pd

from mt5bot.risk.manager import RiskManager


def test_position_size_basic() -> None:
    data = pd.DataFrame(
        {
            "high": [1.2, 1.21, 1.22, 1.25, 1.26, 1.28, 1.27, 1.29, 1.3, 1.31, 1.32, 1.33, 1.34, 1.35, 1.36],
            "low": [1.19, 1.2, 1.2, 1.22, 1.23, 1.24, 1.25, 1.26, 1.27, 1.28, 1.29, 1.3, 1.31, 1.32, 1.33],
            "close": [1.195, 1.205, 1.215, 1.235, 1.245, 1.265, 1.26, 1.28, 1.29, 1.3, 1.31, 1.32, 1.33, 1.34, 1.35],
        }
    )
    manager = RiskManager(balance=10000, max_risk_per_trade=0.01)
    result = manager.position_size(data, entry_price=1.35, direction="long", contract_size=100000)
    assert result.volume > 0
    assert result.stop_loss < 1.35
    assert result.take_profit > 1.35
