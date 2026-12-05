#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BRANCH C CLOSE-OUT — 6-month C-scoped product scan (measurement only).

Lead Architect (2026-11-29): *BRANCH C — RESIDUAL CLOSE-OUT (DEFAULT NO CODE).*
One question: on the PRODUCT menu path over the frozen 6m window, with C1
already shipped, does Trigger C (Ending Diagonal) ever complete, pass C3,
route, submit, survive session / ONE-STORY, place and fill — and if every
route dies, at which frozen gate?

Composition (imported from the frozen product harness, never forked):

    MultiTFProductRuntime.run_batch          -> armed POIs
      -> ProductMenuEngine.register_armed / on_execution_bar
      -> PipelineAdapter.queue_menu_candidate
      -> BacktestRunner (risk -> pending LIMIT -> M2 touch fill -> SL/TP/BE)
      -> BacktestRunner.on_bar

``menu_trade_funnel.MenuCycle`` is reused verbatim as the per-bar driver (the
same reuse as ``product_branch_liveness.py``, ``branch_a_closeout_6m.py`` and
``branch_b_closeout_6m.py``); this script supplies the window, the C-only tier
table, the counters and the artifact writers.

C-ONLY SCOPING (measurement scope, not a strategy change). The frozen tier
table is passed with each tier's ``trigger_types`` narrowed to the triggers it
already admits that are Trigger C. As coded, C is in ``_DAY_TRIGGERS =
tuple(TriggerType)`` but NOT in ``_TIER_ADF`` (A/D/F), so C is admitted ONLY on
the DAY tier (``product_menu_mtf.py:238-254``). The narrowing therefore keeps C
on DAY and removes every other trigger from every tier; it does NOT inject C
onto H4/H1/M15. Injecting C onto the mid tiers is C2's counterfactual (see
``BRANCH_C_DESIGN_LOCK.md`` §2), not the product path, and would be a tier-map
change — banned here.

Consequence, stated honestly: with no other branch competing for a POI's
one-shot menu episode, a C count here can only be >= the same C count inside
the mixed book (B and F can no longer consume a D1 POI before C completes).
The 3m profile is therefore run as a parity check against the recorded
mixed-book C funnel (3 completions / 0 routes, ``BRANCH_C_C1_IMPLEMENT_NOTE.md``
§4-§5) and is expected to contain those same completions plus any episodes F
previously won.

Instrumentation is read-only and restored in ``finally``:

* ``EndingDiagonalTrigger.evaluate`` — every non-None C completion, with the
  full gate geometry (terminal level vs zone band, boundary, completion close,
  terminal age, anchor age);
* ``ProductMenuEngine._candidate`` — C3 in-between rejects (the only place a
  confirmation fails to become a plan), with the completion close;
* ``ProductMenuEngine.register_armed`` — armed POIs by detection TF;
* ``PipelineAdapter.queue_menu_candidate`` — submit instant (UTC) per winner;
* ``PipelineAdapter._duplicate_story`` — ONE-STORY intake drops;
* recording order-book / position-store subclasses persist the production
  ``trigger`` field per placement and per fill.

Window (declared before any count is read, frozen 6m product calendar —
``frozen_funnel_6m_new_contract.py``): M1 load 2025-05-01, exec
2025-06-01 00:00 -> 2025-11-30 23:59 UTC on M5, warm-up untouched. The 3m
profile is the LOCKED Phase-4 calendar used by the branch liveness audit.

Measurement only: no threshold/tier/trigger/TP/SL/risk edits, no C3 / session /
EQH / N change, no `locked_constants` edit, no expectancy/PF/edge claim.

Artifacts (gitignored): 06_RESEARCH/results/branch_c_closeout_6m/
  summary.json, completions.csv, c3_rejects.csv, routes.csv, episodes.csv,
  orders.csv, fills.csv
