#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E2 DESIGN PROBE — is a pre-arm E pattern still valid inside the episode window?

E1's probe proved that every product-path E completion at bar 1478 lies 20-200
H1 bars BEFORE the arm bar of the D1 POI that geometrically contains the pair.
E2's design question is whether any rule short of reverting E1 (or going
product-OFF) could let that pattern reach a product completion. Two numbers
decide it, and neither was measured before:

* the MENU anchor actually used on the product path — ``ProductMenuEngine.
  _route_for`` passes ``from_bar = first confirmation bar closing at/after the
  SWEEP close``, not the POI arm bar, so the sweep bar is the real floor;
* whether the neckline break is STILL live (H1 close below the neckline) at the
  sweep bar and anywhere inside the DAY window (sweep + ``MENU_EXPIRY_BARS``
  = 20 D1 bars) — the precondition of any "pattern survives to the episode"
  option.

Read-only: loads the same M1 parquet, resamples H1/D1, prints and writes
``06_RESEARCH/results/e2_design/e2_episode_chronology_probe.json``. Nothing is
edited, nothing is decided here.

Usage (from the repo root):

    python 06_RESEARCH/scripts/e2_episode_chronology_probe.py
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
E1_DIR = ROOT / "06_RESEARCH" / "results" / "e1_implement"
OUT_DIR = ROOT / "06_RESEARCH" / "results" / "e2_design"
WARMUP_START = datetime(2025, 5, 1, tzinfo=timezone.utc)
WINDOW_END = datetime(2025, 12, 1, tzinfo=timezone.utc)
MENU_EXPIRY_BARS = 20  # product_menu_mtf.MENU_EXPIRY_BARS (frozen echo)
TRIGGER_E_EXPIRY = 15  # frozen §24 (read-only echo)


def _close_ts(bar) -> datetime:
    return bar.timestamp + timedelta(minutes=bar.timeframe.minutes)


def _first_at_or_after(stamps: list[datetime], instant: datetime) -> int:
    for index, stamp in enumerate(stamps):
        if stamp >= instant:
            return index
    return -1


