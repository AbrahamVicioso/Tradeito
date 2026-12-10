from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional

from src.core.types import AccountInfo, Candle, OrderRequest, OrderResult, Position, Side, Tick
from src.mt5.base import MT5Client

log = logging.getLogger(__name__)


def _tf_map(mt5, timeframe: str):
    mapping = {
        "M1": mt5.TIMEFRAME_M1,
        "M5": mt5.TIMEFRAME_M5,
        "M15": mt5.TIMEFRAME_M15,
        "M30": mt5.TIMEFRAME_M30,
        "H1": mt5.TIMEFRAME_H1,
        "H4": mt5.TIMEFRAME_H4,
        "D1": mt5.TIMEFRAME_D1,
    }
    if timeframe not in mapping:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    return mapping[timeframe]


class MT5DirectClient(MT5Client):
    """Direct MT5 client using the official MetaTrader5 Python package.

    This works on Windows, or on Linux when running under Wine with a Windows Python
    that has the MetaTrader5 package installed.
    """

    def __init__(self, login: int, password: str, server: str, terminal_path: str = ""):
        self.login = login
        self.password = password
        self.server = server
        self.terminal_path = terminal_path
        self._mt5 = None

    def _import_mt5(self):
        if self._mt5 is None:
            try:
                import MetaTrader5 as mt5  # type: ignore
            except Exception as e:  # pragma: no cover
                raise RuntimeError(
                    "MetaTrader5 package not available. Install it in a Windows/Wine Python environment: "
                    "pip install MetaTrader5"
                ) from e
            self._mt5 = mt5
        return self._mt5

    def connect(self) -> None:
        mt5 = self._import_mt5()
        kwargs = {}
        if self.terminal_path:
            kwargs["path"] = self.terminal_path
        if not mt5.initialize(**kwargs):
            code, msg = mt5.last_error()
            raise RuntimeError(f"MT5 initialize failed ({code}): {msg}")

        # Login only when credentials are explicitly provided.
        # If MT5 terminal is already logged in, we can use the existing session.
        if self.login and int(self.login) > 0:
            authorized = mt5.login(login=int(self.login), password=self.password, server=self.server)
            if not authorized:
                code, msg = mt5.last_error()
                mt5.shutdown()
                raise RuntimeError(f"MT5 login failed ({code}): {msg}")

        info = mt5.account_info()
        if info is None:
            code, msg = mt5.last_error()
            mt5.shutdown()
            raise RuntimeError(
                f"MT5 connected but no account session is available ({code}): {msg}. "
                "Log in in the MT5 terminal or set mt5.login/password/server in config."
            )
        log.info("Connected to MT5 account %s on %s (balance=%.2f)", info.login, info.server, info.balance)

    def shutdown(self) -> None:
        if self._mt5 is not None:
            self._mt5.shutdown()

    def account_info(self) -> AccountInfo:
        mt5 = self._import_mt5()
        info = mt5.account_info()
        if info is None:
            code, msg = mt5.last_error()
            raise RuntimeError(f"account_info failed ({code}): {msg}")
        return AccountInfo(
            login=info.login,
            server=info.server,
            balance=float(info.balance),
            equity=float(info.equity),
            margin=float(info.margin),
            margin_free=float(info.margin_free),
            currency=info.currency,
            leverage=int(info.leverage),
        )

    def ensure_symbol(self, symbol: str) -> bool:
        mt5 = self._import_mt5()
        info = mt5.symbol_info(symbol)
        if info is None:
            return False
        if not info.visible:
            return bool(mt5.symbol_select(symbol, True))
        return True

    def symbol_info_tick(self, symbol: str) -> Tick:
        mt5 = self._import_mt5()
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            code, msg = mt5.last_error()
            raise RuntimeError(f"symbol_info_tick({symbol}) failed ({code}): {msg}")
        ts = datetime.fromtimestamp(tick.time, tz=timezone.utc)
        return Tick(
            symbol=symbol,
            bid=float(tick.bid),
            ask=float(tick.ask),
            time=ts,
            volume=float(getattr(tick, "volume", 0.0)),
        )

    def get_candles(self, symbol: str, timeframe: str, count: int) -> List[Candle]:
        mt5 = self._import_mt5()
        tf = _tf_map(mt5, timeframe)
        rates = mt5.copy_rates_from_pos(symbol, tf, 0, count)
        if rates is None:
            code, msg = mt5.last_error()
            raise RuntimeError(f"copy_rates_from_pos({symbol},{timeframe}) failed ({code}): {msg}")
        candles: List[Candle] = []
        for r in rates:
            candles.append(
                Candle(
                    symbol=symbol,
                    timeframe=timeframe,
                    time=datetime.fromtimestamp(int(r["time"]), tz=timezone.utc),
                    open=float(r["open"]),
                    high=float(r["high"]),
                    low=float(r["low"]),
                    close=float(r["close"]),
                    tick_volume=float(r["tick_volume"]),
                    spread=int(r["spread"]),
                )
            )
        return candles

    def positions(self, symbol: Optional[str] = None) -> List[Position]:
        mt5 = self._import_mt5()
        if symbol:
            raw = mt5.positions_get(symbol=symbol)
        else:
            raw = mt5.positions_get()
        if raw is None:
            # None can mean "no positions" or an error; check last_error
            code, msg = mt5.last_error()
            if code != 1 and msg != "Success":
                raise RuntimeError(f"positions_get failed ({code}): {msg}")
            return []
        out: List[Position] = []
        for p in raw:
            side = Side.BUY if p.type == mt5.POSITION_TYPE_BUY else Side.SELL
            out.append(
                Position(
                    ticket=int(p.ticket),
                    symbol=p.symbol,
                    side=side,
                    volume=float(p.volume),
                    price_open=float(p.price_open),
                    sl=float(p.sl),
                    tp=float(p.tp),
                    profit=float(p.profit),
                    time=datetime.fromtimestamp(int(p.time), tz=timezone.utc),
                    magic=int(p.magic),
                    comment=str(p.comment),
                )
            )
        return out

    def order_send(self, request: OrderRequest) -> OrderResult:
        mt5 = self._import_mt5()
        tick = mt5.symbol_info_tick(request.symbol)
        sym_info = mt5.symbol_info(request.symbol)
        if tick is None or sym_info is None:
            code, msg = mt5.last_error()
            return OrderResult(ok=False, error_code=code, error=f"symbol info unavailable: {msg}")

        point = float(sym_info.point)
        if request.side == Side.BUY:
            order_type = mt5.ORDER_TYPE_BUY
            price = float(tick.ask)
            sl = price - request.sl_points * point
            tp = price + request.tp_points * point
        elif request.side == Side.SELL:
            order_type = mt5.ORDER_TYPE_SELL
            price = float(tick.bid)
            sl = price + request.sl_points * point
            tp = price - request.tp_points * point
        else:
            return OrderResult(ok=False, error="Invalid side for order_send")

        # Respect symbol stops level / freeze level loosely by letting MT5 validate.
        req = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": request.symbol,
            "volume": float(request.volume),
            "type": order_type,
            "price": price,
            "sl": float(sl),
            "tp": float(tp),
            "deviation": int(request.deviation),
            "magic": int(request.magic),
            "comment": request.comment[:31],
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(req)
        if result is None:
            code, msg = mt5.last_error()
            return OrderResult(ok=False, error_code=code, error=msg, raw={"request": req})

        ok = result.retcode == mt5.TRADE_RETCODE_DONE
        return OrderResult(
            ok=ok,
            order_id=int(getattr(result, "order", 0)) or None,
            deal_id=int(getattr(result, "deal", 0)) or None,
            price=float(getattr(result, "price", 0.0)) or None,
            volume=float(getattr(result, "volume", 0.0)) or None,
            error_code=int(getattr(result, "retcode", 0)),
            error=None if ok else str(getattr(result, "comment", "order failed")),
            raw={"retcode": int(result.retcode), "comment": str(result.comment), "request": req},
        )

    def close_position(self, ticket: int, deviation: int = 20) -> OrderResult:
        mt5 = self._import_mt5()
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            return OrderResult(ok=False, error=f"Position {ticket} not found")
        p = positions[0]
        symbol = p.symbol
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            code, msg = mt5.last_error()
            return OrderResult(ok=False, error_code=code, error=msg)

        if p.type == mt5.POSITION_TYPE_BUY:
            order_type = mt5.ORDER_TYPE_SELL
            price = float(tick.bid)
        else:
            order_type = mt5.ORDER_TYPE_BUY
            price = float(tick.ask)

        req = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(p.volume),
            "type": order_type,
            "position": int(ticket),
            "price": price,
            "deviation": int(deviation),
            "magic": int(p.magic),
            "comment": "close by TradingIA",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(req)
        if result is None:
            code, msg = mt5.last_error()
            return OrderResult(ok=False, error_code=code, error=msg, raw={"request": req})
        ok = result.retcode == mt5.TRADE_RETCODE_DONE
        return OrderResult(
            ok=ok,
            order_id=int(getattr(result, "order", 0)) or None,
            deal_id=int(getattr(result, "deal", 0)) or None,
            price=float(getattr(result, "price", 0.0)) or None,
            volume=float(getattr(result, "volume", 0.0)) or None,
            error_code=int(getattr(result, "retcode", 0)),
            error=None if ok else str(getattr(result, "comment", "close failed")),
            raw={"retcode": int(result.retcode), "comment": str(result.comment), "request": req},
        )
