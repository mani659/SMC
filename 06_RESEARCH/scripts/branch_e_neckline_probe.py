#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BRANCH E — neckline-break probe for the 6m near-miss rows (measurement only).

The 6m E close-out scan reaches S6 (EQH + zone + RSI divergence) on 66
(bar x POI) rows yet records **0** S7 (first neckline break). This probe
classifies every unique qualifying (POI, peak pair) against the §27
confirmation lag that `detect_swings` imposes (`N_BAR_HTF = 5`: a fractal at
`i` is only knowable at `i + 5`):

* `BREAK_BEFORE_KNOWABLE` — the first body close beyond the neckline happens
  before the second peak is observable, so `evaluate` can never see the
  *first* break (the earlier-break guard already rejects it).
* `NO_BREAK` — no close beyond the neckline exists after the pair is knowable
  (the pattern never completes in the window).
* `BREAK_AFTER_KNOWABLE` — a first break exists at/after `peak2 + N`; the
  product/superset scan should have emitted on that bar, so any row here is a
  contradiction to investigate.

Read-only: no production edit, no artifact overwrite of the close-out run.
Writes `neckline_probe.json` next to the 6m artifacts (gitignored).
"""

from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04_SRC"))
sys.path.insert(0, str(ROOT / "06_RESEARCH" / "scripts"))

from smc.config.timeframe import Timeframe  # noqa: E402
from smc.detection.structural_swing_detector import detect_swings  # noqa: E402
from smc.triggers.trigger_e_rsi_divergence import _invert_candles  # noqa: E402

import menu_trade_funnel as mtf  # noqa: E402
from plan_complement_ledger import load_m1  # noqa: E402

DATA_PATH = ROOT / "07_DATA" / "XAUUSD_M1.parquet"
OUT = ROOT / "06_RESEARCH" / "results" / "branch_e_closeout_6m"
NEAR_MISS = OUT / "e_near_miss.csv"
WARMUP = datetime(2025, 5, 1, tzinfo=timezone.utc)
START = datetime(2025, 6, 1, tzinfo=timezone.utc)
END = datetime(2025, 12, 1, tzinfo=timezone.utc)
N_H1 = Timeframe.n_bar_confirmation(Timeframe.H1)


def main() -> int:
    mtf.install_deterministic_poi_ids()
    if not NEAR_MISS.exists():
        raise SystemExit(f"missing {NEAR_MISS}")
    rows = list(csv.DictReader(NEAR_MISS.open(encoding="utf-8")))
    qualifying = [
        r for r in rows
        if r["within_eqh"] == "True" and r["rsi_divergence"] == "True"
    ]
    print(f"near_miss rows={len(rows)} qualifying(S3..S6)={len(qualifying)}")

    m1 = load_m1(DATA_PATH, WARMUP, END)
    # Same resample call the harness uses (H1 series identity).
    from smc.data.resample import resample_ohlcv
    h1 = resample_ohlcv(m1, Timeframe.H1)
    h1_inv = _invert_candles(h1)

    closes = [c.timestamp for c in h1]
    win_lo = next(i for i, ts in enumerate(closes) if ts >= START)
    win_hi = max(i for i, ts in enumerate(closes) if ts <= END)

    seen = set()
    detail = []
    for row in qualifying:
        key = (row["poi_id"], row["peak1_index"], row["peak2_index"],
               row["zone_direction"])
        if key in seen:
            continue
        seen.add(key)
        p1, p2 = int(row["peak1_index"]), int(row["peak2_index"])
        long_side = row["zone_direction"] == "LONG"
        candles = h1_inv if long_side else h1
        neckline = min(c.low for c in candles[p1 + 1 : p2 + 1])
        knowable = p2 + N_H1
        first_break = None
        # Both spaces are already "bearish shape": the break is a close
        # below the neckline of the space the trigger evaluated (inverted for
        # a bullish POI). No un-mirroring here — the comparison is in-space.
        for i in range(p2 + 1, min(win_hi, len(candles) - 1) + 1):
            if candles[i].close < neckline:
                first_break = i
                break
        if first_break is None:
            klass = "NO_BREAK"
        elif first_break < knowable:
            klass = "BREAK_BEFORE_KNOWABLE"
        else:
            klass = "BREAK_AFTER_KNOWABLE"
        detail.append({
            "poi_id": row["poi_id"],
            "zone_direction": row["zone_direction"],
            "peak1_index": p1,
            "peak2_index": p2,
            "gap_pips": row["gap_pips"],
            "rsi1": row["rsi1"],
            "rsi2": row["rsi2"],
            "neckline": round(float(neckline), 6),
            "knowable_index": knowable,
            "first_break_index": first_break,
            "break_lag_bars": (first_break - p2) if first_break is not None else None,
            "class": klass,
        })

    counts = {}
    for item in detail:
        counts[item["class"]] = counts.get(item["class"], 0) + 1
    lags = [d["break_lag_bars"] for d in detail
            if d["break_lag_bars"] is not None]
    summary = {
        "RUN": "branch_e_neckline_probe",
        "LOGIC_CHANGED": "NO",
        "NEAR_MISS_ROWS": len(rows),
        "QUALIFYING_ROWS": len(qualifying),
        "QUALIFYING_UNIQUE_PAIRS": len(detail),
        "N_H1_CONFIRMATION_LAG": N_H1,
        "CLASS_COUNTS": counts,
        "BREAK_LAG_BARS_MIN": min(lags) if lags else None,
        "BREAK_LAG_BARS_MAX": max(lags) if lags else None,
        "DETAIL": detail[:200],
    }
    path = OUT / "neckline_probe.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    print(json.dumps({k: v for k, v in summary.items() if k != "DETAIL"},
                     indent=2))
    print(f"artifacts: {path}")
    bad = counts.get("BREAK_AFTER_KNOWABLE", 0)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
