"""Order execution layer."""
from __future__ import annotations

import dataclasses
import logging
from typing import Dict, Optional

try:
    import MetaTrader5 as mt5
except Exception:  # pragma: no cover - tests run without MT5
    mt5 = None  # type: ignore

LOGGER = logging.getLogger(__name__)


@dataclasses.dataclass
class OrderRequest:
    symbol: str
    action: str
    volume: float
    price: float
    stop_loss: float
    take_profit: float
    comment: str = ""


class ExecutionClient:
    def __init__(self, timezone: str) -> None:
        self.timezone = timezone

    def send_order(self, request: OrderRequest) -> Dict[str, Optional[float]]:
        LOGGER.info(
            "Executing order: %s %s volume=%s price=%s", request.action, request.symbol, request.volume, request.price
        )
        if mt5 is None:
            LOGGER.warning("MetaTrader5 unavailable; simulating order execution")
            return {
                "symbol": request.symbol,
                "volume": request.volume,
                "price": request.price,
                "ticket": None,
            }

        order_type = mt5.ORDER_TYPE_BUY if request.action == "buy" else mt5.ORDER_TYPE_SELL
        result = mt5.order_send(
            request={
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": request.symbol,
                "volume": request.volume,
                "type": order_type,
                "price": request.price,
                "sl": request.stop_loss,
                "tp": request.take_profit,
                "comment": request.comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
        )
        if result is None or result.retcode != mt5.RES_OK:
            raise RuntimeError(f"Order failed: {mt5.last_error()}")
        return {"symbol": request.symbol, "ticket": result.order, "price": result.price, "volume": result.volume}

    def close_position(self, ticket: int, symbol: str, volume: float) -> bool:
        if mt5 is None:
            LOGGER.warning("MetaTrader5 unavailable; simulating close order")
            return True
        position = mt5.positions_get(ticket=ticket)
        if not position:
            LOGGER.error("No position found for ticket %s", ticket)
            return False
        order_type = mt5.ORDER_TYPE_SELL if position[0].type == mt5.POSITION_TYPE_BUY else mt5.ORDER_TYPE_BUY
        result = mt5.order_send(
            request={
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": volume,
                "type": order_type,
                "position": ticket,
                "price": mt5.symbol_info_tick(symbol).ask,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
        )
        return result is not None and result.retcode == mt5.RES_OK
