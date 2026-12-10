from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Optional

from src.core.config import RiskConfig, TradingConfig
from src.core.types import AccountInfo, OrderRequest, Position, RiskDecision, Side, Signal, SignalAction, Tick

log = logging.getLogger(__name__)


@dataclass
class DailyState:
    day: str
    start_equity: float
    realized_pnl: float = 0.0
    trades_count: int = 0


@dataclass
class RiskManager:
    risk: RiskConfig
    trading: TradingConfig
    daily: Optional[DailyState] = None
    last_trade_time_by_symbol: Dict[str, datetime] = field(default_factory=dict)

    def _today_key(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def ensure_day(self, account: AccountInfo) -> None:
        key = self._today_key()
        if self.daily is None or self.daily.day != key:
            self.daily = DailyState(day=key, start_equity=account.equity)
            log.info("New trading day %s, start_equity=%.2f", key, account.equity)

    def record_trade(self, symbol: str) -> None:
        if self.daily:
            self.daily.trades_count += 1
        self.last_trade_time_by_symbol[symbol] = datetime.now(timezone.utc)

    def record_realized_pnl(self, pnl: float) -> None:
        if self.daily:
            self.daily.realized_pnl += pnl

    def can_trade_now(self, account: AccountInfo, symbol: str, tick: Tick, open_positions: list[Position]) -> tuple[bool, str]:
        self.ensure_day(account)
        assert self.daily is not None

        if account.equity < self.risk.min_equity_usd:
            return False, f"Equity {account.equity:.2f} below min {self.risk.min_equity_usd:.2f}"

        # Daily loss limit (based on equity drop vs start equity)
        dd_pct = ((self.daily.start_equity - account.equity) / max(self.daily.start_equity, 1e-9)) * 100.0
        if dd_pct >= self.risk.max_daily_loss_pct:
            return False, f"Daily loss limit reached ({dd_pct:.2f}% >= {self.risk.max_daily_loss_pct:.2f}%)"

        if self.daily.trades_count >= self.risk.max_daily_trades:
            return False, f"Daily trade limit reached ({self.daily.trades_count} >= {self.risk.max_daily_trades})"

        # Spread guard (points approximation: use price diff / point-like scale not known here; use raw spread threshold in price units via tick size heuristic)
        # We'll treat max_spread_points as "price units * 100000" for FX and "price units" for metals in a simple way; better handled by symbol point in direct client.
        # Conservative: block if spread is absurdly large relative to price.
        spread = tick.spread
        # For XAU ~0.30 spread is 30 cents; allow configured points as cents for metals / pips*1e-5 for FX by heuristic
        max_spread_price = self.risk.max_spread_points * 0.01 if symbol.upper().startswith("XAU") else self.risk.max_spread_points * 0.0001
        if spread > max_spread_price:
            return False, f"Spread too high ({spread:.5f} > {max_spread_price:.5f})"

        # Position limits
        if len(open_positions) >= self.trading.max_open_positions_total:
            return False, f"Max total open positions reached ({len(open_positions)})"
        sym_positions = [p for p in open_positions if p.symbol == symbol]
        if len(sym_positions) >= self.trading.max_open_positions_per_symbol:
            return False, f"Max open positions for {symbol} reached ({len(sym_positions)})"

        # Cooldown
        last = self.last_trade_time_by_symbol.get(symbol)
        if last is not None:
            elapsed = (datetime.now(timezone.utc) - last).total_seconds()
            if elapsed < self.trading.cooldown_seconds_per_symbol:
                return False, f"Cooldown active for {symbol} ({int(self.trading.cooldown_seconds_per_symbol - elapsed)}s left)"

        return True, "ok"

    def assess(self, signal: Signal, account: AccountInfo, tick: Tick, open_positions: list[Position]) -> RiskDecision:
        if signal.action not in (SignalAction.BUY, SignalAction.SELL):
            return RiskDecision(approved=False, reason="Signal is not an entry")

        ok, reason = self.can_trade_now(account, signal.symbol, tick, open_positions)
        if not ok:
            return RiskDecision(approved=False, reason=reason)

        # Determine volume (micro lot). We use configured min lot as base and cap by max_risk_per_trade_pct.
        # Without symbol contract details we stay conservative: use min_lot (or signal.volume capped).
        volume = signal.volume if signal.volume is not None else self.risk.min_lot
        volume = max(self.risk.min_lot, min(volume, self.risk.max_lot))
        # Round to lot_step
        step = self.risk.lot_step
        volume = round(round(volume / step) * step, 2)

        # Simple equity-based cap: do not exceed max_risk_per_trade_pct of equity as notional margin proxy
        # (precise sizing requires contract size; this keeps us safe/micro).
        max_notional = account.equity * (self.risk.max_risk_per_trade_pct / 100.0) * 50  # conservative heuristic
        est_notional = tick.ask * volume
        if est_notional > max_notional and volume > self.risk.min_lot:
            volume = self.risk.min_lot

        sl_points = float(signal.sl_points) if signal.sl_points is not None else self.risk.default_sl_points
        tp_points = float(signal.tp_points) if signal.tp_points is not None else self.risk.default_tp_points
        if sl_points <= 0 or tp_points <= 0:
            return RiskDecision(approved=False, reason="Invalid SL/TP points")

        return RiskDecision(
            approved=True,
            reason="approved",
            adjusted_volume=volume,
            adjusted_sl_points=sl_points,
            adjusted_tp_points=tp_points,
        )

    def build_order(self, signal: Signal, decision: RiskDecision, magic: int, deviation: int) -> OrderRequest:
        side = Side.BUY if signal.action == SignalAction.BUY else Side.SELL
        return OrderRequest(
            symbol=signal.symbol,
            side=side,
            volume=float(decision.adjusted_volume or self.risk.min_lot),
            sl_points=float(decision.adjusted_sl_points or self.risk.default_sl_points),
            tp_points=float(decision.adjusted_tp_points or self.risk.default_tp_points),
            magic=magic,
            comment=f"TA:{signal.agent}"[:31],
            deviation=deviation,
        )
