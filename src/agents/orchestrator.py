from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.agents.base import BaseAgent
from src.core.config import Settings
from src.core.types import OrderResult, Position, Signal, SignalAction, Tick
from src.mt5.base import MT5Client
from src.risk.manager import RiskManager
from src.storage.journal import TradeJournal

log = logging.getLogger(__name__)


@dataclass
class Orchestrator:
    settings: Settings
    client: MT5Client
    agents: List[BaseAgent]
    risk: RiskManager
    journal: TradeJournal
    last_signal_by_agent: Dict[str, Signal] = field(default_factory=dict)

    def gather_signals(self, candles_by_symbol: Dict[str, list], ticks: Dict[str, Tick], positions: List[Position]) -> List[Signal]:
        signals: List[Signal] = []
        for agent in self.agents:
            candles = candles_by_symbol.get(agent.symbol, [])
            tick = ticks.get(agent.symbol)
            if tick is None or not candles:
                log.debug("Skipping agent %s: missing market data", agent.name)
                continue
            try:
                signal = agent.evaluate(candles=candles, tick=tick, positions=[p for p in positions if p.symbol == agent.symbol])
            except Exception:
                log.exception("Agent %s evaluation failed", agent.name)
                continue
            signals.append(signal)
            self.last_signal_by_agent[agent.name] = signal
            self.journal.log_signal(signal)
            log.info("Signal %-20s %-8s action=%-4s conf=%.2f reason=%s", agent.name, agent.symbol, signal.action.value, signal.confidence, signal.reason)
        return signals

    def resolve(self, signals: List[Signal]) -> Optional[Signal]:
        """Resolve multiple agent signals into one actionable signal (or None)."""
        actionable = [s for s in signals if s.action in (SignalAction.BUY, SignalAction.SELL)]
        min_conf = self.settings.agents.orchestrator.min_confidence
        actionable = [s for s in actionable if s.confidence >= min_conf]
        if not actionable:
            return None

        mode = self.settings.agents.orchestrator.consensus_mode

        # Group by symbol+action
        buys = [s for s in actionable if s.action == SignalAction.BUY]
        sells = [s for s in actionable if s.action == SignalAction.SELL]

        if mode == "unanimous":
            # All actionable signals must agree and be same symbol
            if buys and not sells and len(buys) == len(actionable):
                return max(buys, key=lambda s: s.confidence)
            if sells and not buys and len(sells) == len(actionable):
                return max(sells, key=lambda s: s.confidence)
            return None

        if mode == "majority":
            if len(buys) > len(sells):
                return max(buys, key=lambda s: s.confidence)
            if len(sells) > len(buys):
                return max(sells, key=lambda s: s.confidence)
            return None

        # risk_veto (default): if there is conflict, do not trade; else take highest confidence
        if buys and sells:
            log.info("Conflicting signals (buys=%d sells=%d) -> HOLD", len(buys), len(sells))
            return None
        pool = buys or sells
        return max(pool, key=lambda s: s.confidence)

    def execute_signal(self, signal: Signal, tick: Tick, positions: List[Position]) -> Optional[OrderResult]:
        account = self.client.account_info()
        decision = self.risk.assess(signal, account=account, tick=tick, open_positions=positions)
        self.journal.log_risk_decision(signal, decision)

        if not decision.approved:
            log.warning("Risk veto for %s %s: %s", signal.symbol, signal.action.value, decision.reason)
            return None

        order = self.risk.build_order(signal, decision, magic=self.settings.mt5.magic, deviation=self.settings.mt5.deviation)

        if self.settings.trading.dry_run or not self.settings.trading.enabled:
            log.info(
                "[DRY-RUN] Would send order: %s %s vol=%.2f sl_pts=%.1f tp_pts=%.1f (%s)",
                order.side.value, order.symbol, order.volume, order.sl_points, order.tp_points, signal.reason,
            )
            result = OrderResult(ok=True, error="dry_run", raw={"dry_run": True, "order": order.__dict__})
            self.journal.log_order(signal, order, result)
            # Record for cooldown/risk accounting even in dry-run so behavior matches live.
            self.risk.record_trade(signal.symbol)
            return result

        log.info("Sending order: %s %s vol=%.2f sl_pts=%.1f tp_pts=%.1f", order.side.value, order.symbol, order.volume, order.sl_points, order.tp_points)
        result = self.client.order_send(order)
        self.journal.log_order(signal, order, result)
        if result.ok:
            self.risk.record_trade(signal.symbol)
            log.info("Order filled: id=%s price=%s", result.order_id, result.price)
        else:
            log.error("Order failed: %s (code=%s)", result.error, result.error_code)
        return result

    def run_once(self) -> Dict[str, object]:
        """Run one evaluation/execution cycle across configured symbols."""
        summary: Dict[str, object] = {"signals": [], "executed": None}

        # Gather market data
        symbols = list({a.symbol for a in self.agents})
        candles_by_symbol: Dict[str, list] = {}
        ticks: Dict[str, Tick] = {}
        for symbol in symbols:
            try:
                self.client.ensure_symbol(symbol)
                ticks[symbol] = self.client.symbol_info_tick(symbol)
                candles_by_symbol[symbol] = self.client.get_candles(symbol, self.settings.trading.timeframe, 100)
            except Exception:
                log.exception("Failed to fetch market data for %s", symbol)

        try:
            positions = self.client.positions()
        except Exception:
            log.exception("Failed to fetch positions")
            positions = []

        signals = self.gather_signals(candles_by_symbol, ticks, positions)
        summary["signals"] = [s.__dict__ for s in signals]

        chosen = self.resolve(signals)
        if chosen is None:
            log.debug("No actionable consensus signal this cycle")
            return summary

        tick = ticks.get(chosen.symbol)
        if tick is None:
            return summary

        # Ensure no duplicate position direction on same symbol (micro mode)
        sym_positions = [p for p in positions if p.symbol == chosen.symbol]
        if sym_positions:
            log.info("Skipping execution: %s already has open position(s)", chosen.symbol)
            return summary

        result = self.execute_signal(chosen, tick, positions)
        summary["executed"] = result.__dict__ if result else None
        return summary
