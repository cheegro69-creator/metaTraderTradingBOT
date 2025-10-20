# MetaTrader Trading Bot

An advanced, fully modular MetaTrader 5 trading bot that combines multiple strategies, robust risk management, and analytics in a single package. The architecture is designed for experimentation, walk-forward optimization, and live trading orchestration.

## Features

- **Modular strategies**: Momentum, mean reversion, and volatility breakout strategies with weighted blending.
- **Signal blending**: Softmax-weighted ensemble that adapts to relative confidence of each strategy.
- **Risk management**: ATR-based position sizing, leverage limits, slippage controls, and position caps.
- **Execution layer**: MT5 order integration with offline simulation fallback.
- **Portfolio analytics**: Trade journaling, equity curve tracking, and key performance metrics.
- **Backtesting**: Quick-return metrics with optional walk-forward analysis.
- **Configuration-driven**: YAML configuration for symbols, timeframes, strategies, and risk settings.
- **Logging**: Centralized logging with optional YAML override.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

### Trading cycle

```bash
python main.py trade --config config/default.yaml
```

This initializes MetaTrader 5 (if available), loads data, generates signals, sizes positions, and dispatches orders. When MT5 is not available, execution is simulated and orders are logged for review.

### Backtesting

```bash
python main.py backtest --config config/default.yaml
```

This runs a lightweight backtest using the configured strategies and reports Sharpe, CAGR, and drawdown metrics. Extend `trading_bot/backtesting.py` to integrate full-featured walk-forward and parameter optimization workflows.

## Configuration

`config/default.yaml` provides a rich set of defaults covering engine, risk, strategies, and backtesting parameters. Adjust symbol lists, weights, or indicator settings to tailor the bot to your portfolio.

## Testing

```bash
pytest
```

## Project Structure

- `trading_bot/` - Core package modules (config, data, strategies, engine, risk, execution, analytics, CLI).
- `config/` - YAML configurations.
- `data/` - Sample CSV data for offline development and testing.
- `tests/` - Automated tests validating strategy assembly.

## Extending

1. Add new strategies by creating modules under `trading_bot/strategies/` that subclass `Strategy`.
2. Register new strategies in `StrategyFactory.STRATEGY_MAP` or reference via dotted path in the YAML.
3. Enhance `TradingEngine._process_symbol` to wire live MT5 data streams and broker integrations.
4. Implement advanced analytics or machine learning models by extending the portfolio tracker and feature engineering modules.

## Disclaimer

This repository provides a research framework. Thoroughly test and validate before using in production trading environments.
