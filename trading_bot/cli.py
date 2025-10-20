"""Command line interface for the trading bot."""
from __future__ import annotations

import argparse
import logging

from .backtesting import Backtester
from .config import load_config
from .engine import TradingEngine
from .logger import setup_logging

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="MetaTrader 5 trading bot")
    parser.add_argument("mode", choices=["trade", "backtest"], help="Execution mode")
    parser.add_argument("--config", default="config/default.yaml", help="Path to configuration file")
    parser.add_argument("--log-config", default=None, help="Optional logging config path")
    return parser


def run_cli(args: list[str] | None = None) -> None:
    parser = build_parser()
    parsed = parser.parse_args(args=args)
    setup_logging(parsed.log_config)
    config = load_config(parsed.config)

    if parsed.mode == "trade":
        engine = TradingEngine(config)
        engine.initialize()
        try:
            engine.run_cycle()
        finally:
            engine.shutdown()
    else:
        backtester = Backtester(config)
        results = backtester.run()
        LOGGER.info("Backtest results: %s", results)


def main() -> None:
    run_cli()


if __name__ == "__main__":
    main()