Reports (committed): 06_RESEARCH/BRANCH_C_STORY_CARD.md,
  06_RESEARCH/BRANCH_C_CLOSEOUT_6M_REPORT.md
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
from smc.config.timeframe import Timeframe  # noqa: E402
from smc.core.candle import Candle  # noqa: E402
from smc.core.enums import Direction, TriggerType  # noqa: E402
from smc.data.resample import resample_ohlcv  # noqa: E402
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
from smc.triggers.base_trigger import atr_band_half_width  # noqa: E402
from smc.triggers.trigger_c_ending_diagonal import (  # noqa: E402
    EndingDiagonalTrigger,
)
from smc.triggers.trigger_expiry import ending_diagonal_anchor  # noqa: E402
from smc.utils.atr import latest_atr  # noqa: E402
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
    # LOCKED Phase-4 3m calendar (branch liveness / BRANCH_C_C1 re-measure) —
    # parity check against the recorded mixed-book C funnel.
    "3m": (
        datetime(2025, 8, 1, tzinfo=timezone.utc),
        datetime(2025, 9, 1, tzinfo=timezone.utc),
        datetime(2025, 12, 1, tzinfo=timezone.utc),
    ),
}
PROFILE = os.environ.get("BRANCH_C_PROFILE", "6m")
if PROFILE not in PROFILES:
    raise SystemExit(f"unknown BRANCH_C_PROFILE={PROFILE!r}")
WARMUP_START, WINDOW_START, WINDOW_END = PROFILES[PROFILE]

OUT_DIR = ROOT / "06_RESEARCH" / "results" / "branch_c_closeout_6m"
_run_env = os.environ.get("BRANCH_C_OUT")
if _run_env:
    OUT_DIR = Path(_run_env) if Path(_run_env).is_absolute() else ROOT / _run_env
if PROFILE != "6m":
    OUT_DIR = OUT_DIR / PROFILE
SMOKE_BARS = int(os.environ.get("BRANCH_C_SMOKE_BARS", "0") or 0)
TIMING = os.environ.get("BRANCH_C_TIMING", "0") == "1"
#: Harness-only perf aid: supply the menu router with the SAME incremental
#: full-prefix artifacts the seek path uses (``SeriesState``), through the
#: documented ``evaluate_at(..., hints=)`` contract (bisect-equivalent to the
#: linear scans, ``trigger_router.py:105-113``). Values are verified against
#: the menu's own ``detect_swings`` output; a mismatch raises, so the
#: optimisation can never silently change a decision. (Copied from the A/B
#: close-out harnesses.)
HINTS = os.environ.get("BRANCH_C_HINTS", "0") == "1"
HINT_CHECK_EVERY = 25  # verify state.swings vs detect_swings every N router calls
SWING_CHECK_EVERY = 200  # verify the incremental swings in ``_swings_for`` too


class HintMismatch(RuntimeError):
    """The incremental state disagreed with the frozen detector — fail loud."""


FEED_TFS = tuple(
    dict.fromkeys(
        tuple(PRODUCT_MENU_DETECTION_TIMEFRAMES)
        + tuple(PRODUCT_MENU_CONFIRMATION_TIMEFRAMES)
    )
)


def _c_subset(tier: MenuTier) -> tuple[TriggerType, ...]:
    """Triggers this tier already admits that are Trigger C (admission map)."""
    return tuple(
        trigger
        for trigger in tier.trigger_types
        if trigger is TriggerType.C_ENDING_DIAGONAL
    )


#: Frozen tiers with the trigger subset narrowed to C (measurement scope).
#: DAY keeps C (it is in ``_DAY_TRIGGERS``); H4/H1/M15 are empty because the
#: frozen ``_TIER_ADF`` does not admit C there. No tier injection.
C_TIERS: tuple[MenuTier, ...] = tuple(
    MenuTier(
        tier.name,
        tier.detection_tf,
        tier.confirmation_tfs,
        tier.expiry_bars,
        _c_subset(tier),
    )
    for tier in PRODUCT_MENU_TIERS
)
assert C_TIERS[0].trigger_types == (TriggerType.C_ENDING_DIAGONAL,), C_TIERS[0]
assert all(not tier.trigger_types for tier in C_TIERS[1:]), C_TIERS[1:]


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
    ``branch_b_closeout_6m.py``.)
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
    """Optional per-section wall-clock accounting (``BRANCH_C_TIMING=1``)."""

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


