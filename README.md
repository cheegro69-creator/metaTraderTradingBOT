# MetaTrader 5 Trading Bot

A modular, extensible MetaTrader 5 trading bot focused on multi-timeframe momentum strategies, robust risk management, and clean configuration-driven design.

## Features

- YAML-based configuration for account credentials, strategies, data retention, and risk limits.
- Strategy factory with a multi-timeframe momentum implementation blending H1/H4/D1 data.
- Risk management module using ATR-based stop loss/take profit sizing and position sizing caps.
- Extensible pipeline orchestrating data acquisition, signal generation, and order sizing.
- Example configuration and CLI entry point for running the bot via `run_pipeline.py`.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Usage

1. Update `configs/example.yaml` with your MetaTrader account credentials and strategy preferences.
2. Ensure the MetaTrader 5 terminal is running locally with the `MetaTrader5` Python package installed.
3. Execute the bot once using:

```bash
python run_pipeline.py configs/example.yaml --balance 15000 --contract-size 1.0
```

The command prints computed position sizing suggestions for each strategy that issues a trade signal.

## Development

Run the test suite with `pytest`:

```bash
pytest
```

## Disclaimer

This project provides infrastructure for research and experimentation. Thoroughly validate strategies and risk controls before deploying to live markets.
