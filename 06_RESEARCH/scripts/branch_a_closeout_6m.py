#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""BRANCH A CLOSE-OUT — 6-month A-scoped product scan (measurement only).

Lead Architect (2026-11-28): *BRANCH A — CLOSE-OUT: story card + 6m product
scan + verdict.* One question: on the PRODUCT menu path over the frozen 6m
window, what happens to every Trigger A confirmation — completion → C3 →
route → submit → session gate / ONE-STORY → place → fill — and is a session
block at the single submission a COMPOSITION gap relative to "A confirmed"?

Composition (imported from the frozen product harness, never forked):

    MultiTFProductRuntime.run_batch          -> armed POIs
      -> ProductMenuEngine.register_armed / on_execution_bar
      -> PipelineAdapter.queue_menu_candidate
      -> BacktestRunner (risk -> pending LIMIT -> M2 touch fill -> SL/TP/BE)
      -> BacktestRunner.on_bar

``menu_trade_funnel.MenuCycle`` is reused verbatim as the per-bar driver (the
same reuse as ``product_branch_liveness.py``); this script supplies the window,
the A-only tier table, the counters and the artifact writers.

A-ONLY SCOPING (measurement scope, not a strategy change). ``ProductMenuEngine``
accepts an injected tier table (instance-scoped, built exactly for parallel
books). This harness passes the frozen ``PRODUCT_MENU_TIERS`` with each tier's
``trigger_types`` narrowed to ``TriggerType.A_CHOCH`` — same detection TFs,
same confirmation TFs, same ``MENU_EXPIRY_BARS``, same sweep/arm/state rules.
Nothing inside ``04_SRC`` is patched and no constant is edited. Consequence,
stated honestly: other triggers no longer compete for the story ledger, so an
A count here can only be >= the same A count inside the mixed book. The 3m
profile is therefore run as a parity check against the recorded mixed-book
liveness run (A: 9 completions / 3 routes / 2 session / 1 ONE-STORY).

Instrumentation is read-only and restored in ``finally``:

* ``ChochReversalTrigger.evaluate`` — every non-None A completion the router
  observed (detection TF, confirmation TF, POI, bar close instant);
* ``ProductMenuEngine._candidate`` — C3 in-between rejects (the only place a
  confirmation fails to become a plan);
* ``ProductMenuEngine.register_armed`` — armed POIs by detection TF;
* ``PipelineAdapter.queue_menu_candidate`` — submit instant (UTC) per winner;
* ``PipelineAdapter._duplicate_story`` — ONE-STORY intake drops (direct count
  per trigger, so this is measured, not inferred by elimination);
* recording order-book / position-store subclasses persist the production
  ``trigger`` field per placement and per fill.

Window (declared before any count is read, frozen 6m product calendar —
``frozen_funnel_6m_new_contract.py``): M1 load 2025-05-01, exec
2025-06-01 00:00 -> 2025-11-30 23:59 UTC on M5, warm-up untouched. The 3m
profile is the LOCKED Phase-4 calendar used by the branch liveness audit.

Measurement only: no threshold/tier/trigger/TP/SL/risk edits, no §2 hour
rewrite, no CHOCH/EQH/C3/zone change, no `locked_constants` edit, no
expectancy/PF/edge claim.

Artifacts (gitignored): 06_RESEARCH/results/branch_a_closeout_6m/
  summary.json, completions.csv, routes.csv, orders.csv, fills.csv, run.log
Reports (committed): 06_RESEARCH/BRANCH_A_STORY_CARD.md,
  06_RESEARCH/BRANCH_A_CLOSEOUT_6M_REPORT.md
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
from smc.core.enums import TriggerType  # noqa: E402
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
from smc.triggers.trigger_a_choch import ChochReversalTrigger  # noqa: E402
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
    # LOCKED Phase-4 3m calendar (branch liveness / BRANCH_A_ROOT_CAUSE) —
    # parity check against the recorded mixed-book A funnel.
    "3m": (
        datetime(2025, 8, 1, tzinfo=timezone.utc),
        datetime(2025, 9, 1, tzinfo=timezone.utc),
        datetime(2025, 12, 1, tzinfo=timezone.utc),
    ),
}
PROFILE = os.environ.get("BRANCH_A_PROFILE", "6m")
if PROFILE not in PROFILES:
    raise SystemExit(f"unknown BRANCH_A_PROFILE={PROFILE!r}")
