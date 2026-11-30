#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BRANCH E CLOSE-OUT — 6-month E-scoped product scan (measurement only).

Lead Architect (2026-11-29): *BRANCH E — CLOSE-OUT: STORY CARD + 6m E-SCOPED
SCAN (NO CODE BY DEFAULT).*

One question: on the PRODUCT menu path over the frozen 6m window, does
Trigger E (double top/bottom + RSI divergence) ever complete, pass C3, route,
submit, survive session / ONE-STORY, place and fill — and if it stays dark,
is that because the frozen §2 EQH equality tolerance is narrower than the H1
structure the pattern needs?

Composition (imported from the frozen product harness, never forked):

    MultiTFProductRuntime.run_batch          -> armed POIs
      -> ProductMenuEngine.register_armed / on_execution_bar
      -> PipelineAdapter.queue_menu_candidate
      -> BacktestRunner (risk -> pending LIMIT -> M2 touch fill -> SL/TP/BE)

``menu_trade_funnel.MenuCycle`` is reused verbatim as the per-bar driver (the
same reuse as the A/B/C close-outs); this script supplies the window, the
E-only tier table, the counters and the artifact writers.

E-ONLY SCOPING (measurement scope, not a strategy change). The frozen tier
table is passed with each tier's ``trigger_types`` narrowed to the triggers it
already admits that are Trigger E. As coded, E is in ``_DAY_TRIGGERS =
tuple(TriggerType)`` but NOT in ``_TIER_ADF`` (A/D/F), so E is admitted ONLY on
the DAY tier (``product_menu_mtf.py:238-254``). The narrowing therefore keeps E
on DAY and removes every other trigger from every tier; it does NOT inject E
onto H4/H1/M15 (that would be a tier-map change — banned here).

Consequence, stated honestly: with no other branch competing for a POI's
one-shot menu episode, an E count here can only be >= the same E count inside
the mixed book. The 3m profile is therefore run as a parity check against the
recorded liveness/geometry evidence (68 D1 arms, 0 E completions).

Instrumentation is read-only and restored in ``finally``:

* ``RsiDivergenceTrigger.evaluate`` — every non-None E completion with the full
  gate geometry (peak pair and gap, EQH tolerance, zone band, neckline, close,
  RSI pair), plus a raw evaluation counter;
* ``ProductMenuEngine._candidate`` — C3 in-between rejects (the only place a
  confirmation fails to become a plan), with the completion close;
* ``ProductMenuEngine.register_armed`` — armed POIs by detection TF;
* ``PipelineAdapter.queue_menu_candidate`` — submit instant (UTC) per winner;
* ``PipelineAdapter._duplicate_story`` — ONE-STORY intake drops;
* recording order-book / position-store subclasses persist the production
  ``trigger`` field per placement and per fill.

After the product pass (only if E stays at 0 completions, or when forced with
``BRANCH_E_SUPERSET=1``) a **superset scan** reuses the Branch E root-cause
method: for every H1 bar in the window and every armed D1 POI the REAL
``RsiDivergenceTrigger.evaluate`` is called with ``from_bar = 0`` (every bar on
which E could complete, not only the bars the menu evaluated) and the same
gates are staged in production order, so a null result is attributable to ONE
gate. The H1 swing-high spacing of the window is measured independently.

Window (declared before any count is read, frozen 6m product calendar —
``frozen_funnel_6m_new_contract.py``): M1 load 2025-05-01, exec
2025-06-01 00:00 -> 2025-11-30 23:59 UTC on M5, warm-up untouched. The 3m
profile is the LOCKED Phase-4 calendar used by the branch liveness audit.

Measurement only: no EQH / RSI / threshold / tier / trigger / C3 / session /
TP / SL / risk edit, no ``locked_constants`` edit, no A/B/C/D/F body touched,
no expectancy/PF/edge claim.

E1A (2026-11-30): reused unchanged for the implementation re-measure. Two
read-only adjustments mirror the amendment — the completion rows carry the
signal's stamped ``knowable_at`` (§24c R9), and the superset's staged S7
replica uses the same knowable-anchored break window the trigger now uses
(otherwise the diagnostic would attribute E1A fires to a stale guard). Object
paths are redirected with ``BRANCH_E_OUT`` (e.g. results/e1_implement).

Artifacts (gitignored): 06_RESEARCH/results/branch_e_closeout_6m/
  summary.json, completions.csv, c3_rejects.csv, routes.csv, episodes.csv,
  orders.csv, fills.csv, e_gate_funnel.csv, e_near_miss.csv,
  high_pair_gaps.csv
Reports (committed): 06_RESEARCH/BRANCH_E_STORY_CARD.md,
  06_RESEARCH/BRANCH_E_CLOSEOUT_6M_REPORT.md
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04_SRC"))
sys.path.insert(0, str(ROOT / "06_RESEARCH" / "scripts"))

from smc.backtest.bar_loop import BarLoop  # noqa: E402
from smc.backtest.cost_model import CostConfig  # noqa: E402
from smc.backtest.data_feed import CandleSeries  # noqa: E402
from smc.backtest.pipeline_adapter import PipelineAdapter  # noqa: E402
from smc.backtest.runner import BacktestRunner, RunnerConfig  # noqa: E402
from smc.config.locked_constants import EQH_EQL_TOLERANCE  # noqa: E402
from smc.config.timeframe import Timeframe  # noqa: E402
from smc.core.candle import Candle  # noqa: E402
from smc.core.enums import Direction, TriggerType  # noqa: E402
from smc.data.resample import resample_ohlcv  # noqa: E402
from smc.detection.structural_swing_detector import detect_swings  # noqa: E402
from smc.orchestration.engine import PipelineEngine  # noqa: E402
from smc.orchestration.multi_tf_runtime import MultiTFProductRuntime  # noqa: E402
from smc.orchestration.product_menu_mtf import (  # noqa: E402
    PRODUCT_MENU_CONFIRMATION_TIMEFRAMES,
    PRODUCT_MENU_DETECTION_TIMEFRAMES,
    PRODUCT_MENU_TIERS,
    MenuTier,
    ProductMenuEngine,
)
from smc.risk.risk_engine import RiskEngine  # noqa: E402
from smc.triggers.base_trigger import TriggerContext, atr_band_half_width  # noqa: E402
from smc.triggers.trigger_e_rsi_divergence import (  # noqa: E402
    RsiDivergenceTrigger,
    _invert_candles,
    _invert_swings,
)
from smc.utils.atr import atr_series, latest_atr  # noqa: E402
from smc.utils.pips import price_to_pips, within_pip_tolerance  # noqa: E402
from smc.utils.rsi import rsi_series  # noqa: E402
from smc.utils.timestamps import Session, detect_session, to_utc  # noqa: E402

# The frozen product composition (imported, never forked).
import menu_trade_funnel as mtf  # noqa: E402
from plan_complement_ledger import load_m1  # noqa: E402

DETECTION_TFS = [Timeframe.D1, Timeframe.H4, Timeframe.H1, Timeframe.M15]
EXEC_TF = Timeframe.M5
DATA_PATH = ROOT / "07_DATA" / "XAUUSD_M1.parquet"
BATCH_EVERY_M15_BARS = 48  # frozen plan-complement cadence (12 h)

# ---- DECLARED WINDOWS (fixed before any count is read) -------------------- #
PROFILES = {
    # frozen 6m product calendar (frozen_funnel_6m_new_contract.py)
    "6m": (
        datetime(2025, 5, 1, tzinfo=timezone.utc),
        datetime(2025, 6, 1, tzinfo=timezone.utc),
        datetime(2025, 12, 1, tzinfo=timezone.utc),
    ),
    # LOCKED Phase-4 3m calendar (branch liveness / BRANCH_E_GEOMETRY) —
    # parity check against the recorded E evidence (68 D1 arms, 0 E).
    "3m": (
        datetime(2025, 8, 1, tzinfo=timezone.utc),
        datetime(2025, 9, 1, tzinfo=timezone.utc),
        datetime(2025, 12, 1, tzinfo=timezone.utc),
    ),
}
PROFILE = os.environ.get("BRANCH_E_PROFILE", "6m")
if PROFILE not in PROFILES:
    raise SystemExit(f"unknown BRANCH_E_PROFILE={PROFILE!r}")
WARMUP_START, WINDOW_START, WINDOW_END = PROFILES[PROFILE]