def main() -> int:
    near_miss = [
        row
        for row in csv.DictReader(
            (E1_DIR / "e_near_miss.csv").open(newline="", encoding="utf-8")
        )
        if row["within_eqh"] == "True" and row["rsi_divergence"] == "True"
    ]
    episodes = [
        row
        for row in csv.DictReader(
            (E1_DIR / "episodes.csv").open(newline="", encoding="utf-8")
        )
        if row["tier"] == "DAY"
    ]

    m1 = load_m1(DATA_PATH, WARMUP_START, WINDOW_END)
    h1 = resample_ohlcv(m1, Timeframe.H1)
    d1 = resample_ohlcv(m1, Timeframe.D1)
    h1_closes = [_close_ts(b) for b in h1]
    d1_closes = [_close_ts(b) for b in d1]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for near in near_miss:
        poi_id = near["poi_id"]
        episode = next((e for e in episodes if e["poi_id"] == poi_id), None)
        if episode is None:
            raise SystemExit(f"EPISODE_MISSING: {poi_id}")
        neckline = min(
            float(b.low)
            for b in h1[int(near["peak1_index"]) + 1 : int(near["peak2_index"]) + 1]
        )
        sweep_ts = datetime.fromisoformat(episode["sweep_ts"])
        sweep_close_ts = datetime.fromisoformat(episode["sweep_close_ts"])
        armed_ts = datetime.fromisoformat(episode["armed_ts"])
        arm_index = _first_at_or_after(h1_closes, armed_ts)
        # Product anchor: ProductMenuEngine._route_for passes
        # ``from_bar = first H1 close at/after the SWEEP CLOSE``.
        sweep_index = _first_at_or_after(h1_closes, sweep_close_ts)
        d1_index = next(
            (i for i, bar in enumerate(d1) if bar.timestamp == sweep_ts), -1
        )
        # The DAY window: sweep detection bar + MENU_EXPIRY_BARS D1 bars.
        window_end_ts = (
            _close_ts(d1[d1_index + MENU_EXPIRY_BARS])
            if 0 <= d1_index and d1_index + MENU_EXPIRY_BARS < len(d1)
            else None
        )
        window_last_index = (
            _first_at_or_after(h1_closes, window_end_ts) if window_end_ts else -1
        )

        def close_at(index: int) -> float | None:
            return float(h1[index].close) if 0 <= index < len(h1) else None

        in_window = h1[sweep_index : window_last_index + 1]
        below = [b for b in in_window if float(b.close) < neckline]
        min_close = min((float(b.close) for b in in_window), default=None)
        earliest_below = (
            _close_ts(below[0]).isoformat() if below else None
        )
        rows.append(
            {
                "poi_id": poi_id,
                "peak1_index": int(near["peak1_index"]),
                "peak2_index": int(near["peak2_index"]),
                "neckline": round(neckline, 3),
                "completion_index": int(near["bar"]),
                "completion_close": round(close_at(int(near["bar"])), 3),
                "completion_below_neckline": close_at(int(near["bar"])) < neckline,
                "arm_index": arm_index,
                "arm_close": round(close_at(arm_index), 3),
                "arm_below_neckline": close_at(arm_index) < neckline,
                "sweep_ts": episode["sweep_ts"],
                "sweep_close_ts": episode["sweep_close_ts"],
                "sweep_index_menu_anchor": sweep_index,
                "d1_sweep_index": d1_index,
                "sweep_close_price": round(close_at(sweep_index), 3),
                "sweep_below_neckline": close_at(sweep_index) < neckline,
                "bars_peak2_to_sweep_anchor": sweep_index - int(near["peak2_index"]),
                "window_end_ts": window_end_ts.isoformat() if window_end_ts else None,
                "window_end_index": window_last_index,
                "window_h1_bars": len(in_window),
                "window_min_close": round(min_close, 3) if min_close else None,
                "window_bars_below_neckline": len(below),
                "window_earliest_below_ts": earliest_below,
                "window_ever_below_neckline": bool(below),
                "e_expiry_last_bar": int(near["bar"]) + TRIGGER_E_EXPIRY,
                "e_expiry_before_sweep": int(near["bar"]) + TRIGGER_E_EXPIRY
                < sweep_index,
            }
        )

    print("=" * 84)
    print("E2 DESIGN PROBE — E pattern validity across the episode chronology")
    print(f"H1 {len(h1)} bars, D1 {len(d1)} bars; neckline = min low between peaks")
    print("=" * 84)
    header = (
        "poi_id", "neckline", "compl", "compl<necl", "arm", "arm<necl",
        "sweep_ix", "sweep<necl", "win_bars", "win_below", "min_close",
    )
    print(
        f"{header[0]:<12} {header[1]:>9} {header[2]:>6} {header[3]:>10} "
        f"{header[4]:>5} {header[5]:>9} {header[6]:>8} {header[7]:>10} "
        f"{header[8]:>8} {header[9]:>9} {header[10]:>9}"
    )
    for row in rows:
        print(
            f"{row['poi_id']:<12} {row['neckline']:>9} {row['completion_index']:>6} "
            f"{str(row['completion_below_neckline']):>10} {row['arm_index']:>5} "
            f"{str(row['arm_below_neckline']):>9} "
            f"{row['sweep_index_menu_anchor']:>8} "
            f"{str(row['sweep_below_neckline']):>10} {row['window_h1_bars']:>8} "
            f"{row['window_bars_below_neckline']:>9} {row['window_min_close']:>9}"
        )
    print()
    for row in rows:
        print(
            f"{row['poi_id']}: completion bar {row['completion_index']} close "
            f"{row['completion_close']} vs neckline {row['neckline']}; "
            f"menu anchor (sweep) bar {row['sweep_index_menu_anchor']} close "
            f"{row['sweep_close_price']}; window ends {row['window_end_ts']} "
            f"({row['window_h1_bars']} H1 bars, "
            f"{row['window_bars_below_neckline']} closes below neckline)"
        )
    print()
    any_survives = any(
        row["sweep_below_neckline"] or row["window_ever_below_neckline"]
        for row in rows
    )
    all_expired = all(row["e_expiry_before_sweep"] for row in rows)
    print(f"pattern_still_broken_at_sweep_or_in_window={any_survives}  "
          f"e_window_closed_before_sweep_all={all_expired}")
    print(
        "VERDICT: "
        + (
            "CARRY-FORWARD POSSIBLE — at least one episode sees a close below "
            "the neckline at/inside its window; a 'pattern survives to the "
            "episode' rule could complete. Inspect the rows."
            if any_survives
            else "CARRY-FORWARD INADMISSIBLE — the neckline is never broken "
            "again at or after the sweep that opens any episode: every "
            "'still valid at arm' variant fires 0 in this window."
        )
    )
    # NOTE: the POI zone bodies are NOT exported by the E close-out harness
    # (episodes.csv carries no zone columns), and a fresh one-batch D1
    # detection does not reproduce the product POIs (different ids, 0 passed),
    # so C3 is left as an explicit open question instead of an invented
    # number. What IS exported bounds it: the E zone-band gate requires the
    # second peak (3333.815) inside ``[bottom - 0.5*ATR, top + 0.5*ATR]`` with
    # ATR = 0.31 / 0.03693 ~= 8.39 -> band ~4.2, so ``bottom <= 3338.0`` and
    # ``top >= 3329.6``.
    out = OUT_DIR / "e2_episode_chronology_probe.json"
    out.write_text(
        json.dumps(
            {
                "neckline_rule": "min(low) between peak1 and peak2 (H1)",
                "menu_anchor": "first H1 close at/after sweep close (from_bar)",
                "menu_expiry_bars_d1": MENU_EXPIRY_BARS,
                "rows": rows,
                "pattern_survives_to_episode": any_survives,
                "e_window_closed_before_sweep_all": all_expired,
                "poi_zone_bodies_exported": False,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"artifact: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