WARMUP_START, WINDOW_START, WINDOW_END = PROFILES[PROFILE]

OUT_DIR = ROOT / "06_RESEARCH" / "results" / "branch_a_closeout_6m"
_run_env = os.environ.get("BRANCH_A_OUT")
if _run_env:
    OUT_DIR = Path(_run_env) if Path(_run_env).is_absolute() else ROOT / _run_env
if PROFILE != "6m":
    OUT_DIR = OUT_DIR / PROFILE
SMOKE_BARS = int(os.environ.get("BRANCH_A_SMOKE_BARS", "0") or 0)
TIMING = os.environ.get("BRANCH_A_TIMING", "0") == "1"
#: Harness-only perf aid for the 6m window: memoise the CHOCH classifier's
#: PURE mirrored-series helpers. Production is never patched on disk; the
#: originals are restored in ``finally``. Decision-identity is proven by an
#: A/B run (same window, memo off/on) before any reported number is used.
MEMO = os.environ.get("BRANCH_A_MEMO", "0") == "1"
MEMO_MIN_CANDLES = 64  # tiny per-swing lists are cheaper to rebuild than to key
#: Harness-only perf aid: supply the menu router with the SAME incremental
#: full-prefix artifacts the seek path uses (``SeriesState``), through the
#: documented ``evaluate_at(..., hints=)`` contract (bisect-equivalent to the
#: linear scans, ``trigger_router.py:105-113``). Values are verified against
#: the menu's own ``detect_swings`` output; a mismatch disables the hints and
#: is counted, so it can never silently change a decision.
HINTS = os.environ.get("BRANCH_A_HINTS", "0") == "1"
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

#: Frozen tiers with the trigger subset narrowed to A (measurement scope).
A_TIERS: tuple[MenuTier, ...] = tuple(
    MenuTier(
        tier.name,
        tier.detection_tf,
        tier.confirmation_tfs,
        tier.expiry_bars,
        (TriggerType.A_CHOCH,),
    )
    for tier in PRODUCT_MENU_TIERS
)


def _close_ts(bar: Candle) -> datetime:
    return bar.timestamp + timedelta(minutes=bar.timeframe.minutes)


def _engine_bar_end(menu, episode) -> datetime | None:
    """Close of the detection bar at ``sweep_index + expiry_bars`` (engine rule).

    A-P1 read-only twin of ``ProductMenuEngine._window_end_ts`` that does not
    answer ``None`` merely because the bar had not closed when the candidate
    was built — by export time the replay has consumed the whole frame, so the
    bar is in the engine's series if it exists at all. ``None`` here means the
    loaded detection series genuinely ends before the window's last bar.
    """
    if menu is None or episode is None:
        return None
    try:
        det = menu._series[episode.tier.detection_tf]
        end_index = episode.sweep_index + episode.tier.expiry_bars
    except (AttributeError, KeyError, TypeError):
        return None
    if isinstance(end_index, int) and 0 <= end_index < len(det):
        return _close_ts(det[end_index])
    return None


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


class RecordingPositionStore(mtf.CountingPositionStore):
    """Position store that also records the originating trigger per fill."""

    def open(self, **kwargs):
        position = super().open(**kwargs)
        self.fills[-1]["trigger"] = _letter(getattr(position, "trigger", None))
        self.fills[-1]["detection_tf"] = _tf_name(
            getattr(position, "detection_tf", None)
        )
        return position