OUT_DIR = ROOT / "06_RESEARCH" / "results" / "branch_e_closeout_6m"
_run_env = os.environ.get("BRANCH_E_OUT")
if _run_env:
    OUT_DIR = Path(_run_env) if Path(_run_env).is_absolute() else ROOT / _run_env
if PROFILE != "6m":
    OUT_DIR = OUT_DIR / PROFILE
SMOKE_BARS = int(os.environ.get("BRANCH_E_SMOKE_BARS", "0") or 0)
TIMING = os.environ.get("BRANCH_E_TIMING", "0") == "1"
#: Harness-only perf aid: supply the menu router with the SAME incremental
#: full-prefix artifacts the seek path uses (``SeriesState``), through the
#: documented ``evaluate_at(..., hints=)`` contract (bisect-equivalent to the
#: linear scans, ``trigger_router.py:105-113``). Values are verified against
#: the menu's own ``detect_swings`` output; a mismatch raises, so the
#: optimisation can never silently change a decision. (Copied from the A/B/C
#: close-out harnesses.)
HINTS = os.environ.get("BRANCH_E_HINTS", "0") == "1"
HINT_CHECK_EVERY = 25  # verify state.swings vs detect_swings every N router calls
SWING_CHECK_EVERY = 200  # verify the incremental swings in ``_swings_for`` too
#: Superset scan (root-cause method). Runs automatically when the product path
#: produces 0 E completions; ``BRANCH_E_SUPERSET=0`` disables, ``=1`` forces.
_superset_env = os.environ.get("BRANCH_E_SUPERSET")
SUPERSET_FORCE = None if _superset_env is None else _superset_env == "1"

N_H1 = Timeframe.n_bar_confirmation(Timeframe.H1)
TOLERANCE_PRICE = EQH_EQL_TOLERANCE * 0.1  # §2 pip convention (pips.py)


class HintMismatch(RuntimeError):
    """The incremental state disagreed with the frozen detector — fail loud."""


FEED_TFS = tuple(
    dict.fromkeys(
        tuple(PRODUCT_MENU_DETECTION_TIMEFRAMES)
        + tuple(PRODUCT_MENU_CONFIRMATION_TIMEFRAMES)
    )
)


def _e_subset(tier: MenuTier) -> tuple[TriggerType, ...]:
    """Triggers this tier already admits that are Trigger E (admission map)."""
    return tuple(
        trigger
        for trigger in tier.trigger_types
        if trigger is TriggerType.E_RSI_DIVERGENCE
    )


#: Frozen tiers with the trigger subset narrowed to E (measurement scope).
#: DAY keeps E (it is in ``_DAY_TRIGGERS``); H4/H1/M15 are empty because the
#: frozen ``_TIER_ADF`` does not admit E there. No tier injection.
E_TIERS: tuple[MenuTier, ...] = tuple(
    MenuTier(
        tier.name,
        tier.detection_tf,
        tier.confirmation_tfs,
        tier.expiry_bars,
        _e_subset(tier),
    )
    for tier in PRODUCT_MENU_TIERS
)
assert E_TIERS[0].trigger_types == (TriggerType.E_RSI_DIVERGENCE,), E_TIERS[0]
assert all(not tier.trigger_types for tier in E_TIERS[1:]), E_TIERS[1:]
# Admission parity with the frozen table: E is DAY-only, and the DAY tier has
# H1 as its only confirmation TF (that is what the root-cause audit measured).
assert E_TIERS[0].detection_tf is Timeframe.D1, E_TIERS[0]
assert tuple(E_TIERS[0].confirmation_tfs) == (Timeframe.H1,), E_TIERS[0]


def _close_ts(bar: Candle) -> datetime:
    return bar.timestamp + timedelta(minutes=bar.timeframe.minutes)


def _tf_name(tf) -> str | None:
    return getattr(tf, "name", None) or (str(tf) if tf is not None else None)


def _session_name(value) -> str:
    if value is None:
        return "none"
    session = detect_session(to_utc(value))
    return session.value if session is not None else "none"


def _letter(value) -> str | None:
    if value is None:
        return None
    return getattr(value, "value", None) or str(value)


def _num(value):
    """JSON/CSV-safe float (None preserved)."""
    if value is None:
        return None
    try:
        return round(float(value), 6)
    except (TypeError, ValueError):
        return value


class RecordingPositionStore(mtf.CountingPositionStore):
    """Position store that also records the originating trigger per fill."""

    def open(self, **kwargs):
        position = super().open(**kwargs)
        self.fills[-1]["trigger"] = _letter(getattr(position, "trigger", None))
        self.fills[-1]["detection_tf"] = _tf_name(
            getattr(position, "detection_tf", None)
        )
        return position


def install_series_hints(menu: ProductMenuEngine):
    """Feed ``TriggerRouter.evaluate_at`` the incremental prefix artifacts.

    ``evaluate_at`` already accepts the production Phase-C contract
    (``evaluation_candles`` / ``evaluation_swings`` / ``hints``), documented as
    value-identical to the in-place rebuilds. Harness-only: one ``SeriesState``
    per confirmation series (keyed by list identity), extended in bar order
    exactly as the seek adapter extends it. Every ``HINT_CHECK_EVERY`` calls
    the state's swings are compared with the menu's own ``detect_swings``
    result; any mismatch (or a series that is not append-only) raises, so the
    optimisation can never silently change a decision. (Copied verbatim from
    ``branch_c_closeout_6m.py``.)
    """
    from smc.backtest.series_state import SeriesState
    from smc.triggers.trigger_router import TriggerRouter

    original = TriggerRouter.evaluate_at
    original_swings_for = menu._swings_for
    states: dict = {}
    stats: Counter = Counter()
    disabled = {"flag": False}

    def _state_for(candles):
        key = id(candles)
        entry = states.get(key)
        if entry is None or entry[0] is not candles:
            # The state's timeframe drives the N-bar confirmation window, so
            # it must be the CONFIRMATION timeframe of this series (never the
            # execution TF — see the C1 trap in trigger_expiry).
            tf = getattr(candles[0], "timeframe", None) or EXEC_TF
            entry = (candles, SeriesState(tf))
            states[key] = entry
        series, state = entry
        if len(state.candles) > len(series):
            raise ValueError("series shrank")  # append-only assumption broken
        for index in range(len(state.candles), len(series)):
            state.extend(series[index])
        return state

    def tapped_evaluate_at(self, poi, candles, swings, bar, from_bar=0, **kw):
        if disabled["flag"] or kw.get("hints") is not None:
            return original(self, poi, candles, swings, bar, from_bar, **kw)
        try:
            state = _state_for(candles)
        except (ValueError, IndexError):
            disabled["flag"] = True
            stats["disabled"] += 1
            return original(self, poi, candles, swings, bar, from_bar, **kw)
        stats["calls"] += 1
        if stats["calls"] % HINT_CHECK_EVERY == 0:
            stats["checks"] += 1
            mine = state.swings
            if len(mine) != len(swings) or any(
                (a.candle_index, a.is_high, round(float(a.level), 9))
                != (b.candle_index, b.is_high, round(float(b.level), 9))
                for a, b in zip(mine, swings)
            ):
                stats["mismatch"] += 1
                raise HintMismatch(
                    f"incremental swings != detect_swings at {len(swings)} bars"
                )
        return original(
            self, poi, candles, swings, bar, from_bar,
            evaluation_candles=state.candles,
            evaluation_swings=state.swings,
            hints=state,
            **kw,
        )

    def tapped_swings_for(ctf):
        """Return the state's incrementally maintained swings for ``ctf``."""
        series = menu._confirm[ctf]
        if not series:
            return original_swings_for(ctf)
        if disabled["flag"]:
            return original_swings_for(ctf)
        state = _state_for(series)
        stats["swings_calls"] += 1
        if stats["swings_calls"] % SWING_CHECK_EVERY == 0:
            stats["swings_checks"] += 1
            reference = original_swings_for(ctf)
            mine = state.swings
            if len(mine) != len(reference) or any(
                (a.candle_index, a.is_high, round(float(a.level), 9))
                != (b.candle_index, b.is_high, round(float(b.level), 9))
                for a, b in zip(mine, reference)
            ):
                stats["swings_mismatch"] += 1
                raise HintMismatch(
                    f"incremental swings != detect_swings on {ctf.name} "
                    f"at {len(series)} bars"
                )
        return state.swings

    TriggerRouter.evaluate_at = tapped_evaluate_at  # type: ignore[assignment]
    menu._swings_for = tapped_swings_for  # type: ignore[assignment]

    def restore() -> None:
        TriggerRouter.evaluate_at = original  # type: ignore[assignment]
        menu._swings_for = original_swings_for  # type: ignore[assignment]

    return restore, stats


