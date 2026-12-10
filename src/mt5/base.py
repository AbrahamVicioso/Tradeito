from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from src.core.types import AccountInfo, Candle, OrderRequest, OrderResult, Position, Tick


class MT5Client(ABC):
    """Abstract interface for MT5 operations. Implementations: direct (mt5 package) or bridge."""

    @abstractmethod
    def connect(self) -> None:
        ...

    @abstractmethod
    def shutdown(self) -> None:
        ...

    @abstractmethod
    def account_info(self) -> AccountInfo:
        ...

    @abstractmethod
    def symbol_info_tick(self, symbol: str) -> Tick:
        ...

    @abstractmethod
    def get_candles(self, symbol: str, timeframe: str, count: int) -> List[Candle]:
        ...

    @abstractmethod
    def positions(self, symbol: Optional[str] = None) -> List[Position]:
        ...

    @abstractmethod
    def order_send(self, request: OrderRequest) -> OrderResult:
        ...

    @abstractmethod
    def close_position(self, ticket: int, deviation: int = 20) -> OrderResult:
        ...

    @abstractmethod
    def ensure_symbol(self, symbol: str) -> bool:
        ...
