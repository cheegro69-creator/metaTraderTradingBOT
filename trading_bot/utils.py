"""Utility helpers."""
from __future__ import annotations

import importlib
from typing import Any


def load_strategy_class(path: str) -> type:
    module_name, class_name = path.rsplit(".", 1)
    module = importlib.import_module(module_name)
    return getattr(module, class_name)


def softmax(weights: list[float]) -> list[float]:
    import math

    max_w = max(weights)
    exp = [math.exp(w - max_w) for w in weights]
    total = sum(exp)
    return [w / total for w in exp]
