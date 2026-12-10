from __future__ import annotations

import csv
import json
import sqlite3
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from src.core.types import OrderRequest, OrderResult, RiskDecision, Signal


def _json_default(obj: Any) -> Any:
    if is_dataclass(obj):
        return asdict(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    if hasattr(obj, "value"):
        return obj.value
    return str(obj)


class TradeJournal:
    def __init__(self, db_path: str, csv_path: Optional[str] = None, write_csv: bool = True):
        self.db_path = Path(db_path)
        self.csv_path = Path(csv_path) if csv_path else None
        self.write_csv = write_csv and self.csv_path is not None
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        if self.csv_path:
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._conn() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    agent TEXT,
                    symbol TEXT,
                    payload TEXT NOT NULL
                )
                """
            )
            con.execute("CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts)")
            con.execute("CREATE INDEX IF NOT EXISTS idx_events_kind ON events(kind)")

    def _insert(self, kind: str, payload: dict, agent: str = "", symbol: str = "") -> None:
        row = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "kind": kind,
            "agent": agent,
            "symbol": symbol,
            "payload": json.dumps(payload, default=_json_default, ensure_ascii=False),
        }
        with self._conn() as con:
            con.execute(
                "INSERT INTO events(ts, kind, agent, symbol, payload) VALUES (:ts, :kind, :agent, :symbol, :payload)",
                row,
            )

        if self.write_csv and self.csv_path:
            file_exists = self.csv_path.exists()
            with self.csv_path.open("a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["ts", "kind", "agent", "symbol", "payload"])
                if not file_exists:
                    w.writeheader()
                w.writerow(row)

    def log_signal(self, signal: Signal) -> None:
        self._insert("signal", asdict(signal), agent=signal.agent, symbol=signal.symbol)

    def log_risk_decision(self, signal: Signal, decision: RiskDecision) -> None:
        self._insert(
            "risk_decision",
            {"signal": asdict(signal), "decision": asdict(decision)},
            agent=signal.agent,
            symbol=signal.symbol,
        )

    def log_order(self, signal: Signal, order: OrderRequest, result: OrderResult) -> None:
        self._insert(
            "order",
            {"signal": asdict(signal), "order": asdict(order), "result": asdict(result)},
            agent=signal.agent,
            symbol=signal.symbol,
        )

    def log_event(self, kind: str, payload: dict, agent: str = "", symbol: str = "") -> None:
        self._insert(kind, payload, agent=agent, symbol=symbol)