def _throw_geometry(zone, close, terminal_level, boundary, band, atr) -> dict:
    """Gate geometry of one C completion (report-only; never a decision)."""
    low, high = sorted((float(zone.bottom), float(zone.top)))
    direction = zone.direction
    if direction is Direction.LONG:
        close_outside = float(close) - high
    else:
        close_outside = low - float(close)
    terminal_gap = 0.0 if low <= float(terminal_level) <= high else min(
        abs(float(terminal_level) - low), abs(float(terminal_level) - high)
    )
    if direction is Direction.LONG:
        boundary_gap = float(close) - float(boundary)
        swept = float(terminal_level) < float(boundary)
    else:
        boundary_gap = float(boundary) - float(close)
        swept = float(terminal_level) > float(boundary)
    return {
        "zone_low": _num(low),
        "zone_high": _num(high),
        "zone_height": _num(high - low),
        "close": _num(close),
        "atr14": _num(atr),
        "zone_band_half_width": _num(band),
        "terminal_level": _num(terminal_level),
        "terminal_gap_to_zone": _num(terminal_gap),
        "terminal_gap_atr": _num(terminal_gap / atr) if atr else None,
        "terminal_inside_band": bool(
            float(zone.bottom) - band <= float(terminal_level)
            <= float(zone.top) + band
        ),
        "boundary": _num(boundary),
        "boundary_gap": _num(boundary_gap),
        "boundary_gap_atr": _num(boundary_gap / atr) if atr else None,
        "throw_past_boundary": bool(swept),
        "close_outside": _num(close_outside),
        "close_outside_atr": _num(close_outside / atr) if atr else None,
        "close_inside": bool(low <= float(close) <= high),
    }