def install_inversion_memo():
    """Memoise ``_invert_candles`` / ``_invert_swings`` (pure functions).

    The frozen menu router builds a ``TriggerContext`` WITHOUT the adapter's
    incremental hints (``SeriesState``), so ``classify_choch_at`` mirrors the
    whole confirmation series — and every swing in it — on each evaluation.
    On a 6-month M1 confirmation series that is ~20M redundant candle copies.
    The two helpers are pure functions of their input list, and the menu's
    series are append-only, so keying on ``(id(list), len(list))`` is
    value-identical. Caches are cleared when small to bound memory; the inner
    per-swing 1-candle lists are left to the original (cheaper to build).
    Returns a restore callback.
    """
    from smc.poi import choch_classifier as choch

    original_candles = choch._invert_candles
    original_swings = choch._invert_swings
    candle_cache: dict = {}
    swing_cache: dict = {}

    def memo_candles(candles):
        if len(candles) <= MEMO_MIN_CANDLES:
            return original_candles(candles)
        key = (id(candles), len(candles))
        hit = candle_cache.get(key)
        if hit is None:
            if len(candle_cache) > 8:
                candle_cache.clear()
            hit = candle_cache[key] = original_candles(candles)
        return hit

    def memo_swings(swings):
        key = (id(swings), len(swings))
        hit = swing_cache.get(key)
        if hit is None:
            if len(swing_cache) > 16:
                swing_cache.clear()
            # Build from the ORIGINAL candles helper (no recursion through
            # the memo's small-list bypass).
            choch._invert_candles = original_candles
            try:
                hit = swing_cache[key] = original_swings(swings)
            finally:
                choch._invert_candles = memo_candles
        return hit

    choch._invert_candles = memo_candles
    choch._invert_swings = memo_swings

    def restore() -> None:
        choch._invert_candles = original_candles
        choch._invert_swings = original_swings

    return restore


def install_series_hints(menu: ProductMenuEngine):
    """Feed ``TriggerRouter.evaluate_at`` the incremental prefix artifacts.

    The frozen menu router builds a bare ``TriggerContext``, so every A
    evaluation re-derives Wilder ATR, the mirrored candles/swings and the
    sorted swing index from scratch — O(series) per evaluation, which is what
    makes a 6-month replay take hours. ``evaluate_at`` already accepts the
    production Phase-C contract (``evaluation_candles`` / ``evaluation_swings``
    / ``hints``), documented as value-identical to the in-place rebuilds.

    Harness-only: one ``SeriesState`` per confirmation series (keyed by list
    identity), extended in bar order exactly as the seek adapter extends it.
    Every ``HINT_CHECK_EVERY`` calls the state's swings are compared with the
    menu's own ``detect_swings`` result; any mismatch (or a series that is not
    append-only) permanently disables the hints and is counted, so the
    optimisation can never silently change a decision.
    """
    from smc.backtest.series_state import SeriesState
    from smc.triggers.trigger_router import TriggerRouter

    original = TriggerRouter.evaluate_at
    original_swings_for = menu._swings_for
    states: dict = {}
    tf_states: dict = {}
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
            tf_states[tf] = entry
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
        """Return the state's incrementally maintained swings for ``ctf``.

        Same list ``detect_swings(series, ctf)`` would produce (sampled and
        fail-loud verified); removes the O(series) rebuild that the frozen
        menu performs on every new bar while an episode is live. Installed on
        the INSTANCE, so ``self`` is the closed-over ``menu``.
        """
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
    """Optional per-section wall-clock accounting (``BRANCH_A_TIMING=1``).

    Measurement only: wraps three call boundaries with a perf_counter, adds
    nothing to any decision, restores the originals on exit. Used to explain
    the documented menu-path cost growth honestly instead of as folklore.
    """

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


