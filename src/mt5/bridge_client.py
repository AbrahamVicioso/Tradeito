from __future__ import annotations

import json
import socket
from typing import Any, Dict, List, Optional

from src.core.types import AccountInfo, Candle, OrderRequest, OrderResult, Position, Side, Tick
from src.mt5.base import MT5Client


class MT5BridgeClient(MT5Client):
    """Client that talks to a small MT5 bridge server running on Windows/Wine side.

    The bridge is responsible for calling the official MetaTrader5 package and returning JSON.
    This allows the orchestrator to run on Linux natively.
    """

    def __init__(self, host: str, port: int, token: str, timeout: float = 10.0):
        self.host = host
        self.port = port
        self.token = token
        self.timeout = timeout

    def _request(self, action: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        msg = {"action": action, "token": self.token, "payload": payload or {}}
        data = (json.dumps(msg) + "\n").encode("utf-8")
        with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
            sock.sendall(data)
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = sock.recv(65536)
                if not chunk:
                    break
                buf += chunk
        if not buf:
            raise RuntimeError("Empty response from MT5 bridge")
        resp = json.loads(buf.decode("utf-8").strip())
        if not resp.get("ok"):
            raise RuntimeError(f"Bridge error ({action}): {resp.get('error')}")
        return resp["data"]

    def connect(self) -> None:
        self._request("ping")

    def shutdown(self) -> None:
        return None

    def account_info(self) -> AccountInfo:
        d = self._request("account_info")
        return AccountInfo(**d)

    def symbol_info_tick(self, symbol: str) -> Tick:
        d = self._request("symbol_info_tick", {"symbol": symbol})
        # Expect ISO time
        from datetime import datetime
        d["time"] = datetime.fromisoformat(d["time"])
        return Tick(**d)

    def get_candles(self, symbol: str, timeframe: str, count: int) -> List[Candle]:
        rows = self._request("get_candles", {"symbol": symbol, "timeframe": timeframe, "count": count})
        from datetime import datetime
        out = []
        for d in rows:
            d["time"] = datetime.fromisoformat(d["time"])
            out.append(Candle(**d))
        return out

    def positions(self, symbol: Optional[str] = None) -> List[Position]:
        rows = self._request("positions", {"symbol": symbol})
        from datetime import datetime
        out = []
        for d in rows:
            d["time"] = datetime.fromisoformat(d["time"])
            d["side"] = Side(d["side"])
            out.append(Position(**d))
        return out

    def order_send(self, request: OrderRequest) -> OrderResult:
        d = self._request("order_send", {
            "symbol": request.symbol,
            "side": request.side.value,
            "volume": request.volume,
            "sl_points": request.sl_points,
            "tp_points": request.tp_points,
            "magic": request.magic,
            "comment": request.comment,
            "deviation": request.deviation,
        })
        return OrderResult(**d)

    def close_position(self, ticket: int, deviation: int = 20) -> OrderResult:
        d = self._request("close_position", {"ticket": ticket, "deviation": deviation})
        return OrderResult(**d)

    def ensure_symbol(self, symbol: str) -> bool:
        d = self._request("ensure_symbol", {"symbol": symbol})
        return bool(d["ok"])
