#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.factory import build_agents
from src.agents.orchestrator import Orchestrator
from src.core.config import load_settings
from src.core.logging import setup_logging
from src.mt5.mock_client import MockMT5Client
from src.risk.manager import RiskManager
from src.storage.journal import TradeJournal


def main() -> None:
    parser = argparse.ArgumentParser(description="Run TradingIA in simulation mode (mock MT5).")
    parser.add_argument("--config", default="config/settings.yaml", help="Path to config YAML")
    parser.add_argument("--iterations", type=int, default=20, help="Number of cycles to run (0 = infinite)")
    parser.add_argument("--interval", type=float, default=None, help="Seconds between cycles")
    args = parser.parse_args()

    settings = load_settings(args.config)
    setup_logging(settings.app.log_level)

    # Force safe simulation defaults
    settings.trading.enabled = False
    settings.trading.dry_run = True

    client = MockMT5Client(starting_balance=100.0)
    client.connect()

    agents = build_agents(settings)
    if not agents:
        raise SystemExit("No agents configured. Check config/settings.yaml")

    journal = TradeJournal(
        db_path=settings.storage.journal_path,
        csv_path=settings.storage.csv_path,
        write_csv=settings.storage.write_csv,
    )
    risk = RiskManager(risk=settings.risk, trading=settings.trading)
    orch = Orchestrator(settings=settings, client=client, agents=agents, risk=risk, journal=journal)

    interval = args.interval if args.interval is not None else settings.app.loop_interval_seconds
    print(f"Starting simulation with {len(agents)} agent(s). iterations={args.iterations} interval={interval}s")
    print("Agents:", ", ".join(a.name for a in agents))
    print("-" * 60)

    i = 0
    try:
        while True:
            i += 1
            summary = orch.run_once()
            acct = client.account_info()
            print(f"[cycle {i}] equity={acct.equity:.2f} positions={len(client.positions())} signals={len(summary.get('signals', []))}")
            if args.iterations and i >= args.iterations:
                break
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        client.shutdown()
        print("Simulation finished.")


if __name__ == "__main__":
    main()
