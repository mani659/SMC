#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E1 IMPLEMENTATION PROBE — why the product path still sees 0 E completions.

``branch_e_closeout_6m.py`` (re-run after amendment E1A) reports:

* superset (``from_bar = 0``): S7 neckline break **3**, REAL_SIGNALS **3** —
  the knowability anchor works;
* product path: E completions **0**, routes 0.

This probe places the two instants on the SAME H1 timeline so the residual is
attributable to one gate:

* the completion bar of each qualifying (POI x peak pair) row — taken from the
  re-measure's ``e_near_miss.csv`` (the only rows with ``within_eqh`` and
  ``rsi_divergence``; ``REAL_SIGNALS`` equals that count, i.e. each pair fires
  once, on the bar the pair becomes knowable);
* the arm bar of the DAY episode that owns that POI — from ``episodes.csv``
  (``armed_ts`` in UTC) mapped onto the H1 close timeline.

Measurement only: nothing is edited, nothing is decided here.

Usage (from the repo root):

    python 06_RESEARCH/scripts/e1_implement_probe.py
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04_SRC"))
sys.path.insert(0, str(ROOT / "06_RESEARCH" / "scripts"))

from smc.config.timeframe import Timeframe  # noqa: E402
from smc.data.resample import resample_ohlcv  # noqa: E402

from plan_complement_ledger import load_m1  # noqa: E402

DATA_PATH = ROOT / "07_DATA" / "XAUUSD_M1.parquet"
RESULT_DIR = ROOT / "06_RESEARCH" / "results" / "e1_implement"
WARMUP_START = datetime(2025, 5, 1, tzinfo=timezone.utc)
WINDOW_START = datetime(2025, 6, 1, tzinfo=timezone.utc)
WINDOW_END = datetime(2025, 12, 1, tzinfo=timezone.utc)
TRIGGER_E_EXPIRY = 15  # frozen §24 (read-only echo for the arithmetic)


def _close_ts(bar) -> datetime:
    return bar.timestamp + timedelta(minutes=bar.timeframe.minutes)


def _first_index(closes: list[datetime], instant: datetime) -> int:
    for index, close in enumerate(closes):
        if close >= instant:
            return index
    return -1


def main() -> int:
    summary = json.loads((RESULT_DIR / "summary.json").read_text(encoding="utf-8"))
    near_miss = [
        row
        for row in csv.DictReader(
            (RESULT_DIR / "e_near_miss.csv").open(newline="", encoding="utf-8")
        )
        if row["within_eqh"] == "True" and row["rsi_divergence"] == "True"
    ]
    episodes = list(
        csv.DictReader(
            (RESULT_DIR / "episodes.csv").open(newline="", encoding="utf-8")
        )
    )

    m1 = load_m1(DATA_PATH, WARMUP_START, WINDOW_END)
    h1 = resample_ohlcv(m1, Timeframe.H1)
    closes = [_close_ts(bar) for bar in h1]

    print("=" * 78)
    print("E1 IMPLEMENTATION PROBE — completion bar vs POI arm bar (H1)")
    print(f"H1 series: {len(h1)} bars, closes "
          f"{closes[0].isoformat()} .. {closes[-1].isoformat()}")
    print(f"product E completions: {summary['E_FUNNEL']['completions']}")
    print(f"superset S7 break: {summary['SUPERSET']['STAGE_PASS']['S7_neckline_break']} "
          f"real signals: {summary['SUPERSET']['REAL_SIGNALS']}")
    print("=" * 78)

    rows = []
    for row in near_miss:
        poi_id = row["poi_id"]
        completion = int(row["bar"])
        peak2 = int(row["peak2_index"])
        episode = next(
            (e for e in episodes if e["poi_id"] == poi_id and e["tier"] == "DAY"),
            None,
        )
        if episode is None:
            raise SystemExit(f"EPISODE_MISSING: {poi_id}")
        armed = datetime.fromisoformat(episode["armed_ts"])
        arm_index = _first_index(closes, armed)
        if arm_index < 0:
            raise SystemExit(f"ARM_AFTER_TIMELINE: {poi_id} {armed.isoformat()}")
        rows.append(
            {
                "poi_id": poi_id,
                "peak1_index": int(row["peak1_index"]),
                "peak2_index": peak2,
                "knowable_at": peak2
                + Timeframe.n_bar_confirmation(Timeframe.H1),
                "completion_index": completion,
                "completion_close_utc": row["bar_close_utc"],
                "expiry_last_bar": completion + TRIGGER_E_EXPIRY,
                "armed_ts": episode["armed_ts"],
                "arm_index": arm_index,
                "sweep_ts": episode["sweep_ts"],
                "bars_completion_to_arm": arm_index - completion,
                "gate_peak2_before_arm": peak2 < arm_index,
                "gate_window_closed_before_arm": completion
                + TRIGGER_E_EXPIRY
                < arm_index,
            }
        )

    header = (
        "poi_id", "peak1", "peak2", "knowable", "completion", "expiry_last",
        "arm_index", "completion->arm", "peak2<arm", "window_closed_before_arm",
    )
    print(
        f"{header[0]:<12} {header[1]:>6} {header[2]:>6} {header[3]:>9} "
        f"{header[4]:>10} {header[5]:>11} {header[6]:>9} {header[7]:>14} "
        f"{header[8]:>9} {header[9]:>23}"
    )
    for row in rows:
        print(
            f"{row['poi_id']:<12} {row['peak1_index']:>6} {row['peak2_index']:>6} "
            f"{row['knowable_at']:>9} {row['completion_index']:>10} "
            f"{row['expiry_last_bar']:>11} {row['arm_index']:>9} "
            f"{row['bars_completion_to_arm']:>14} "
            f"{str(row['gate_peak2_before_arm']):>9} "
            f"{str(row['gate_window_closed_before_arm']):>23}"
        )
    print()
    for row in rows:
        print(
            f"{row['poi_id']}: completion close {row['completion_close_utc']} "
            f"-> armed {row['armed_ts']} (sweep {row['sweep_ts']}), "
            f"{row['bars_completion_to_arm']} H1 bars later"
        )

    all_before = all(row["gate_peak2_before_arm"] for row in rows)
    all_window_closed = all(row["gate_window_closed_before_arm"] for row in rows)
    print()
    print(f"completions={len(rows)}  peak2_before_arm_all={all_before}  "
          f"e_window_closed_before_arm_all={all_window_closed}")
    print(
        "VERDICT: "
        + (
            "EPISODE_CHRONOLOGY — every E completion lies before the arm bar of "
            "its own POI episode (and E's frozen 15-bar window has closed), so "
            "no product episode exists that could own it."
            if all_before and all_window_closed
            else "MIXED — inspect the rows above."
        )
    )
    (RESULT_DIR / "e1_probe_completion_vs_arm.json").write_text(
        json.dumps(
            {
                "near_miss_rows_used": len(rows),
                "rows": rows,
                "peak2_before_arm_all": all_before,
                "e_window_closed_before_arm_all": all_window_closed,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"artifact: {RESULT_DIR / 'e1_probe_completion_vs_arm.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
