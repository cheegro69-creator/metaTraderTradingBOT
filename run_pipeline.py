"""Command line entry point for running the MetaTrader 5 bot."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from mt5bot.pipeline import TradingPipeline, build_pipeline_from_file


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="Path to YAML configuration file")
    parser.add_argument("--balance", type=float, default=10000.0, help="Account balance for risk sizing")
    parser.add_argument("--contract-size", type=float, default=1.0, help="Contract size per lot")
    parser.add_argument("--log-level", default="INFO", help="Logging level")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))
    pipeline = build_pipeline_from_file(args.config)
    results = pipeline.run_once(balance=args.balance, contract_size=args.contract_size)
    print(json.dumps(results, default=lambda x: x.__dict__, indent=2))


if __name__ == "__main__":
    main()
