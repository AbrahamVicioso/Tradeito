from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from src.core.types import AccountInfo, Candle, OrderRequest, OrderResult, Position, Side, Tick
from src.mt5.base import MT5Client


class MockMT5Client(MT5Client):
    """In-memory mock for local development/simulation without MT5."""

    def __init__(self, starting_balance: float = 100.0):
        self.starting_balance = starting_balance
        self._positions: List[Position] = []
        self._next_ticket = 1000
        self._prices: dict[str, float] = {"XAUUSDm": 2350.0, "EURUSDm": 1.0850}

    def connect(self) -> None:
        return None

    def shutdown(self) -> None:
        return None

    def account_info(self) -> AccountInfo:
        profit = sum(p.profit for p in self._positions)
        equity = self.starting_balance + profit
        return AccountInfo(
            login=12345678,
            server="Mock-Exness",
            balance=self.starting_balance,
            equity=equity,
            margin=0.0,
            margin_free=equity,
            currency="USD",
            leverage=100,
        )

    def ensure_symbol(self, symbol: str) -> bool:
        self._prices.setdefault(symbol, 100.0)
        return True

    def _step_price(self, symbol: str) -> float:
        p = self._prices.get(symbol, 100.0)
        # small random walk
        delta = p * random.uniform(-0.0008, 0.0008)
        p = max(0.0001, p + delta)
        self._prices[symbol] = p
        # update open position profits naively
        for pos in self._positions:
            if pos.symbol != symbol:
                continue
            if pos.side == Side.BUY:
                pos.profit = (p - pos.price_open) * 100 * pos.volume
            else:
                pos.profit = (pos.price_open - p) * 100 * pos.volume
        return p

    def symbol_info_tick(self, symbol: str) -> Tick:
        p = self._step_price(symbol)
        spread = p * 0.00005
        return Tick(symbol=symbol, bid=p - spread / 2, ask=p + spread / 2, time=datetime.now(timezone.utc))

    def get_candles(self, symbol: str, timeframe: str, count: int) -> List[Candle]:
        now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        price = self._prices.get(symbol, 100.0)
        candles: List[Candle] = []
        # generate synthetic series ending near current price
        # walk backward
        series = [price]
        for _ in range(count - 1):
            price = max(0.0001, price * (1 + random.uniform(-0.001, 0.001)))
            series.append(price)
        series = list(reversed(series))
        for i, close in enumerate(series):
            open_ = close * (1 + random.uniform(-0.0003, 0.0003))
            high = max(open_, close) * (1 + random.uniform(0, 0.0004))
            low = min(open_, close) * (1 - random.uniform(0, 0.0004))
            candles.append(
                Candle(
                    symbol=symbol,
                    timeframe=timeframe,
                    time=now - timedelta(minutes=(count - i)),
                    open=open_,
                    high=high,
                    low=low,
                    close=close,
                    tick_volume=random.randint(50, 500),
                    spread=5,
                )
            )
        self._prices[symbol] = series[-1]
        return candles

    def positions(self, symbol: Optional[str] = None) -> List[Position]:
        if symbol:
            return [p for p in self._positions if p.symbol == symbol]
        return list(self._positions)

    def order_send(self, request: OrderRequest) -> OrderResult:
        tick = self.symbol_info_tick(request.symbol)
        price = tick.ask if request.side == Side.BUY else tick.bid
        pos = Position(
            ticket=self._next_ticket,
            symbol=request.symbol,
            side=request.side,
            volume=request.volume,
            price_open=price,
            sl=0.0,
            tp=0.0,
            profit=0.0,
            time=datetime.now(timezone.utc),
            magic=request.magic,
            comment=request.comment,
        )
        self._next_ticket += 1
        self._positions.append(pos)
        return OrderResult(ok=True, order_id=pos.ticket, deal_id=pos.ticket, price=price, volume=request.volume, raw={"mock": True})

    def close_position(self, ticket: int, deviation: int = 20) -> OrderResult:
        for i, p in enumerate(self._positions):
            if p.ticket == ticket:
                self._positions.pop(i)
                price = self._prices.get(p.symbol, p.price_open)
                return OrderResult(ok=True, order_id=ticket, deal_id=ticket, price=price, volume=p.volume, raw={"mock": True})
        return OrderResult(ok=False, error=f"Position {ticket} not found")