class CTap:
    """Read-only counters for the C funnel (restored in ``__exit__``)."""

    def __init__(self, menu: ProductMenuEngine, adapter: PipelineAdapter) -> None:
        self.menu = menu
        self.adapter = adapter
        self.completions: list[dict] = []
        self.completion_pois: set[str] = set()
        self.c3_rejects: list[dict] = []
        self.armed_by_det_tf: Counter = Counter()
        self.armed_pois: set[str] = set()
        self.submits: list[dict] = []
        self.duplicates: list[dict] = []
        self.as_of: datetime | None = None
        self._orig = []

    def __enter__(self) -> "CTap":
        # 1. C completions (never alters the return value).
        original_evaluate = EndingDiagonalTrigger.evaluate
        self._orig.append(("evaluate", EndingDiagonalTrigger, original_evaluate))

        def tapped_evaluate(trigger_self, context):
            signal = original_evaluate(trigger_self, context)
            if signal is not None:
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
                terminal_index = data.get("terminal_index")
                anchor = data.get("known_at")
                if anchor is None:
                    swings = getattr(context, "swings", None) or ()
                    anchor = ending_diagonal_anchor(
                        terminal_index, swings[-1].timeframe
                    )
                geometry: dict = {}
                # The stop reference IS ``diagonal.terminal_level`` (see
                # trigger_c_ending_diagonal: stop = Wave-5 terminal extreme);
                # ``data`` carries only indices, so read it from the signal.
                terminal_level = getattr(signal, "stop_reference", None)
                boundary = data.get("boundary")
                if (
                    zone is not None
                    and bar is not None
                    and terminal_level is not None
                    and boundary is not None
                ):
                    atr_value = None
                    band = 0.0
                    try:
                        atr_value = latest_atr(candles[: idx + 1], 14)
                        band = atr_band_half_width(candles, idx)
                    except (ValueError, IndexError, TypeError):
                        atr_value = None
                    if atr_value:
                        geometry = _throw_geometry(
                            zone,
                            bar.close,
                            float(terminal_level),
                            boundary,
                            band,
                            float(atr_value),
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
                        "terminal_index": terminal_index,
                        "known_at": anchor,
                        "terminal_age_at_completion": (
                            idx - terminal_index
                            if isinstance(idx, int) and isinstance(terminal_index, int)
                            else None
                        ),
                        "bars_after_anchor": (
                            idx - anchor
                            if isinstance(idx, int) and isinstance(anchor, int)
                            else None
                        ),
                        "converging": data.get("converging"),
                        **geometry,
                    }
                )
            return signal

        EndingDiagonalTrigger.evaluate = tapped_evaluate  # type: ignore[assignment]

        # 2. C3 in-between rejects at the single menu choke point.
        original_candidate = self.menu._candidate

        def tapped_candidate(
            episode, route, tf, *, window_end_ts=None,
            window_end_bar_index=None,
        ):
            out = original_candidate(
                episode,
                route,
                tf,
                window_end_ts=window_end_ts,
                window_end_bar_index=window_end_bar_index,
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
        EndingDiagonalTrigger.evaluate = self._orig[0][2]  # type: ignore[assignment]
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
    print("BRANCH C CLOSE-OUT — 6m C-scoped product scan (measurement only)",
          flush=True)
    print(f"profile={PROFILE} exec {WINDOW_START.date()}..{WINDOW_END.date()} "
          f"(M5) warmup {WARMUP_START.date()}", flush=True)
    print("C-only tier trigger subset (C kept on DAY only; no tier injection); "
          "no C3/session/EQH/N/threshold/trigger/risk edits. "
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
    menu = ProductMenuEngine(symbol="XAUUSD", tiers=C_TIERS)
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
    with CTap(menu, adapter) as tap:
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

    # ---- episode ledger (per tier, so mid-tier expiries are not read as C
    #      deaths: those tiers admit no C trigger in this book) ----------- #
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

    # ---- route rows (one per menu winner = one C confirmation plan) ---- #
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

    # ---- fail-loud trigger mix (C-only book) --------------------------- #
    violations: list[tuple] = []
    for row in route_rows:
        if row["trigger"] != "C":
            violations.append(("route", row["poi_id"], row["trigger"]))
    for record in order_book.records:
        if record.get("trigger") != "C":
            violations.append(("order", record.get("poi_id"), record.get("trigger")))
    for fill in positions.fills:
        if fill.get("trigger") != "C":
            violations.append(("fill", fill.get("poi_id"), fill.get("trigger")))
    if violations:
        raise SystemExit(
            f"TRIGGER_MIX_VIOLATION: {violations[:10]} "
            f"({len(violations)} rows) — C-only book must be 100% C"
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
    terminal_ages = [
        row["terminal_age_at_completion"] for row in tap.completions
        if row.get("terminal_age_at_completion") is not None
    ]
    anchor_lags = [
        row["bars_after_anchor"] for row in tap.completions
        if row.get("bars_after_anchor") is not None
    ]

    close_outside = [
        row["close_outside"] for row in tap.completions
        if row.get("close_outside") is not None
    ]
    terminal_gaps = [
        row["terminal_gap_atr"] for row in tap.completions
        if row.get("terminal_gap_atr") is not None
    ]
    geometry_summary = {
        "completions_with_geometry": sum(
            1 for row in tap.completions if row.get("zone_low") is not None
        ),
        "close_inside_zone": sum(
            1 for row in tap.completions if row.get("close_inside")
        ),
        "close_outside_min": _num(min(close_outside)) if close_outside else None,
        "close_outside_median": _num(_median(close_outside))
        if close_outside
        else None,
        "close_outside_max": _num(max(close_outside)) if close_outside else None,
        "terminal_inside_band": sum(
            1 for row in tap.completions if row.get("terminal_inside_band")
        ),
        "terminal_gap_atr_median": _num(_median(terminal_gaps))
        if terminal_gaps
        else None,
        "throw_past_boundary": sum(
            1 for row in tap.completions if row.get("throw_past_boundary")
        ),
    }

    summary = {
        "RUN": "branch_c_closeout_6m",
        "PROFILE": PROFILE,
        "LOGIC_CHANGED": "NO",
        "SCOPING": "C-only menu tier trigger subset: C kept on DAY only "
                   "(frozen _DAY_TRIGGERS); H4/H1/M15 narrowed to empty "
                   "(C not in frozen _TIER_ADF); no tier injection; "
                   "detection/confirmation TFs and MENU_EXPIRY_BARS frozen; "
                   "C1 anchor as shipped (2026-11-28)",
        "C_TIER_TABLE": {
            tier.name: [t.value for t in tier.trigger_types] for tier in C_TIERS
        },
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
        "C_FUNNEL": {
            "completions": completions,
            "distinct_pois_with_completion": len(tap.completion_pois),
            "c3_rejects": len(tap.c3_rejects),
            "c3_rejects_by_poi": dict(c3_by_poi),
            "routes": routes,
            # ``queue_calls`` = every winner handed to the adapter (incl. the
            # ones ONE-STORY drops); ``submitted`` = the adapter's
            # ``menu_submitted`` counter, i.e. winners that reached the risk
            # seam. Same convention as the A/B close-out reports.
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
        "C_COMPLETIONS_BY_DETECTION_TF": dict(completions_by_det_tf),
        "C_COMPLETIONS_BY_TIER": dict(completions_by_tier),
        "C_COMPLETIONS_BY_SESSION": dict(session_at_completion),
        "C_COMPLETION_AGES": {
            "terminal_age_min": min(terminal_ages) if terminal_ages else None,
            "terminal_age_median": _num(_median(terminal_ages))
            if terminal_ages
            else None,
            "terminal_age_max": max(terminal_ages) if terminal_ages else None,
            "bars_after_anchor_min": min(anchor_lags) if anchor_lags else None,
            "bars_after_anchor_median": _num(_median(anchor_lags))
            if anchor_lags
            else None,
            "bars_after_anchor_max": max(anchor_lags) if anchor_lags else None,
        },
        "C_C3_GEOMETRY": geometry_summary,
        "C_ROUTES_IN_SESSION": {
            "routes": routes,
            "in_session_at_route": in_session_routes,
            "in_session_at_submit": in_session_submits,
            "share_pct": round(100.0 * in_session_routes / routes, 1) if routes else None,
            "by_session": dict(session_tally),
            "by_utc_hour": dict(sorted(hour_tally.items())),
        },
        "C_ROUTES_BY_TIER": dict(per_tier),
        "TRIGGER_MIX": {"routes": "C", "orders": "C", "fills": "C",
                        "violations": 0},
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

    with (OUT_DIR / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, default=str)

    _write_csv(OUT_DIR / "completions.csv", tap.completions)
    _write_csv(OUT_DIR / "c3_rejects.csv", tap.c3_rejects)
    _write_csv(OUT_DIR / "routes.csv", route_rows)
    _write_csv(OUT_DIR / "episodes.csv", episode_rows)
    _write_csv(OUT_DIR / "orders.csv", list(order_book.records))
    _write_csv(OUT_DIR / "fills.csv", list(positions.fills))

    summary["ARTIFACT_SHA256"] = {
        name: _sha256(OUT_DIR / name)
        for name in (
            "completions.csv",
            "c3_rejects.csv",
            "routes.csv",
            "episodes.csv",
            "orders.csv",
            "fills.csv",
        )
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
            "C_TIER_TABLE": summary["C_TIER_TABLE"],
            "C_FUNNEL": summary["C_FUNNEL"],
            "EPISODES": summary["EPISODES"],
            "C_COMPLETIONS_BY_TIER": summary["C_COMPLETIONS_BY_TIER"],
            "C_COMPLETION_AGES": summary["C_COMPLETION_AGES"],
            "C_C3_GEOMETRY": summary["C_C3_GEOMETRY"],
            "C_ROUTES_IN_SESSION": summary["C_ROUTES_IN_SESSION"],
            "C_ROUTES_BY_TIER": summary["C_ROUTES_BY_TIER"],
            "SERIES_HINTS_STATS": summary["SERIES_HINTS_STATS"],
            "ELAPSED_MIN": round(summary["ELAPSED_SECONDS"] / 60.0, 1),
            "OUT": str(OUT_DIR),
        }, indent=2, default=str,
    ), flush=True)
    print(f"artifacts: {OUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(run())
