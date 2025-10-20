from pathlib import Path

import pytest

from mt5bot.config import BotConfig, load_config


def test_load_config(tmp_path: Path) -> None:
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        """
strategies:
  - name: multi_timeframe_momentum
    symbol: EURUSD
    timeframes:
      - timeframe: H1
        lookback: 100
risk:
  max_risk_per_trade: 0.02
        """
    )

    config = load_config(config_path)
    assert isinstance(config, BotConfig)
    assert config.strategies[0].name == "multi_timeframe_momentum"
    assert config.strategies[0].timeframes[0].timeframe == "H1"
    assert config.risk.max_risk_per_trade == 0.02


if __name__ == "__main__":
    pytest.main([__file__])
