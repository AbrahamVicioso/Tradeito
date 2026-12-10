from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    FLAT = "FLAT"


class OrderType(str, Enum):
    MARKET = "MARKET"


class SignalAction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    CLOSE = "CLOSE"


@dataclass
class Tick:
    symbol: str
    bid: float
    ask: float
    time: datetime
    volume: float = 0.0

    @property
    def spread(self) -> float:
        return self.ask - self.bid


@dataclass
class Candle:
    symbol: str
    timeframe: str
    time: datetime
    open: float
    high: float
    low: float
    close: float
    tick_volume: float
    spread: int = 0


@dataclass
class AccountInfo:
    login: int
    server: str
    balance: float
    equity: float
    margin: float
    margin_free: float
    currency: str
    leverage: int


@dataclass
class Position:
    ticket: int
    symbol: str
    side: Side
    volume: float
    price_open: float
    sl: float
    tp: float
    profit: float
    time: datetime
    magic: int = 0
    comment: str = ""


@dataclass
class Signal:
    agent: str
    symbol: str
    action: SignalAction
    confidence: float  # 0..1
    sl_points: Optional[float] = None
    tp_points: Optional[float] = None
    volume: Optional[float] = None
    reason: str = ""
    meta: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class OrderRequest:
    symbol: str
    side: Side
    volume: float
    sl_points: float
    tp_points: float
    magic: int
    comment: str = ""
    deviation: int = 20


@dataclass
class OrderResult:
    ok: bool
    order_id: Optional[int] = None
    deal_id: Optional[int] = None
    price: Optional[float] = None
    volume: Optional[float] = None
    error_code: Optional[int] = None
    error: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RiskDecision:
    approved: bool
    reason: str = ""
    adjusted_volume: Optional[float] = None
    adjusted_sl_points: Optional[float] = None
    adjusted_tp_points: Optional[float] = None
