#!/usr/bin/env python3
"""MT5 Bridge Server (run this on Windows or Wine Python where MetaTrader5 is installed).

This exposes a tiny JSON-over-TCP interface so the Linux-side orchestrator can control MT5.

Usage (Windows/Wine Python):
    python mt5_bridge_server.py --host 127.0.0.1 --port 8787 --token change-me

Protocol:
    Request:  {"action": "account_info", "token": "...", "payload": {...}}\n
    Response: {"ok": true, "data": {...}}\n
"""
from __future__ import annotations

import argparse
import json
import socketserver
import traceback
from datetime import datetime, timezone
from typing import Any, Dict

try:
    import MetaTrader5 as mt5
except Exception as e:
    raise SystemExit(
        "MetaTrader5 package is required. Install on Windows/Wine Python: pip install MetaTrader5\n"
        f"Import error: {e}"
    )


TOKEN = "change-me"


def _err(msg: str) -> Dict[str, Any]:
    return {"ok": False, "error": msg}


def _ok(data: Any) -> Dict[str, Any]:
    return {"ok": True, "data": data}


def handle_action(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    if action == "ping":
        return _ok({"pong": True})

    if action == "shutdown":
        mt5.shutdown()
        return _ok({"shutdown": True})

    if action == "initialize":
        kwargs = {}
        if payload.get("terminal_path"):
            kwargs["path"] = payload["terminal_path"]
        if not mt5.initialize(**kwargs):
            return _err(str(mt5.last_error()))
        if payload.get("login"):
            ok = mt5.login(login=int(payload["login"]), password=payload.get("password", ""), server=payload.get("server", ""))
            if not ok:
                return _err(str(mt5.last_error()))
        return _ok({"initialized": True})

    if action == "account_info":
        info = mt5.account_info()
        if info is None:
            return _err(str(mt5.last_error()))
        return _ok({
            "login": info.login,
            "server": info.server,
            "balance": float(info.balance),
            "equity": float(info.equity),
            "margin": float(info.margin),
            "margin_free": float(info.margin_free),
            "currency": info.currency,
            "leverage": int(info.leverage),
        })

    if action == "ensure_symbol":
        symbol = payload["symbol"]
        info = mt5.symbol_info(symbol)
        if info is None:
            return _ok({"ok": False})
        if not info.visible:
            mt5.symbol_select(symbol, True)
        return _ok({"ok": True})

    if action == "symbol_info_tick":
        symbol = payload["symbol"]
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            return _err(str(mt5.last_error()))
        return _ok({
            "symbol": symbol,
            "bid": float(tick.bid),
            "ask": float(tick.ask),
            "time": datetime.fromtimestamp(tick.time, tz=timezone.utc).isoformat(),
            "volume": float(getattr(tick, "volume", 0.0)),
        })

    if action == "get_candles":
        symbol = payload["symbol"]
        timeframe = payload["timeframe"]
        count = int(payload.get("count", 100))
        tf_map = {
            "M1": mt5.TIMEFRAME_M1, "M5": mt5.TIMEFRAME_M5, "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30, "H1": mt5.TIMEFRAME_H1, "H4": mt5.TIMEFRAME_H4, "D1": mt5.TIMEFRAME_D1,
        }
        tf = tf_map[timeframe]
        rates = mt5.copy_rates_from_pos(symbol, tf, 0, count)
        if rates is None:
            return _err(str(mt5.last_error()))
        rows = []
        for r in rates:
            rows.append({
                "symbol": symbol,
                "timeframe": timeframe,
                "time": datetime.fromtimestamp(int(r["time"]), tz=timezone.utc).isoformat(),
                "open": float(r["open"]),
                "high": float(r["high"]),
                "low": float(r["low"]),
                "close": float(r["close"]),
                "tick_volume": float(r["tick_volume"]),
                "spread": int(r["spread"]),
            })
        return _ok(rows)

    if action == "positions":
        symbol = payload.get("symbol")
        raw = mt5.positions_get(symbol=symbol) if symbol else mt5.positions_get()
        if raw is None:
            code, msg = mt5.last_error()
            if code == 1:
                return _ok([])
            return _err(str((code, msg)))
        rows = []
        for p in raw:
            side = "BUY" if p.type == mt5.POSITION_TYPE_BUY else "SELL"
            rows.append({
                "ticket": int(p.ticket),
                "symbol": p.symbol,
                "side": side,
                "volume": float(p.volume),
                "price_open": float(p.price_open),
                "sl": float(p.sl),
                "tp": float(p.tp),
                "profit": float(p.profit),
                "time": datetime.fromtimestamp(int(p.time), tz=timezone.utc).isoformat(),
                "magic": int(p.magic),
                "comment": str(p.comment),
            })
        return _ok(rows)

    if action == "order_send":
        symbol = payload["symbol"]
        side = payload["side"]
        volume = float(payload["volume"])
        sl_points = float(payload["sl_points"])
        tp_points = float(payload["tp_points"])
        magic = int(payload.get("magic", 0))
        deviation = int(payload.get("deviation", 20))
        comment = str(payload.get("comment", ""))[:31]

        tick = mt5.symbol_info_tick(symbol)
        sym_info = mt5.symbol_info(symbol)
        if tick is None or sym_info is None:
            return _err(str(mt5.last_error()))
        point = float(sym_info.point)
        if side == "BUY":
            order_type = mt5.ORDER_TYPE_BUY
            price = float(tick.ask)
            sl = price - sl_points * point
            tp = price + tp_points * point
        else:
            order_type = mt5.ORDER_TYPE_SELL
            price = float(tick.bid)
            sl = price + sl_points * point
            tp = price - tp_points * point
        req = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": order_type,
            "price": price,
            "sl": sl,
            "tp": tp,
            "deviation": deviation,
            "magic": magic,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(req)
        if result is None:
            return _ok({"ok": False, "error_code": mt5.last_error()[0], "error": str(mt5.last_error()), "raw": {"request": req}})
        ok = result.retcode == mt5.TRADE_RETCODE_DONE
        return _ok({
            "ok": ok,
            "order_id": int(getattr(result, "order", 0)) or None,
            "deal_id": int(getattr(result, "deal", 0)) or None,
            "price": float(getattr(result, "price", 0.0)) or None,
            "volume": float(getattr(result, "volume", 0.0)) or None,
            "error_code": int(result.retcode),
            "error": None if ok else str(result.comment),
            "raw": {"retcode": int(result.retcode), "comment": str(result.comment)},
        })

    if action == "close_position":
        ticket = int(payload["ticket"])
        deviation = int(payload.get("deviation", 20))
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            return _ok({"ok": False, "error": f"Position {ticket} not found"})
        p = positions[0]
        symbol = p.symbol
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            return _err(str(mt5.last_error()))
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
            "deviation": deviation,
            "magic": int(p.magic),
            "comment": "close by TradingIA",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(req)
        if result is None:
            return _ok({"ok": False, "error": str(mt5.last_error())})
        ok = result.retcode == mt5.TRADE_RETCODE_DONE
        return _ok({
            "ok": ok,
            "order_id": int(getattr(result, "order", 0)) or None,
            "deal_id": int(getattr(result, "deal", 0)) or None,
            "price": float(getattr(result, "price", 0.0)) or None,
            "volume": float(getattr(result, "volume", 0.0)) or None,
            "error_code": int(result.retcode),
            "error": None if ok else str(result.comment),
            "raw": {"retcode": int(result.retcode), "comment": str(result.comment)},
        })

    return _err(f"Unknown action: {action}")


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        line = self.rfile.readline()
        if not line:
            return
        try:
            req = json.loads(line.decode("utf-8").strip())
            if req.get("token") != TOKEN:
                resp = _err("unauthorized")
            else:
                resp = handle_action(req.get("action", ""), req.get("payload") or {})
        except Exception as e:
            resp = _err(f"{e}\n{traceback.format_exc()}")
        self.wfile.write((json.dumps(resp) + "\n").encode("utf-8"))


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True


def main():
    global TOKEN
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--token", default="change-me")
    ap.add_argument("--initialize", action="store_true", help="Initialize MT5 on startup")
    ap.add_argument("--login", type=int, default=0)
    ap.add_argument("--password", default="")
    ap.add_argument("--server", default="")
    ap.add_argument("--terminal-path", default="")
    args = ap.parse_args()

    TOKEN = args.token

    if args.initialize:
        kwargs = {}
        if args.terminal_path:
            kwargs["path"] = args.terminal_path
        if not mt5.initialize(**kwargs):
            raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
        if args.login:
            if not mt5.login(login=args.login, password=args.password, server=args.server):
                raise SystemExit(f"MT5 login failed: {mt5.last_error()}")
        print("MT5 initialized.")

    with Server((args.host, args.port), Handler) as srv:
        print(f"MT5 bridge listening on {args.host}:{args.port}")
        srv.serve_forever()


if __name__ == "__main__":
    main()