class SectionTimer:
    """Optional per-section wall-clock accounting (``BRANCH_E_TIMING=1``)."""

    def __init__(self, cycle, menu, runner) -> None:
        self.cycle = cycle
        self.menu = menu
        self.runner = runner
        self.totals: dict[str, float] = defaultdict(float)
        self.calls: Counter = Counter()
        self._orig = []

    def _wrap(self, owner, name: str, label: str) -> None:
        original = getattr(owner, name)
        self._orig.append((owner, name, original))
        totals, calls = self.totals, self.calls

        def timed(*args, **kwargs):
            start = time.perf_counter()
            try:
                return original(*args, **kwargs)
            finally:
                totals[label] += time.perf_counter() - start
                calls[label] += 1

        setattr(owner, name, timed)

    def __enter__(self) -> "SectionTimer":
        self._wrap(self.cycle, "_run_batch", "detection_batch")
        self._wrap(self.menu, "on_execution_bar", "menu_on_execution_bar")
        self._wrap(self.runner, "on_bar", "runner_on_bar")
        return self

    def __exit__(self, *exc) -> None:
        for owner, name, original in self._orig:
            setattr(owner, name, original)
        return False


def _e_geometry(
    zone, candles, bar_index, band, atr, peak1_idx, peak2_idx,
    peak1_level, peak2_level, neckline, close, rsi_pair,
) -> dict:
    """Gate geometry of one E completion (report-only; never a decision)."""
    low, high = sorted((float(zone.bottom), float(zone.top)))
    gap = float(peak2_level) - float(peak1_level)
    peak2_gap_to_zone = 0.0 if low <= float(peak2_level) <= high else min(
        abs(float(peak2_level) - low), abs(float(peak2_level) - high)
    )
    return {
        "zone_low": _num(low),
        "zone_high": _num(high),
        "zone_height": _num(high - low),
        "close": _num(close),
        "atr14": _num(atr),
        "zone_band_half_width": _num(band),
        "peak1_index": peak1_idx,
        "peak2_index": peak2_idx,
        "peak1_level": _num(peak1_level),
        "peak2_level": _num(peak2_level),
        "peak_gap_price": _num(gap),
        "peak_gap_pips": _num(price_to_pips(abs(gap))),
        "peak_gap_atr": _num(abs(gap) / atr) if atr else None,
        "eqh_tolerance_price": _num(TOLERANCE_PRICE),
        "peak_pair_within_eqh": bool(
            within_pip_tolerance(peak1_level, peak2_level)
        ),
        "peak2_gap_to_zone": _num(peak2_gap_to_zone),
        "peak2_inside_band": bool(
            float(zone.bottom) - band
            <= float(peak2_level)
            <= float(zone.top) + band
        ),
        "peak2_age_at_completion": (
            bar_index - peak2_idx
            if isinstance(bar_index, int) and isinstance(peak2_idx, int)
            else None
        ),
        "neckline": _num(neckline),
        "close_beyond_neckline": (
            (_num(close) is not None and neckline is not None and close < neckline)
            if getattr(zone, "direction", None) is Direction.SHORT
            else (close > neckline if neckline is not None else None)
        ),
        "rsi1": _num(rsi_pair[0]) if rsi_pair else None,
        "rsi2": _num(rsi_pair[1]) if rsi_pair else None,
        "rsi_divergence": bool(
            rsi_pair is not None and rsi_pair[1] < rsi_pair[0]
        ),
        "candles_len": len(candles) if candles else None,
    }


