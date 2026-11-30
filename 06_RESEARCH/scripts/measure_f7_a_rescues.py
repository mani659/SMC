"""Measure F7 rescue fate of the 6 known session-blocked Branch A routes.

Loads the 6 routes from 06_RESEARCH/results/branch_a_closeout_6m/routes.csv.
For each route, feeds the real historical M5 bars starting from the confirmation instant
through session open (00:00 UTC) and beyond (up to 40 bars = ~3.3 hours into session)
into BacktestRunner and PipelineAdapter.

Measures:
1. Candidate state across the 20:00-24:00 off-hours gap (held in _menu_pending).
2. Wakeup at session open (00:00 UTC): resubmission to runner.
3. Order placement fate: placed vs expired vs hard-blocked.
4. If placed: fill fate under M2 fill model (filled vs unfilled).
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from smc.backtest.clock import BarClock
from smc.backtest.orders import PendingOrderBook
from smc.backtest.pipeline_adapter import PipelineAdapter
from smc.backtest.positions import PositionStore
from smc.backtest.runner import BacktestRunner, CandidateEntry, RunnerConfig
from smc.config.timeframe import Timeframe
from smc.core.candle import Candle
from smc.core.enums import Direction
from smc.execution.session_filter import Session
from smc.orchestration.engine import PipelineEngine
from smc.orchestration.product_menu_mtf import (
    MENU_EXPIRY_BARS,
    ProductMenuEngine,
)
from smc.risk.risk_engine import RiskEngine
from smc.triggers.base_trigger import Trigger, TriggerContext, TriggerSignal
from smc.triggers.trigger_router import TriggerRouter

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "07_DATA" / "XAUUSD_M1.parquet"
ROUTES_PATH = ROOT / "06_RESEARCH" / "results" / "branch_a_closeout_6m" / "routes.csv"
ALLOWED_SESSIONS = (Session.ASIA, Session.LONDON, Session.NEW_YORK)


class DummyTrigger(Trigger):
    type = None
    def evaluate(self, context: TriggerContext) -> TriggerSignal | None:
        return None


def get_menu() -> ProductMenuEngine:
    engine = ProductMenuEngine(symbol="TEST")
    engine._router = TriggerRouter(triggers=[DummyTrigger()])
    return engine


def resample_m5(df_m1: pd.DataFrame) -> list[Candle]:
    df = df_m1.set_index("timestamp").sort_index()
    agg = df.resample("5min").agg({
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
    }).dropna()
    candles = []
    for ts, row in agg.iterrows():
        candles.append(Candle(
            timestamp=ts.to_pydatetime(),
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
            timeframe=Timeframe.M5,
        ))
    return candles


def run_measurement():
    print("Loading M1 parquet data...")
    df_raw = pd.read_parquet(DATA_PATH)
    if df_raw["timestamp"].dt.tz is None:
        df_raw["timestamp"] = df_raw["timestamp"].dt.tz_localize(timezone.utc)
    else:
        df_raw["timestamp"] = df_raw["timestamp"].dt.tz_convert(timezone.utc)

    # Read 6 session blocked routes
    with open(ROUTES_PATH, encoding="utf-8") as f:
        routes = [row for row in csv.DictReader(f) if row["block_reason"] == "session"]

    print(f"Loaded {len(routes)} session-blocked routes from routes.csv.\n")
    results = []

    for r in routes:
        poi_id = r["poi_id"]
        route_id = r["route_id"]
        tier = r["tier"]
        det_tf_str = r["detection_tf"]
        det_tf = Timeframe[det_tf_str.upper()]
        direction = Direction.LONG if r["direction"].lower() == "long" else Direction.SHORT
        entry_price = float(r["entry_price"])
        sl_price = float(r["sl_price"])
        tp_price = float(r["tp_price"])
        t_sweep = datetime.fromisoformat(r["t_sweep"])
        t_confirm = datetime.fromisoformat(r["t_confirm_utc"])

        # Determine detection bars to calculate accurate window_end_ts
        # Window end is sweep + 20 detection bars
        # From M1 data, resample to det_tf to find the exact 20th detection bar after sweep
        slice_det = df_raw[(df_raw["timestamp"] >= t_sweep - timedelta(hours=24)) &
                           (df_raw["timestamp"] <= t_sweep + timedelta(days=15))]
        df_det = slice_det.set_index("timestamp").resample(f"{det_tf.minutes}min").agg({"close": "last"}).dropna()
        sweep_idx = df_det.index.get_indexer([t_sweep], method="nearest")[0]
        end_idx = sweep_idx + MENU_EXPIRY_BARS
        if end_idx < len(df_det):
            window_end = df_det.index[end_idx].to_pydatetime()
        else:
            window_end = t_sweep + timedelta(minutes=det_tf.minutes * MENU_EXPIRY_BARS)

        print(f"--- Route {route_id} ({poi_id}, {tier}, {direction.value}) ---")
        print(f"  Confirm: {t_confirm.isoformat()} | Sweep: {t_sweep.isoformat()} | Window end: {window_end.isoformat()}")

        # Extract M5 bars from confirmation instant for 2 days forward
        t_start = t_confirm
        t_end = t_confirm + timedelta(days=2)
        m1_slice = df_raw[(df_raw["timestamp"] >= t_start) & (df_raw["timestamp"] <= t_end)]
        m5_candles = resample_m5(m1_slice)

        if not m5_candles:
            print("  ERROR: No candles found in range.")
            continue

        # Set up runner and adapter
        runner = BacktestRunner(
            risk_engine=RiskEngine(),
            order_book=PendingOrderBook(),
            position_store=PositionStore(),
            config=RunnerConfig(
                allowed_sessions=ALLOWED_SESSIONS,
                timeframe=Timeframe.M5,
                spread_price=0.0,
            ),
        )
        menu = get_menu()
        adapter = PipelineAdapter(
            PipelineEngine(),
            timeframe=Timeframe.M5,
            menu_confirmation=menu,
        )
        adapter.attach(runner)

        # Build candidate
        stamp = {
            "armed_ts": r["t_arm"],
            "tier": tier,
            "detection_tf": det_tf_str,
            "sweep_ts": t_sweep.isoformat(),
            "window_end_ts": window_end.isoformat(),
        }
        cand = CandidateEntry(
            direction=direction,
            entry_price=entry_price,
            sl_price=sl_price,
            tp_price=tp_price,
            score=10.0,
            poi_id=poi_id,
            route_id=route_id,
            zone_low=min(entry_price, sl_price) - 2.0,
            zone_high=max(entry_price, sl_price) + 2.0,
            signal_data_json=json.dumps({"product_menu": stamp}),
        )

        # Queue candidate at confirmation instant
        adapter.queue_menu_candidate(cand)
        is_pending_initial = (poi_id in adapter._menu_claimed_pois)

        # Step through bars
        placed_order = None
        placed_at = None
        fill_record = None
        clock = BarClock()

        for bar_idx, bar in enumerate(m5_candles):
            now = bar.timestamp
            clock.advance(now)
            # Step runner and adapter
            runner.on_bar(bar, bar_idx, clock)

            # Check if placed
            if not placed_order and runner.orders.active():
                placed_order = runner.orders.active()[0]
                placed_at = now
                print(f"  PLACED at {now.isoformat()} (ticket={placed_order.ticket}, entry={placed_order.entry_price})")

            # Check if filled
            if runner.positions.open_positions():
                fill_record = runner.positions.open_positions()[0]
                print(f"  FILLED at {now.isoformat()} (ticket={fill_record.ticket}, fill_price={fill_record.entry_price})")
                break

            # Stop after 200 bars (~16 hours)
            if bar_idx > 200:
                break

        res = {
            "route_id": route_id,
            "poi_id": poi_id,
            "tier": tier,
            "direction": direction.value,
            "t_confirm": t_confirm.isoformat(),
            "window_end": window_end.isoformat(),
            "placed": placed_order is not None,
            "placed_at": placed_at.isoformat() if placed_at else None,
            "filled": fill_record is not None,
            "fill_at": fill_record.entry_at.isoformat() if fill_record else None,
            "counters": adapter.menu_counters(),
        }
        results.append(res)
        print(f"  Result: Placed={res['placed']}, Filled={res['filled']}, Counters={res['counters']}\n")

    out_file = ROOT / "06_RESEARCH" / "results" / "f7_a_rescues_measurement.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Saved results to {out_file}")


if __name__ == "__main__":
    run_measurement()