class ATap:
    """Read-only counters for the A funnel (restored in ``__exit__``)."""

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
        # A-P1 forensics: the episode behind each bridged winner, so the
        # bar-counted window end can be read from the engine's own detection
        # series at export time (no offline re-derivation).
        self.winner_episodes: dict = {}
        self.winner_stamp_arg: dict = {}
        self.as_of: datetime | None = None
        self._orig = []

    def __enter__(self) -> "ATap":
        # 1. A completions (never alters the return value).
        original_evaluate = ChochReversalTrigger.evaluate
        self._orig.append(("evaluate", ChochReversalTrigger, original_evaluate))

        def tapped_evaluate(trigger_self, context):
            signal = original_evaluate(trigger_self, context)
            if signal is not None:
                poi = getattr(context, "poi", None)
                zone = getattr(poi, "zone", None)
                candles = getattr(context, "candles", None) or ()
                idx = getattr(context, "bar_index", None)
                bar = candles[idx] if isinstance(idx, int) and 0 <= idx < len(candles) else None
                close_at = _close_ts(bar) if bar is not None else None
                poi_id = getattr(poi, "id", None)
                if poi_id is not None:
                    self.completion_pois.add(str(poi_id))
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
                        "entry_price": getattr(signal, "entry_price", None),
                        "stop_reference": getattr(signal, "stop_reference", None),
                        "completion_index": getattr(signal, "completion_index", None),
                        "rule": (getattr(signal, "data", None) or {}).get("rule"),
                    }
                )
            return signal

        ChochReversalTrigger.evaluate = tapped_evaluate  # type: ignore[assignment]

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
            if out is not None:
                # A-P1: remember what the engine stamped and which episode it
                # stamped it for (read-only capture; nothing is mutated).
                # Keyed by the candidate OBJECT the engine returned — that is
                # the object the funnel stores as ``winner["candidate"]``.
                # ``route.route_id`` is not the winner id (the bridge builds
                # ``<poi>:<trigger>@<bar>`` later), so it cannot key this join.
                self.winner_episodes[id(out)] = episode
                self.winner_stamp_arg[id(out)] = window_end_ts
            if out is None:
                self.c3_rejects.append(
                    {
                        "poi_id": getattr(episode, "poi_id", None),
                        "tier": getattr(getattr(episode, "tier", None), "name", None),
                        "confirmation_tf": _tf_name(tf),
                        "trigger": _letter(
                            getattr(getattr(route, "signal", None), "trigger", None)
                        ),
                        "at": self.as_of.isoformat() if self.as_of else None,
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
            # A-P1 forensics (measure only): the F7 retry bound the adapter
            # actually stores for this confirmation. ``_menu_deadline`` is a
            # pure read of the candidate's own stamp; nothing is mutated.
            try:
                deadline = self.adapter._menu_deadline(candidate)
            except Exception:  # pragma: no cover - never alter the run
                deadline = None
            self.submits.append(
                {
                    "poi_id": poi_id,
                    "deadline": deadline.isoformat() if deadline else None,
                    "route_id": getattr(candidate, "route_id", None),
                    "trigger": _letter(getattr(candidate, "trigger", None)),
                    "direction": _letter(getattr(candidate, "direction", None)),
                    "entry_price": getattr(candidate, "entry_price", None),
                    "sl_price": getattr(candidate, "sl_price", None),
                    "tp_price": getattr(candidate, "tp_price", None),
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
        ChochReversalTrigger.evaluate = self._orig[0][2]  # type: ignore[assignment]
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
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_PATH.exists():
        raise SystemExit(f"DATA_GAP: missing {DATA_PATH}")
    started = time.perf_counter()

    print("=" * 78, flush=True)
    print("BRANCH A CLOSE-OUT — 6m A-scoped product scan (measurement only)",
          flush=True)
    print(f"profile={PROFILE} exec {WINDOW_START.date()}..{WINDOW_END.date()} "
          f"(M5) warmup {WARMUP_START.date()}", flush=True)
    print("A-only tier trigger subset; no threshold/tier/trigger/risk edits. "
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
    menu = ProductMenuEngine(symbol="XAUUSD", tiers=A_TIERS)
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
    restore_memo = install_inversion_memo() if MEMO else None
    hints_restore, hints_stats = (
        install_series_hints(menu) if HINTS else (None, Counter())
    )
    with ATap(menu, adapter) as tap:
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
    if restore_memo is not None:
        restore_memo()
    if timer is not None:
        timer.__exit__()
    result = runner.result()
    menu_counters = menu.counters()
    adapter_counters = adapter.menu_counters()

    # ---- route rows (one per menu winner = one A confirmation plan) ---- #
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
        episode = tap.winner_episodes.get(id(candidate))
        if episode is None:
            # Fail loud: an unkeyed winner would silently export empty window
            # ends, which is exactly the artefact gap A-P1 exists to close.
            raise SystemExit(
                f"FAIL LOUD: no episode captured for winner {winner.get('route_id')!r}"
            )
        bar_end = _engine_bar_end(tap.menu, episode)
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
                "direction": _letter(getattr(candidate, "direction", None)),
                "entry_price": getattr(candidate, "entry_price", None),
                "sl_price": getattr(candidate, "sl_price", None),
                "tp_price": getattr(candidate, "tp_price", None),
                "t_arm": stamp.get("armed_ts"),
                "t_sweep": stamp.get("sweep_ts"),
                # A-P1 forensics: the stamp the engine wrote at candidate-build
                # time (real bar close when it existed, else the nominal
                # wall-clock projection). Exported verbatim, never re-derived.
                "window_end_ts_stamped": stamp.get("window_end_ts"),
                "sweep_index": getattr(episode, "sweep_index", None),
                "window_end_ts_bar": bar_end.isoformat() if bar_end else None,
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
        row["t_deadline_adapter"] = submit.get("deadline") if submit else None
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

    # ---- completions that never became a route (C3 or losing TF) ------ #
    c3_by_poi = Counter(str(row["poi_id"]) for row in tap.c3_rejects)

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

    summary = {
        "RUN": "branch_a_closeout_6m",
        "PROFILE": PROFILE,
        "LOGIC_CHANGED": "NO",
        "SCOPING": "A-only menu tier trigger subset (A_CHOCH); "
                   "detection/confirmation TFs and MENU_EXPIRY_BARS frozen",
        "INVERSION_MEMO": MEMO,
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
        "A_FUNNEL": {
            "completions": completions,
            "distinct_pois_with_completion": len(tap.completion_pois),
            "c3_rejects": len(tap.c3_rejects),
            "c3_rejects_by_poi": dict(c3_by_poi),
            "routes": routes,
            "submitted": len(tap.submits),
            "one_story_drops": one_story_blocks,
            "one_story_drops_total_all_sources": duplicates_total,
            "session_blocks": session_blocks,
            "other_blocks": dict(other_blocks),
            "placed": placed,
            "fills": fills,
            "unfilled_placements": placed - fills,
        },
        "A_ROUTES_IN_SESSION": {
            "routes": routes,
            "in_session_at_route": in_session_routes,
            "in_session_at_submit": in_session_submits,
            "share_pct": round(100.0 * in_session_routes / routes, 1) if routes else None,
            "by_session": dict(session_tally),
            "by_utc_hour": dict(sorted(hour_tally.items())),
        },
        "A_ROUTES_BY_TIER": dict(per_tier),
        "A_COMPLETIONS_BY_TIER": dict(completions_by_tier),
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
    _write_csv(OUT_DIR / "routes.csv", route_rows)
    _write_csv(OUT_DIR / "orders.csv", list(order_book.records))
    _write_csv(OUT_DIR / "fills.csv", list(positions.fills))

    summary["ARTIFACT_SHA256"] = {
        name: _sha256(OUT_DIR / name)
        for name in ("completions.csv", "routes.csv", "orders.csv", "fills.csv")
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
            "A_FUNNEL": summary["A_FUNNEL"],
            "A_ROUTES_IN_SESSION": summary["A_ROUTES_IN_SESSION"],
            "A_ROUTES_BY_TIER": summary["A_ROUTES_BY_TIER"],
            "ELAPSED_MIN": round(summary["ELAPSED_SECONDS"] / 60.0, 1),
            "OUT": str(OUT_DIR),
        }, indent=2, default=str,
    ), flush=True)
    print(f"artifacts: {OUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(run())