class ETap:
    """Read-only counters for the E funnel (restored in ``__exit__``)."""

    def __init__(self, menu: ProductMenuEngine, adapter: PipelineAdapter) -> None:
        self.menu = menu
        self.adapter = adapter
        self.completions: list[dict] = []
        self.completion_pois: set[str] = set()
        self.evaluations = 0
        self.evaluations_with_signal = 0
        self.c3_rejects: list[dict] = []
        self.armed_by_det_tf: Counter = Counter()
        self.armed_pois: set[str] = set()
        self.armed_objects: dict[str, object] = {}
        self.submits: list[dict] = []
        self.duplicates: list[dict] = []
        self.as_of: datetime | None = None
        self._orig = []

    def __enter__(self) -> "ETap":
        # 1. E completions (never alters the return value).
        original_evaluate = RsiDivergenceTrigger.evaluate
        self._orig.append(("evaluate", RsiDivergenceTrigger, original_evaluate))

        def tapped_evaluate(trigger_self, context):
            signal = original_evaluate(trigger_self, context)
            self.evaluations += 1
            if signal is not None:
                self.evaluations_with_signal += 1
                poi = getattr(context, "poi", None)
                zone = getattr(poi, "zone", None)
                candles = getattr(context, "candles", None) or ()
                idx = getattr(context, "bar_index", None)
                bar = (
                    candles[idx]
                    if isinstance(idx, int) and 0 <= idx < len(candles)
                    else None
                )
                close_at = _close_ts(bar) if bar is not None else None
                poi_id = getattr(poi, "id", None)
                if poi_id is not None:
                    self.completion_pois.add(str(poi_id))
                data = getattr(signal, "data", None) or {}
                peak1_idx = data.get("peak1_index")
                peak2_idx = data.get("peak2_index")
                is_short = (
                    getattr(zone, "direction", None) is Direction.SHORT
                )
                # RSI pair in the same price space the trigger used. Indexed
                # reads from the hint series; only falls back to a rebuild on
                # a completion (rare), never on the hot path.
                rsi = (
                    getattr(context.hints, "rsi_values", None)
                    if is_short
                    else getattr(context.hints, "rsi_values_inverted", None)
                )
                if rsi is None and candles:
                    rsi = rsi_series(
                        candles if is_short else _invert_candles(candles)
                    )
                r1 = (
                    rsi[peak1_idx]
                    if rsi is not None
                    and isinstance(peak1_idx, int)
                    and 0 <= peak1_idx < len(rsi)
                    else None
                )
                r2 = (
                    rsi[peak2_idx]
                    if rsi is not None
                    and isinstance(peak2_idx, int)
                    and 0 <= peak2_idx < len(rsi)
                    else None
                )
                # Peak levels in real price space.
                swings = getattr(context, "swings", None) or ()
                level_by_index = {
                    s.candle_index: float(s.level) for s in swings
                }
                peak1_level = level_by_index.get(peak1_idx)
                peak2_level = level_by_index.get(peak2_idx)
                neckline = float(signal.entry_price)
                geometry: dict = {}
                if (
                    zone is not None
                    and bar is not None
                    and peak1_level is not None
                    and peak2_level is not None
                ):
                    atr_value = None
                    band = 0.0
                    try:
                        atr_value = latest_atr(candles[: idx + 1], 14)
                        band = atr_band_half_width(candles, idx)
                    except (ValueError, IndexError, TypeError):
                        atr_value = None
                    if atr_value:
                        geometry = _e_geometry(
                            zone,
                            candles,
                            idx,
                            band,
                            float(atr_value),
                            peak1_idx,
                            peak2_idx,
                            peak1_level,
                            peak2_level,
                            neckline,
                            float(bar.close),
                            (r1, r2),
                        )
                self.completions.append(
                    {
                        "poi_id": poi_id,
                        "detection_tf": _tf_name(getattr(zone, "timeframe", None)),
                        "confirmation_tf": _tf_name(getattr(bar, "timeframe", None)),
                        "bar_index": idx,
                        "bar_close_utc": close_at.isoformat() if close_at else None,
                        "session_at_completion": _session_name(close_at)
                        if close_at
                        else "none",
                        "direction": _letter(getattr(signal, "direction", None)),
                        "entry_price": _num(getattr(signal, "entry_price", None)),
                        "stop_reference": _num(
                            getattr(signal, "stop_reference", None)
                        ),
                        "completion_index": getattr(
                            signal, "completion_index", None
                        ),
                        "expiry_bars": getattr(signal, "expiry_bars", None),
                        "from_bar": getattr(context, "from_bar", None),
                        "peak1_index": peak1_idx,
                        "peak2_index": peak2_idx,
                        "knowable_at": data.get("knowable_at"),
                        "rsi1": _num(r1),
                        "rsi2": _num(r2),
                        **geometry,
                    }
                )
            return signal

        RsiDivergenceTrigger.evaluate = tapped_evaluate  # type: ignore[assignment]

        # 2. C3 in-between rejects at the single menu choke point.
        original_candidate = self.menu._candidate

        def tapped_candidate(episode, route, tf, *, window_end_ts=None):
            out = original_candidate(
                episode, route, tf, window_end_ts=window_end_ts
            )
            if out is None:
                signal = getattr(route, "signal", None)
                series = self.menu._confirm[tf]
                index = getattr(signal, "completion_index", None)
                close = (
                    series[index].close
                    if isinstance(index, int) and 0 <= index < len(series)
                    else None
                )
                zone = getattr(getattr(episode, "poi", None), "zone", None)
                self.c3_rejects.append(
                    {
                        "poi_id": getattr(episode, "poi_id", None),
                        "tier": getattr(getattr(episode, "tier", None), "name", None),
                        "confirmation_tf": _tf_name(tf),
                        "trigger": _letter(getattr(signal, "trigger", None)),
                        "at": self.as_of.isoformat() if self.as_of else None,
                        "completion_index": index,
                        "completion_close": _num(close),
                        "zone_low": _num(getattr(zone, "bottom", None)),
                        "zone_high": _num(getattr(zone, "top", None)),
                        "entry_price": _num(getattr(signal, "entry_price", None)),
                        "stop_reference": _num(
                            getattr(signal, "stop_reference", None)
                        ),
                        "reason": "not_in_between",
                    }
                )
            return out

        self.menu._candidate = tapped_candidate  # type: ignore[assignment]

        # 3. Armed POIs by detection TF.
        original_register = self.menu.register_armed

        def tapped_register(poi, detection_tf, *, armed_ts=None):
            accepted = original_register(poi, detection_tf, armed_ts=armed_ts)
            if accepted:
                self.armed_by_det_tf[_tf_name(detection_tf)] += 1
                poi_id = getattr(poi, "id", None)
                if poi_id is not None:
                    self.armed_pois.add(str(poi_id))
                    self.armed_objects[str(poi_id)] = poi
            return accepted

        self.menu.register_armed = tapped_register  # type: ignore[assignment]

        # 4. The submit instant (queue_menu_candidate has no clock argument;
        #    the menu call that produced the winner sets ``as_of``).
        original_on_bar = self.menu.on_execution_bar

        def tapped_on_bar(closed, *, as_of):
            self.as_of = as_of
            return original_on_bar(closed, as_of=as_of)

        self.menu.on_execution_bar = tapped_on_bar  # type: ignore[assignment]

        original_queue = self.adapter.queue_menu_candidate

        def tapped_queue(candidate):
            poi_id = getattr(candidate, "poi_id", None)
            duplicate_before = len(self.duplicates)
            original_queue(candidate)
            self.submits.append(
                {
                    "poi_id": poi_id,
                    "route_id": getattr(candidate, "route_id", None),
                    "trigger": _letter(getattr(candidate, "trigger", None)),
                    "direction": _letter(getattr(candidate, "direction", None)),
                    "entry_price": _num(getattr(candidate, "entry_price", None)),
                    "sl_price": _num(getattr(candidate, "sl_price", None)),
                    "tp_price": _num(getattr(candidate, "tp_price", None)),
                    "at": self.as_of.isoformat() if self.as_of else None,
                    "session_at_submit": _session_name(self.as_of)
                    if self.as_of
                    else "none",
                    "intake": "duplicate_story"
                    if len(self.duplicates) > duplicate_before
                    else "submitted",
                }
            )

        self.adapter.queue_menu_candidate = tapped_queue  # type: ignore[assignment]

        # 5. ONE-STORY intake drops, counted directly per trigger.
        original_duplicate = self.adapter._duplicate_story

        def tapped_duplicate(candidate, *, source):
            owner = original_duplicate(candidate, source=source)
            if owner is not None:
                self.duplicates.append(
                    {
                        "poi_id": getattr(candidate, "poi_id", None),
                        "trigger": _letter(getattr(candidate, "trigger", None)),
                        "owner": owner,
                        "source": source,
                        "at": self.as_of.isoformat() if self.as_of else None,
                    }
                )
            return owner

        self.adapter._duplicate_story = tapped_duplicate  # type: ignore[assignment]
        return self

    def __exit__(self, *exc) -> None:
        RsiDivergenceTrigger.evaluate = self._orig[0][2]  # type: ignore[assignment]
        for name in ("_candidate", "register_armed", "on_execution_bar"):
            try:
                delattr(self.menu, name)
            except AttributeError:
                pass
        for name in ("queue_menu_candidate", "_duplicate_story"):
            try:
                delattr(self.adapter, name)
            except AttributeError:
                pass
        return False


class _Hints:
    """Hint carrier for the superset scan (same fields the router supplies)."""

    __slots__ = (
        "atr_values", "rsi_values", "rsi_values_inverted",
        "inverted", "inverted_swings",
    )

    def __init__(self, atr_values, rsi_values, rsi_values_inverted,
                 inverted, inverted_swings):
        self.atr_values = atr_values
        self.rsi_values = rsi_values
        self.rsi_values_inverted = rsi_values_inverted
        self.inverted = inverted
        self.inverted_swings = inverted_swings


def _fractal_indexes(candles: list[Candle], window: int) -> dict:
    found: dict[int, list[bool]] = {}
    for index in range(window, len(candles) - window):
        candle = candles[index]
        left_highs = [c.high for c in candles[index - window : index]]
        right_highs = [c.high for c in candles[index + 1 : index + window + 1]]
        left_lows = [c.low for c in candles[index - window : index]]
        right_lows = [c.low for c in candles[index + 1 : index + window + 1]]
        if candle.high > max(left_highs) and candle.high >= max(right_highs):
            found.setdefault(index, []).append(True)
        if candle.low < min(left_lows) and candle.low <= min(right_lows):
            found.setdefault(index, []).append(False)
    return found


def _availability(candles, window, swings) -> list[tuple[int, object]]:
    """(first bar the swing is knowable, swing) — the production fractal lag."""
    fractals = _fractal_indexes(candles, window)
    pairs = []
    for swing in swings:
        matches = [
            i for i, pols in fractals.items()
            if (swing.is_high in pols)
            and (
                (swing.is_high and i == swing.candle_index)
                or (not swing.is_high and i in (swing.candle_index, swing.candle_index + 1))
            )
            and (candles[i].high if swing.is_high else candles[i].low) == swing.level
        ]
        if not matches:
            raise SystemExit(
                f"SWING_MATCH_FAIL: {swing.is_high} level={swing.level} "
                f"candle_index={swing.candle_index}"
            )
        pairs.append((min(matches) + window, swing))
    pairs.sort(key=lambda item: item[1].candle_index)
    return pairs


def _available(pairs, bar: int) -> list:
    return [swing for available_at, swing in pairs if available_at <= bar]


def _percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * (len(ordered) - 1)))]


