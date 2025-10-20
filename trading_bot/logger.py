"""Logging configuration utilities."""
from __future__ import annotations

import logging
import logging.config
from pathlib import Path
from typing import Any, Dict

import yaml

DEFAULT_CONFIG = {
    "version": 1,
    "formatters": {
        "standard": {"format": "%(asctime)s [%(levelname)s] %(name)s - %(message)s"}
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "level": "INFO",
        }
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}


def setup_logging(config_path: str | None = None) -> None:
    if config_path and Path(config_path).exists():
        with open(config_path, "r", encoding="utf-8") as fh:
            config: Dict[str, Any] = yaml.safe_load(fh)
        logging.config.dictConfig(config)
    else:
        logging.config.dictConfig(DEFAULT_CONFIG)