def superset_scan(menu: ProductMenuEngine, d1_pois: list) -> dict:
    """E reachability superset (from_bar = 0) + staged funnel + spacing.

    Identical method to ``branch_e_geometry.py`` (the root-cause audit): every
    H1 bar of the window x every armed D1 POI, the REAL trigger evaluated with
    ``from_bar = 0`` (more permissive than production), and the same gates
    replicated in production order so a null is attributable to one gate.
    """
    h1 = menu._confirm[Timeframe.H1]
    h1_closes = menu._closes[Timeframe.H1]
    win_lo = next(i for i, ts in enumerate(h1_closes) if ts >= WINDOW_START)
    # The H1 bar that CLOSES exactly at the window bound is the last bar of
    # the window (<=, not <) — the same inclusion the root-cause audit used.
    win_hi = max(i for i, ts in enumerate(h1_closes) if ts <= WINDOW_END)
    print(f"superset: H1 bars={len(h1)} window indexes=[{win_lo}, {win_hi}] "
          f"({h1_closes[win_lo].isoformat()} -> {h1_closes[win_hi].isoformat()})",
          flush=True)

    swings_full = detect_swings(h1, Timeframe.H1)
    pairs = _availability(h1, N_H1, swings_full)
    print(f"superset: H1 swings={len(swings_full)} availability pairs={len(pairs)}",
          flush=True)

    sample_bars = sorted({
        win_lo, win_hi, (win_lo + win_hi) // 2,
        win_lo + (win_hi - win_lo) // 3, win_lo + 2 * (win_hi - win_lo) // 3,
    })
    for bar in sample_bars:
        prefix_view = detect_swings(h1[: bar + 1], Timeframe.H1)
        derived = _available(pairs, bar)
        key = lambda s: (s.candle_index, s.is_high, s.level)  # noqa: E731
        if sorted(map(key, prefix_view)) != sorted(map(key, derived)):
            raise SystemExit(
                f"AVAILABILITY_FAIL: derived view != detect_swings(prefix) at {bar}"
            )
    print(f"superset: availability verified at bars {sample_bars}", flush=True)

    atr_values = atr_series(h1, 14)
    rsi_values = rsi_series(h1)
    inv_candles = _invert_candles(h1)
    rsi_inverted = rsi_series(inv_candles)
    trigger = RsiDivergenceTrigger()

    stage_names = [
        "S1_two_highs", "S2_second_ge_first", "S3_eqh_tolerance",
        "S4_second_at_zone", "S5_post_arm", "S6_rsi_divergence",
        "S7_neckline_break",
    ]
    stage_pass = {name: 0 for name in stage_names}
    near_miss: list[dict] = []
    near_miss_seen: set[tuple] = set()
    real_hits: list[dict] = []
    checked = 0

    for bar in range(win_lo, win_hi + 1):
        swings = _available(pairs, bar)
        inv_swings_bar = _invert_swings(swings)
        ev_bar_close = float(h1[bar].close)
        hints = _Hints(atr_values, rsi_values, rsi_inverted,
                       inv_candles, inv_swings_bar)
        atr = (
            atr_values[bar - 1]
            if bar > 0 and atr_values[bar - 1] is not None
            else 0.0
        )
        band = 0.5 * atr  # ZONE_REFINEMENT_ATR via atr_band_half_width
        highs_real = sorted(
            (s for s in swings if s.is_high and s.candle_index < bar),
            key=lambda s: s.candle_index,
        )
        highs_inv = sorted(
            (s for s in inv_swings_bar if s.is_high and s.candle_index < bar),
            key=lambda s: s.candle_index,
        )
        for poi in d1_pois:
            checked += 1
            context = TriggerContext(
                poi=poi, candles=h1, swings=swings, bar_index=bar,
                from_bar=0, hints=hints,
            )
            signal = trigger.evaluate(context)
            is_short = poi.zone.direction is Direction.SHORT
            highs = highs_real if is_short else highs_inv
            ws_rsi = rsi_values if is_short else rsi_inverted
            ws_candles = h1 if is_short else inv_candles
            zone = poi.zone if is_short else _mirror_zone(poi.zone)

            if len(highs) < 2:
                continue
            stage_pass["S1_two_highs"] += 1
            h1s, h2s = highs[-2], highs[-1]
            if h2s.level < h1s.level:
                continue
            stage_pass["S2_second_ge_first"] += 1
            gap = float(h2s.level - h1s.level)
            equal = within_pip_tolerance(h1s.level, h2s.level)
            at_zone = (
                float(zone.bottom) - band
                <= float(h2s.level)
                <= float(zone.top) + band
            )
            r1 = (
                ws_rsi[h1s.candle_index]
                if h1s.candle_index < len(ws_rsi) else None
            )
            r2 = (
                ws_rsi[h2s.candle_index]
                if h2s.candle_index < len(ws_rsi) else None
            )
            diverge = r1 is not None and r2 is not None and r2 < r1

            pair_key = (str(poi.id), h1s.candle_index, h2s.candle_index)
            if at_zone and pair_key not in near_miss_seen:
                near_miss_seen.add(pair_key)
                near_miss.append({
                    "bar": bar,
                    "bar_close_utc": _close_ts(h1[bar]).isoformat(),
                    "poi_id": str(poi.id),
                    "zone_direction": _letter(poi.zone.direction),
                    "peak1_index": h1s.candle_index,
                    "peak2_index": h2s.candle_index,
                    "peak1_level": round(float(h1s.level), 6),
                    "peak2_level": round(float(h2s.level), 6),
                    "gap_price": round(gap, 6),
                    "gap_pips": round(price_to_pips(gap), 6),
                    "gap_atr": round(gap / atr, 6) if atr else None,
                    "eqh_tolerance_price": TOLERANCE_PRICE,
                    "within_eqh": bool(equal),
                    "rsi1": round(float(r1), 4) if r1 is not None else None,
                    "rsi2": round(float(r2), 4) if r2 is not None else None,
                    "rsi_divergence": bool(diverge),
                })

            staged = False
            neckline = None
            if equal:
                stage_pass["S3_eqh_tolerance"] += 1
                if at_zone:
                    stage_pass["S4_second_at_zone"] += 1
                    stage_pass["S5_post_arm"] += 1  # superset: from_bar = 0
                    if diverge:
                        stage_pass["S6_rsi_divergence"] += 1
                        neckline = min(
                            c.low for c in ws_candles[
                                h1s.candle_index + 1 : h2s.candle_index + 1
                            ]
                        )
                        # §24 E (amendment E1A): the guard only inspects bars
                        # during which the pair was knowable, i.e. from
                        # ``peak2 + N`` on the H1 confirmation series.
                        knowable_at = h2s.candle_index + N_H1
                        earlier_break = any(
                            ws_candles[i].close < neckline
                            for i in range(knowable_at, bar)
                        )
                        broke = (
                            -ev_bar_close if not is_short else ev_bar_close
                        ) < neckline
                        if not earlier_break and broke and bar >= knowable_at:
                            stage_pass["S7_neckline_break"] += 1
                            staged = True
            if staged or signal is not None:
                real_hits.append({
                    "poi_id": str(poi.id),
                    "bar": bar,
                    "bar_close_utc": _close_ts(h1[bar]).isoformat(),
                    "zone_direction": _letter(poi.zone.direction),
                    "neckline": round(float(neckline), 6)
                    if neckline is not None else None,
                    "entry_price": round(float(signal.entry_price), 6)
                    if signal else None,
                    "peak1_index": h1s.candle_index,
                    "peak2_index": h2s.candle_index,
                    "gap_pips": round(price_to_pips(gap), 6),
                    "staged": bool(staged),
                    "real_signal": bool(signal is not None),
                })

    print(f"superset: checked (bar x POI)={checked}", flush=True)
    for name in stage_names:
        print(f"  {name}: {stage_pass[name]}", flush=True)
    print(f"superset: near_miss_rows={len(near_miss)} "
          f"within_eqh={sum(1 for r in near_miss if r['within_eqh'])} "
          f"real_hits={sum(1 for r in real_hits if r['real_signal'])}",
          flush=True)

    # ---- H1 swing-high spacing (independent EQH regime evidence) -------- #
    in_window = [
        s for s in swings_full
        if win_lo <= s.candle_index <= win_hi
    ]
    highs_all = sorted(
        (s for s in in_window if s.is_high), key=lambda s: s.candle_index
    )
    lows_all = sorted(
        (s for s in in_window if not s.is_high), key=lambda s: s.candle_index
    )
    gap_rows: list[dict] = []
    for pol, seq in (("HIGH", highs_all), ("LOW", lows_all)):
        for a, b in zip(seq, seq[1:]):
            gap = abs(float(b.level) - float(a.level))
            gap_rows.append({
                "polarity": pol,
                "index_a": a.candle_index,
                "index_b": b.candle_index,
                "level_a": round(float(a.level), 6),
                "level_b": round(float(b.level), 6),
                "gap_price": round(gap, 6),
                "gap_pips": round(price_to_pips(gap), 6),
                "within_eqh": bool(within_pip_tolerance(a.level, b.level)),
            })

    def _spacing(pol: str) -> dict:
        seq = highs_all if pol == "HIGH" else lows_all
        gaps = sorted(
            abs(float(b.level) - float(a.level))
            for a, b in zip(seq, seq[1:])
        )
        any_pairs = 0
        any_within = 0
        for i in range(len(seq)):
            for j in range(i + 1, len(seq)):
                any_pairs += 1
                if within_pip_tolerance(seq[i].level, seq[j].level):
                    any_within += 1
        return {
            "swings": len(seq),
            "adjacent_pairs": len(gaps),
            "adjacent_gap_pips_min": round(price_to_pips(gaps[0]), 6)
            if gaps else None,
            "adjacent_gap_pips_p10": round(price_to_pips(
                _percentile(gaps, 0.10)), 6) if gaps else None,
            # Upper-middle order statistic (gaps[len//2]), the convention
            # used in BRANCH_E_ROOT_CAUSE §4 so the 3m parity check is
            # directly comparable with the recorded evidence.
            "adjacent_gap_pips_median": round(price_to_pips(
                gaps[len(gaps) // 2]), 6) if gaps else None,
            "adjacent_gap_pips_max": round(price_to_pips(gaps[-1]), 6)
            if gaps else None,
            "adjacent_within_eqh": sum(
                1 for a, b in zip(seq, seq[1:])
                if within_pip_tolerance(a.level, b.level)
            ),
            "any_two_pairs": any_pairs,
            "any_two_within_eqh": any_within,
        }

    regime = {
        "h1_swings_in_window": len(in_window),
        "highs": _spacing("HIGH"),
        "lows": _spacing("LOW"),
        "eqh_tolerance_price": TOLERANCE_PRICE,
        "eqh_tolerance_pips": EQH_EQL_TOLERANCE,
    }

    return {
        "H1_SCAN_BARS": win_hi - win_lo + 1,
        "H1_SWINGS_TOTAL": len(swings_full),
        "H1_SWINGS_IN_WINDOW": len(in_window),
        "CHECKED_BAR_POI": checked,
        "STAGE_PASS": stage_pass,
        "NEAR_MISS_ROWS": len(near_miss),
        "NEAR_MISS_WITHIN_EQH": sum(
            1 for r in near_miss if r["within_eqh"]
        ),
        "NEAR_MISS_GAP_PIPS_MIN": _num(_percentile(
            [r["gap_pips"] for r in near_miss], 0.0
        )) if near_miss else None,
        "NEAR_MISS_GAP_PIPS_MEDIAN": _num(_percentile(
            [r["gap_pips"] for r in near_miss], 0.50
        )) if near_miss else None,
        "STAGED_COMPLETIONS": sum(1 for r in real_hits if r["staged"]),
        "REAL_SIGNALS": sum(1 for r in real_hits if r["real_signal"]),
        "STAGED_EQUALS_REAL": (
            sum(1 for r in real_hits if r["staged"])
            == sum(1 for r in real_hits if r["real_signal"])
        ),
        "REGIME": regime,
        "_near_miss": near_miss,
        "_hits": real_hits,
        "_gap_rows": gap_rows,
    }


def _mirror_zone(zone):
    from smc.core.zone import Zone
    return Zone(top=-zone.bottom, bottom=-zone.top, direction=zone.direction)


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return 0.5 * (ordered[middle - 1] + ordered[middle])


def run() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_PATH.exists():
        raise SystemExit(f"DATA_GAP: missing {DATA_PATH}")
    started = time.perf_counter()

    print("=" * 78, flush=True)
    print("BRANCH E CLOSE-OUT — 6m E-scoped product scan (measurement only)",
          flush=True)
    print(f"profile={PROFILE} exec {WINDOW_START.date()}..{WINDOW_END.date()} "
          f"(M5) warmup {WARMUP_START.date()}", flush=True)
    print("E-only tier trigger subset (E kept on DAY only; no tier injection); "
          "no EQH/RSI/threshold/C3/session/N/trigger/risk edits. "
          "No edge/PnL claim.", flush=True)
    print("=" * 78, flush=True)

    mtf.install_deterministic_poi_ids()

    m1_all = load_m1(DATA_PATH, WARMUP_START, WINDOW_END)
    if not m1_all:
        raise SystemExit("DATA_GAP: no M1 bars in the requested window")
    print(f"loaded M1 bars={len(m1_all)}", flush=True)

    needed = set(DETECTION_TFS) | set(FEED_TFS) | {EXEC_TF}
    series: dict = {}
    for tf in sorted(needed, key=lambda t: t.minutes, reverse=True):
        series[tf] = resample_ohlcv(m1_all, tf)
        print(f"  resampled {tf.name}={len(series[tf])}", flush=True)

    exec_all = series[EXEC_TF]
    if not exec_all:
        raise SystemExit("DATA_GAP: no execution bars")
    window_bars = [c for c in exec_all if c.timestamp >= WINDOW_START]
    if not window_bars:
        raise SystemExit("DATA_GAP: no execution bars inside the window")
    print(f"  execution bars in window (M5)={len(window_bars)}", flush=True)

    m15_window = [
        c for c in series[Timeframe.M15]
        if WINDOW_START <= c.timestamp < WINDOW_END
    ]
    batch_instants = {
        _close_ts(m15_window[i])
        for i in range(0, len(m15_window), BATCH_EVERY_M15_BARS)
    }
    print(f"  M15 window bars={len(m15_window)} -> "
          f"batch instants={len(batch_instants)}", flush=True)

    # ---- production stack (identical wiring to menu_trade_funnel) ------ #
    engine = PipelineEngine()
    menu = ProductMenuEngine(symbol="XAUUSD", tiers=E_TIERS)
    adapter = PipelineAdapter(engine, timeframe=EXEC_TF, menu_confirmation=menu)
    adapter.set_candles(exec_all)
    runtime = MultiTFProductRuntime(
        detection_timeframes=DETECTION_TFS, execution_timeframe=EXEC_TF
    )
    order_book = mtf.CountingOrderBook()
    positions = RecordingPositionStore()
    runner = BacktestRunner(
        risk_engine=RiskEngine(),
        order_book=order_book,
        position_store=positions,
        config=RunnerConfig(
            equity=10_000.0,
            risk_fraction=0.01,
            pip_value_per_lot=10.0,
            min_lots=0.01,
            lot_step=0.01,
            allowed_sessions=(Session.ASIA, Session.LONDON, Session.NEW_YORK),
            news_events=[],
            timeframe=EXEC_TF,
            spread_price=0.0,
            cost=CostConfig(),
        ),
    )
    adapter.attach(runner)

    cycle = mtf.MenuCycle(
        runner=runner,
        adapter=adapter,
        runtime=runtime,
        engine=engine,
        menu=menu,
        series=series,
        exec_bars=exec_all,
        batch_instants=batch_instants,
        total_bars=len(window_bars),
        started_at=started,
    )

    # 2025-06-01 is a Sunday: the loop starts on the FIRST bar at/after the
    # declared bound (no synthetic bar is inserted). Recorded in summary.
    loop_start = window_bars[0].timestamp
    end_timestamp = window_bars[-1].timestamp
    if SMOKE_BARS:
        end_timestamp = window_bars[min(SMOKE_BARS, len(window_bars)) - 1].timestamp
        print(f"  SMOKE MODE: loop stops at {end_timestamp.isoformat()}", flush=True)
    cycle.total_bars = sum(
        1 for c in exec_all if loop_start <= c.timestamp <= end_timestamp
    )

    stats = None
    timer = SectionTimer(cycle, menu, runner) if TIMING else None
    hints_restore, hints_stats = (
        install_series_hints(menu) if HINTS else (None, Counter())
    )
    with ETap(menu, adapter) as tap:
        if timer is not None:
            timer.__enter__()
        loop = BarLoop(CandleSeries(exec_all, EXEC_TF), cycle)
        print("running…", flush=True)
        try:
            stats = loop.run(
                start_timestamp=loop_start, end_timestamp=end_timestamp
            )
        finally:
            elapsed = max(time.perf_counter() - started, 1e-9)
            print(
                f"loop done: bars={getattr(stats, 'bars_processed', 'ERR')} "
                f"batches={cycle.batches} batch_errors={cycle.batch_errors} "
                f"menu_errors={cycle.menu_errors} "
                f"elapsed={elapsed/60.0:.1f}min",
                flush=True,
            )

    if hints_restore is not None:
        hints_restore()
    if timer is not None:
        timer.__exit__()
    result = runner.result()
    menu_counters = menu.counters()
    adapter_counters = adapter.menu_counters()

    # ---- episode ledger (per tier, so mid-tier expiries are not read as E
    #      deaths: those tiers admit no E trigger in this book) ----------- #
    episode_rows: list[dict] = []
    for episode in menu.episodes():
        episode_rows.append(
            {
                "episode_id": episode.episode_id,
                "poi_id": episode.poi_id,
                "tier": episode.tier.name,
                "detection_tf": _tf_name(episode.tier.detection_tf),
                "sweep_ts": episode.sweep_ts.isoformat()
                if episode.sweep_ts
                else None,
                "sweep_close_ts": episode.sweep_close_ts.isoformat()
                if episode.sweep_close_ts
                else None,
                "armed_ts": episode.armed_ts.isoformat()
                if episode.armed_ts
                else None,
                "status": getattr(episode.status, "value", str(episode.status)),
                "winner_tf": _tf_name(episode.winner_tf),
                "winner_route_id": episode.winner_route_id,
                "decisions": ";".join(episode.decisions),
            }
        )
    episodes_by_tier = Counter(row["tier"] for row in episode_rows)
    episodes_by_tier_status = Counter(
        f"{row['tier']}:{row['status']}" for row in episode_rows
    )

    # ---- route rows (one per menu winner = one E confirmation plan) ---- #
    route_rows: list[dict] = []
    for index, winner in enumerate(cycle.winners, start=1):
        candidate = winner["candidate"]
        stamp = {}
        if getattr(candidate, "signal_data_json", None):
            try:
                stamp = json.loads(candidate.signal_data_json).get(
                    "product_menu", {}
                ) or {}
            except (TypeError, ValueError):
                stamp = {}
        confirm_at = winner.get("confirm_at")
        route_rows.append(
            {
                "route_index": index,
                "poi_id": winner.get("poi_id"),
                "route_id": winner.get("route_id"),
                "tier": stamp.get("tier") or winner.get("tier"),
                "detection_tf": stamp.get("detection_tf")
                or winner.get("detection_tf"),
                "confirmation_tf": stamp.get("confirmation_tf")
                or winner.get("confirmation_tf"),
                "trigger": _letter(getattr(candidate, "trigger", None)),
                "direction": _letter(getattr(candidate, "direction", None)),
                "entry_price": _num(getattr(candidate, "entry_price", None)),
                "sl_price": _num(getattr(candidate, "sl_price", None)),
                "tp_price": _num(getattr(candidate, "tp_price", None)),
                "t_arm": stamp.get("armed_ts"),
                "t_sweep": stamp.get("sweep_ts"),
                "t_confirm_utc": confirm_at.isoformat() if confirm_at else None,
                "session_at_route": _session_name(confirm_at),
                "confirm_bar": winner.get("confirm_bar"),
            }
        )

    # ---- join the submit / block / place / fill stages per POI -------- #
    submit_by_poi: dict = {}
    for row in tap.submits:
        submit_by_poi.setdefault(str(row["poi_id"]), row)

    blocks_by_poi: dict = {}
    for entry in result.blocked:
        blocks_by_poi[str(entry.poi_id)] = entry

    duplicate_by_poi = {
        str(row["poi_id"]): row for row in tap.duplicates if row["poi_id"]
    }

    order_by_poi: dict = {}
    for record in order_book.records:
        order_by_poi.setdefault(str(record.get("poi_id")), record)

    fill_by_poi: dict = {}
    for row in positions.fills:
        fill_by_poi.setdefault(str(row.get("poi_id")), row)

    for row in route_rows:
        poi = str(row["poi_id"])
        submit = submit_by_poi.get(poi)
        block = blocks_by_poi.get(poi)
        duplicate = duplicate_by_poi.get(poi)
        order = order_by_poi.get(poi)
        fill = fill_by_poi.get(poi)
        row["t_submit_utc"] = submit["at"] if submit else None
        row["session_at_submit"] = (
            submit["session_at_submit"] if submit else "none"
        )
        row["intake"] = submit["intake"] if submit else "not_submitted"
        row["block_reason"] = block.blocked_by if block else None
        row["block_session"] = (
            _session_name(getattr(block, "now", None)) if block else None
        )
        row["placed"] = "YES" if order else "NO"
        row["ticket"] = order["ticket"] if order else None
        row["placed_at_utc"] = (
            order["placed_at"].isoformat() if order and order.get("placed_at") else None
        )
        row["session_at_place"] = (
            _session_name(order["placed_at"])
            if order and order.get("placed_at")
            else "none"
        )
        row["filled"] = "YES" if fill else "NO"
        row["entry_at_utc"] = (
            fill["entry_at"].isoformat() if fill and fill.get("entry_at") else None
        )
        row["duplicate_owner"] = duplicate["owner"] if duplicate else None
        if fill:
            stage = "filled"
        elif order:
            stage = "placed_unfilled"
        elif block is not None:
            stage = f"blocked_{block.blocked_by}"
        elif duplicate is not None:
            stage = "dropped_one_story"
        elif submit is None:
            stage = "not_submitted"
        else:
            stage = "submitted_no_verdict"
        row["stage"] = stage

    # ---- fail-loud trigger mix (E-only book) --------------------------- #
    violations: list[tuple] = []
    for row in route_rows:
        if row["trigger"] != "E":
            violations.append(("route", row["poi_id"], row["trigger"]))
    for record in order_book.records:
        if record.get("trigger") != "E":
            violations.append(("order", record.get("poi_id"), record.get("trigger")))
    for fill in positions.fills:
        if fill.get("trigger") != "E":
            violations.append(("fill", fill.get("poi_id"), fill.get("trigger")))
    if violations:
        raise SystemExit(
            f"TRIGGER_MIX_VIOLATION: {violations[:10]} "
            f"({len(violations)} rows) — E-only book must be 100% E"
        )

    # ---- aggregates --------------------------------------------------- #
    completions = len(tap.completions)
    routes = len(route_rows)
    session_blocks = sum(
        1 for row in route_rows if row["block_reason"] == "session"
    )
    other_blocks = Counter(
        row["block_reason"] for row in route_rows
        if row["block_reason"] not in (None, "session")
    )
    one_story_blocks = sum(
        1 for row in route_rows if row["stage"] == "dropped_one_story"
    )
    duplicates_total = len(tap.duplicates)
    placed = sum(1 for row in route_rows if row["placed"] == "YES")
    fills = sum(1 for row in route_rows if row["filled"] == "YES")

    in_session_routes = sum(
        1 for row in route_rows if row["session_at_route"] != "none"
    )
    in_session_submits = sum(
        1 for row in route_rows if row["session_at_submit"] != "none"
    )
    session_tally = Counter(row["session_at_route"] for row in route_rows)
    hour_tally = Counter(
        row["t_confirm_utc"][11:13] for row in route_rows if row["t_confirm_utc"]
    )

    per_tier = Counter(
        f"{row['tier']}:{row['detection_tf']}/{row['confirmation_tf']}"
        for row in route_rows
    )
    completions_by_tier = Counter(
        f"{row['detection_tf']}/{row['confirmation_tf']}"
        for row in tap.completions
    )
    completions_by_det_tf = Counter(
        row["detection_tf"] for row in tap.completions
    )
    c3_by_poi = Counter(str(row["poi_id"]) for row in tap.c3_rejects)
    session_at_completion = Counter(
        row["session_at_completion"] for row in tap.completions
    )
    peak_ages = [
        row["peak2_age_at_completion"] for row in tap.completions
        if row.get("peak2_age_at_completion") is not None
    ]
    peak_gaps = [
        row["peak_gap_pips"] for row in tap.completions
        if row.get("peak_gap_pips") is not None
    ]

    geometry_summary = {
        "completions_with_geometry": sum(
            1 for row in tap.completions if row.get("zone_low") is not None
        ),
        "close_inside_zone": sum(
            1 for row in tap.completions if row.get("close_inside")
        ),
        "peak_pair_within_eqh": sum(
            1 for row in tap.completions if row.get("peak_pair_within_eqh")
        ),
        "peak2_inside_band": sum(
            1 for row in tap.completions if row.get("peak2_inside_band")
        ),
        "rsi_divergence": sum(
            1 for row in tap.completions if row.get("rsi_divergence")
        ),
        "peak_gap_pips_min": _num(min(peak_gaps)) if peak_gaps else None,
        "peak_gap_pips_median": _num(_median(peak_gaps))
        if peak_gaps
        else None,
        "peak_gap_pips_max": _num(max(peak_gaps)) if peak_gaps else None,
    }

    # ---- superset + EQH regime evidence ------------------------------- #
    superset_wanted = (
        SUPERSET_FORCE
        if SUPERSET_FORCE is not None
        else completions == 0
    )
    superset: dict | None = None
    superset_seconds = None
    if superset_wanted:
        d1_pois = [
            poi for poi_id, poi in sorted(tap.armed_objects.items())
            if _tf_name(getattr(getattr(poi, "zone", None), "timeframe", None))
            == "D1"
        ]
        if not d1_pois:
            raise SystemExit("SUPERSET_FAIL: no armed D1 POI captured")
        print(f"superset: armed D1 POIs={len(d1_pois)}", flush=True)
        ss_start = time.perf_counter()
        superset = superset_scan(menu, d1_pois)
        superset_seconds = round(time.perf_counter() - ss_start, 1)
    elif completions > 0:
        print("superset: skipped (product path produced E completions; "
              "BRANCH_E_SUPERSET=1 forces)", flush=True)

    summary = {
        "RUN": "branch_e_closeout_6m",
        "PROFILE": PROFILE,
        "LOGIC_CHANGED": "NO",
        "SCOPING": "E-only menu tier trigger subset: E kept on DAY only "
                   "(frozen _DAY_TRIGGERS); H4/H1/M15 narrowed to empty "
                   "(E not in frozen _TIER_ADF); no tier injection; "
                   "detection/confirmation TFs and MENU_EXPIRY_BARS frozen",
        "E_TIER_TABLE": {
            tier.name: [t.value for t in tier.trigger_types] for tier in E_TIERS
        },
        "EQH_TOLERANCE_PIPS": EQH_EQL_TOLERANCE,
        "EQH_TOLERANCE_PRICE": TOLERANCE_PRICE,
        "SERIES_HINTS": HINTS,
        "SERIES_HINTS_STATS": dict(hints_stats),
        "SMOKE_BARS": SMOKE_BARS or None,
        "WINDOW_START": WINDOW_START.isoformat(),
        "WINDOW_END_EXCLUSIVE": WINDOW_END.isoformat(),
        "WARMUP_START": WARMUP_START.isoformat(),
        "EXEC_TF": EXEC_TF.name,
        "DETECTION_TFS": [tf.name for tf in DETECTION_TFS],
        "BATCH_EVERY_M15_BARS": BATCH_EVERY_M15_BARS,
        "LOOP_START": loop_start.isoformat(),
        "EXEC_BARS_RUN": getattr(stats, "bars_processed", None),
        "BATCHES": cycle.batches,
        "BATCH_ERRORS": cycle.batch_errors,
        "MENU_ERRORS": cycle.menu_errors,
        "ARMED": {
            "total": len(tap.armed_pois),
            "by_detection_tf": dict(tap.armed_by_det_tf),
        },
        "EPISODES": {
            "total": len(episode_rows),
            "by_tier": dict(episodes_by_tier),
            "by_tier_status": dict(episodes_by_tier_status),
        },
        "E_EVALUATIONS": {
            "trigger_evaluate_calls": tap.evaluations,
            "with_signal": tap.evaluations_with_signal,
        },
        "E_FUNNEL": {
            "completions": completions,
            "distinct_pois_with_completion": len(tap.completion_pois),
            "c3_rejects": len(tap.c3_rejects),
            "c3_rejects_by_poi": dict(c3_by_poi),
            "routes": routes,
            "queue_calls": len(tap.submits),
            "submitted": adapter_counters.get("menu_submitted", len(tap.submits)),
            "one_story_drops": one_story_blocks,
            "one_story_drops_total_all_sources": duplicates_total,
            "session_blocks": session_blocks,
            "other_blocks": dict(other_blocks),
            "placed": placed,
            "fills": fills,
            "unfilled_placements": placed - fills,
        },
        "E_COMPLETIONS_BY_DETECTION_TF": dict(completions_by_det_tf),
        "E_COMPLETIONS_BY_TIER": dict(completions_by_tier),
        "E_COMPLETIONS_BY_SESSION": dict(session_at_completion),
        "E_PEAK_AGES": {
            "peak2_age_min": min(peak_ages) if peak_ages else None,
            "peak2_age_median": _num(_median(peak_ages))
            if peak_ages
            else None,
            "peak2_age_max": max(peak_ages) if peak_ages else None,
        },
        "E_GEOMETRY": geometry_summary,
        "E_ROUTES_IN_SESSION": {
            "routes": routes,
            "in_session_at_route": in_session_routes,
            "in_session_at_submit": in_session_submits,
            "share_pct": round(100.0 * in_session_routes / routes, 1)
            if routes else None,
            "by_session": dict(session_tally),
            "by_utc_hour": dict(sorted(hour_tally.items())),
        },
        "E_ROUTES_BY_TIER": dict(per_tier),
        "TRIGGER_MIX": {"routes": "E", "orders": "E", "fills": "E",
                        "violations": 0},
        "SUPERSET_RUN": superset is not None,
        "SUPERSET_SECONDS": superset_seconds,
        "SUPERSET": (
            {k: v for k, v in superset.items() if not k.startswith("_")}
            if superset is not None else None
        ),
        "MENU_COUNTERS": menu_counters,
        "MENU_RETRY": adapter_counters,
        "STORY_STATS": dict(getattr(adapter, "_story_stats", {}) or {}),
        "SECTION_SECONDS": (
            {label: round(total, 3) for label, total in timer.totals.items()}
            if timer is not None
            else None
        ),
        "SECTION_CALLS": dict(timer.calls) if timer is not None else None,
        "ELAPSED_SECONDS": round(max(time.perf_counter() - started, 1e-9), 1),
    }

    _write_csv(OUT_DIR / "completions.csv", tap.completions)
    _write_csv(OUT_DIR / "c3_rejects.csv", tap.c3_rejects)
    _write_csv(OUT_DIR / "routes.csv", route_rows)
    _write_csv(OUT_DIR / "episodes.csv", episode_rows)
    _write_csv(OUT_DIR / "orders.csv", list(order_book.records))
    _write_csv(OUT_DIR / "fills.csv", list(positions.fills))

    if superset is not None:
        funnel_rows = [
            {"stage": "S0_checked_bar_poi", "pass_count": superset["CHECKED_BAR_POI"]}
        ]
        funnel_rows += [
            {"stage": name, "pass_count": value}
            for name, value in superset["STAGE_PASS"].items()
        ]
        _write_csv(OUT_DIR / "e_gate_funnel.csv", funnel_rows)
        _write_csv(OUT_DIR / "e_near_miss.csv", superset["_near_miss"])
        _write_csv(OUT_DIR / "high_pair_gaps.csv", superset["_gap_rows"])

    artifact_names = [
        "completions.csv",
        "c3_rejects.csv",
        "routes.csv",
        "episodes.csv",
        "orders.csv",
        "fills.csv",
    ]
    if superset is not None:
        artifact_names += ["e_gate_funnel.csv", "e_near_miss.csv",
                           "high_pair_gaps.csv"]
    summary["ARTIFACT_SHA256"] = {
        name: _sha256(OUT_DIR / name) for name in artifact_names
    }
    with (OUT_DIR / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, default=str)

    print(json.dumps(
        {
            "PROFILE": PROFILE,
            "WINDOW": [summary["WINDOW_START"], summary["WINDOW_END_EXCLUSIVE"]],
            "LOOP_START": summary["LOOP_START"],
            "EXEC_BARS_RUN": summary["EXEC_BARS_RUN"],
            "BATCHES": summary["BATCHES"],
            "BATCH_ERRORS": summary["BATCH_ERRORS"],
            "MENU_ERRORS": summary["MENU_ERRORS"],
            "E_TIER_TABLE": summary["E_TIER_TABLE"],
            "E_FUNNEL": summary["E_FUNNEL"],
            "EPISODES": summary["EPISODES"],
            "E_COMPLETIONS_BY_TIER": summary["E_COMPLETIONS_BY_TIER"],
            "E_PEAK_AGES": summary["E_PEAK_AGES"],
            "E_GEOMETRY": summary["E_GEOMETRY"],
            "SUPERSET": summary["SUPERSET"],
            "SERIES_HINTS_STATS": summary["SERIES_HINTS_STATS"],
            "ELAPSED_MIN": round(summary["ELAPSED_SECONDS"] / 60.0, 1),
            "OUT": str(OUT_DIR),
        }, indent=2, default=str,
    ), flush=True)
    print(f"artifacts: {OUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(run())
