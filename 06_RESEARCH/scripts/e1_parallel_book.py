#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E1 — E-OWNED PARALLEL BOOK (Hybrid confirmation, research only).

Implements ``06_RESEARCH/E_HYBRID_DESIGN.md`` §5.2 (option E1, accepted):
Trigger E completes only as the confirmation of an already-armed, already-
swept D1 POI, inside the frozen product chain —

    MultiTFProductRuntime.run_batch        -> armed D1 POIs (thesis owner)
      -> ProductMenuEngine.register_armed  -> one-shot episode on the R2 sweep
      -> DAY tier (E only) on H1           -> from_bar >= sweep anchor,
                                              completion >= knowable_at
      -> C3 in-between / ONE-STORY / session / R7 / R7-O1
      -> BacktestRunner                    -> LIMIT place -> M2 fill

WHAT IS *NOT* CHANGED (hard bans, asserted in the run):

* ``PRODUCT_MENU_TIERS`` / ``_DAY_TRIGGERS`` / ``_TIER_ADF`` are untouched —
  the book is an instance-scoped ``tiers=`` injection
  (``research_books.e_research_tiers``), so the product default never
  evaluates E-only ordering (``PRODUCT_DEFAULT_E: NO``).
* ``MENU_EXPIRY_BARS`` (20 detection bars, O3) and E's own 15-bar expiry from
  ``completion_index`` stay two separate clocks.
* C3, EQH 4.5, RSI 14, the 0.5xATR band, ``N = 5``, session, ONE-STORY, risk
  and ``plan_stop_valid`` / ``SKIP_PLACE_THROUGH_STOP`` (R7-O1) are the shared
  production path, read not re-tuned. ``locked_constants`` is imported only.

M1–M7 EVIDENCE (design §6.2)

    M1 deterministic dual run     E1_RUN=run1 then run2, then
                                 ``e1_compare_runs.py`` (funnel + artifact sha)
    M2 funnel arithmetic          ``research_books.assert_funnel_closes``
    M3 zero pre-anchor completions``HybridBookAudit.assert_no_pre_anchor``
    M4 per-completion metadata    completions.csv (peak1/peak2/knowable_at,
                                  C3 outcome, refusal token)
    M5 first-zero gate named      funnel.csv + summary FIRST_ZERO_GATE
    M6 no rule widened            constants diff asserted empty; tier table
                                  echoed; product default asserted unchanged
    M7 O3 / R7-O1 parity          guard counters (estimated deadlines 0,
                                  through-stop placements 0)

Window (pre-registered, unchanged): exec 2025-06-01 → 2025-11-30 UTC, warm-up
2025-05-01, M5, 12 h detection batches — the frozen 6m of every E artefact.

Artifacts (gitignored): ``06_RESEARCH/results/e1_parallel_book/<run>/``
    summary.json, completions.csv, routes.csv, episodes.csv, orders.csv,
    fills.csv, funnel.csv

Usage:
    E1_RUN=run1 python 06_RESEARCH/scripts/e1_parallel_book.py
    E1_RUN=run2 python 06_RESEARCH/scripts/e1_parallel_book.py
    python 06_RESEARCH/scripts/e1_compare_runs.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import time
from collections import Counter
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
    MENU_EXPIRY_BARS,
    PRODUCT_MENU_CONFIRMATION_TIMEFRAMES,
    PRODUCT_MENU_DETECTION_TIMEFRAMES,
    PRODUCT_MENU_TIERS,
    ProductMenuEngine,
)
from smc.orchestration.research_books import (  # noqa: E402
    FUNNEL_STAGES,
    HybridBookAudit,
    assert_funnel_closes,
    e_research_tiers,
    first_zero_stage,
    product_default_unchanged,
)
from smc.risk.fill_regime_policy import SKIP_PLACE_THROUGH_STOP  # noqa: E402
from smc.risk.risk_engine import RiskEngine  # noqa: E402
from smc.triggers.trigger_e_rsi_divergence import RsiDivergenceTrigger  # noqa: E402
from smc.triggers.trigger_expiry import window_bars_for  # noqa: E402
from smc.utils.timestamps import detect_session, to_utc  # noqa: E402

# The frozen product composition (imported, never forked).
import menu_trade_funnel as mtf  # noqa: E402
from plan_complement_ledger import load_m1  # noqa: E402

DETECTION_TFS = [Timeframe.D1, Timeframe.H4, Timeframe.H1, Timeframe.M15]
EXEC_TF = Timeframe.M5
DATA_PATH = ROOT / "07_DATA" / "XAUUSD_M1.parquet"
BATCH_EVERY_M15_BARS = 48  # frozen plan-complement cadence (12 h)

#: W1 — the frozen 6m window (pre-registered; never re-picked after a count).
WARMUP_START = datetime(2025, 5, 1, tzinfo=timezone.utc)
WINDOW_START = datetime(2025, 6, 1, tzinfo=timezone.utc)
WINDOW_END = datetime(2025, 12, 1, tzinfo=timezone.utc)

RUN_TAG = os.environ.get("E1_RUN", "run1")
OUT_DIR = ROOT / "06_RESEARCH" / "results" / "e1_parallel_book" / RUN_TAG
SMOKE_BARS = int(os.environ.get("E1_SMOKE_BARS", "0") or 0)
#: Harness-only perf aid, the SAME one every A/B/C/E close-out used: feed
#: ``TriggerRouter.evaluate_at`` the incremental prefix artifacts (``SeriesState``)
#: through the documented ``evaluate_at(..., hints=)`` contract, which is
#: value-identical to the in-place rebuilds. Verification is fail-loud, so the
#: optimisation can never silently change a decision.
HINTS = os.environ.get("E1_HINTS", "1") == "1"
HINT_CHECK_EVERY = 25
SWING_CHECK_EVERY = 200

FEED_TFS = tuple(
    dict.fromkeys(
        tuple(PRODUCT_MENU_DETECTION_TIMEFRAMES)
        + tuple(PRODUCT_MENU_CONFIRMATION_TIMEFRAMES)
    )
)

#: E-owned tier table (DAY → E only; mid tiers narrowed to empty, because the
#: frozen ``_TIER_ADF`` does not admit E there). Instance injection only.
E_TIERS = e_research_tiers()

assert E_TIERS[0].trigger_types == (TriggerType.E_RSI_DIVERGENCE,), E_TIERS[0]
assert all(not tier.trigger_types for tier in E_TIERS[1:]), E_TIERS[1:]
assert E_TIERS[0].detection_tf is Timeframe.D1
assert tuple(E_TIERS[0].confirmation_tfs) == (Timeframe.H1,)
assert all(
    tier.expiry_bars == MENU_EXPIRY_BARS for tier in E_TIERS
), "O3 window length must be the frozen 20 detection bars"


def _close_ts(bar: Candle) -> datetime:
    return bar.timestamp + timedelta(minutes=bar.timeframe.minutes)


def _tf_name(tf) -> str | None:
    return getattr(tf, "name", None) or (str(tf) if tf is not None else None)


def _letter(value) -> str | None:
    if value is None:
        return None
    return getattr(value, "value", None) or str(value)


def _num(value):
    if value is None:
        return None
    try:
        return round(float(value), 6)
    except (TypeError, ValueError):
        return value


def _session_name(value) -> str:
    if value is None:
        return "none"
    session = detect_session(to_utc(value))
    return session.value if session is not None else "none"


class RecordingPositionStore(mtf.CountingPositionStore):
    """Position store that also records the originating trigger per fill."""

    def open(self, **kwargs):
        position = super().open(**kwargs)
        self.fills[-1]["trigger"] = _letter(getattr(position, "trigger", None))
        return position


class E1Tap:
    """Read-only taps for the E book's funnel (restored in ``__exit__``)."""

    def __init__(self, menu: ProductMenuEngine, adapter: PipelineAdapter) -> None:
        self.menu = menu
        self.adapter = adapter
        self.audit = HybridBookAudit()
        self.c3_rejects: list[dict] = []
        self.submits: list[dict] = []
        self.duplicates: list[dict] = []
        self.armed_pois: set[str] = set()
        self.as_of: datetime | None = None
        self._originals: list[tuple] = []

    def __enter__(self) -> "E1Tap":
        original_evaluate = RsiDivergenceTrigger.evaluate
        self._originals.append(
            ("evaluate", RsiDivergenceTrigger, original_evaluate)
        )

        def tapped_evaluate(trigger_self, context):
            signal = original_evaluate(trigger_self, context)
            self.audit.evaluations += 1
            if signal is not None:
                poi = getattr(context, "poi", None)
                self.audit.record(
                    poi_id=getattr(poi, "id", None),
                    from_bar=getattr(context, "from_bar", None),
                    signal=signal,
                )
            return signal

        RsiDivergenceTrigger.evaluate = tapped_evaluate  # type: ignore[assignment]

        original_candidate = self.menu._candidate

        def tapped_candidate(
            episode,
            route,
            tf,
            *,
            window_end_ts=None,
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

        original_register = self.menu.register_armed

        def tapped_register(poi, detection_tf, *, armed_ts=None):
            accepted = original_register(poi, detection_tf, armed_ts=armed_ts)
            poi_id = getattr(poi, "id", None)
            if accepted and poi_id is not None:
                self.armed_pois.add(str(poi_id))
            return accepted

        self.menu.register_armed = tapped_register  # type: ignore[assignment]

        original_on_bar = self.menu.on_execution_bar

        def tapped_on_bar(closed, *, as_of):
            self.as_of = as_of
            return original_on_bar(closed, as_of=as_of)

        self.menu.on_execution_bar = tapped_on_bar  # type: ignore[assignment]

        original_queue = self.adapter.queue_menu_candidate

        def tapped_queue(candidate):
            duplicate_before = len(self.duplicates)
            original_queue(candidate)
            self.submits.append(
                {
                    "poi_id": getattr(candidate, "poi_id", None),
                    "route_id": getattr(candidate, "route_id", None),
                    "trigger": _letter(getattr(candidate, "trigger", None)),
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
        RsiDivergenceTrigger.evaluate = self._originals[0][2]  # type: ignore[assignment]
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


class HintMismatch(RuntimeError):
    """The incremental state disagreed with the frozen detector — fail loud."""


def install_series_hints(menu: ProductMenuEngine):
    """Supply ``evaluate_at`` with the incremental prefix artifacts.

    Copied from ``branch_e_closeout_6m.py`` (itself from the A/B/C harnesses):
    one ``SeriesState`` per confirmation series, extended in bar order. Every
    ``HINT_CHECK_EVERY`` calls the state's swings are compared with the menu's
    own ``detect_swings`` output and ``SWING_CHECK_EVERY`` does the same on
    ``_swings_for``; any mismatch raises, so a values divergence cannot pass.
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
            tf = getattr(candles[0], "timeframe", None) or EXEC_TF
            entry = (candles, SeriesState(tf))
            states[key] = entry
        series, state = entry
        if len(state.candles) > len(series):
            raise ValueError("series shrank")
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
        series = menu._confirm[ctf]
        if not series or disabled["flag"]:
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


def _stamp_of(candidate) -> dict:
    """The ``product_menu`` stamp of a bridged candidate ({} when absent)."""
    payload = getattr(candidate, "signal_data_json", None)
    if not payload:
        return {}
    try:
        return json.loads(payload).get("product_menu", {}) or {}
    except (TypeError, ValueError):
        return {}


def _o3_parity(menu: ProductMenuEngine, cycle) -> dict:
    """M7: every F7 deadline is the CLOSED detection bar's close, never an
    estimate. ``None`` (window still open) is valid and counted separately."""
    detection = menu._series[Timeframe.D1]
    checked = 0
    open_unknown = 0
    mismatches: list[dict] = []
    for winner in cycle.winners:
        stamp = _stamp_of(winner.get("candidate"))
        end_ts = stamp.get("window_end_ts")
        bar_index = stamp.get("window_end_bar_index")
        if end_ts is None:
            open_unknown += 1
            continue
        if not isinstance(bar_index, int) or not 0 <= bar_index < len(detection):
            mismatches.append(
                {"poi_id": winner.get("poi_id"), "reason": "index_not_ingested",
                 "window_end_bar_index": bar_index}
            )
            continue
        expected = _close_ts(detection[bar_index]).isoformat()
        if str(end_ts) != expected:
            mismatches.append(
                {"poi_id": winner.get("poi_id"), "reason": "deadline_not_bar_close",
                 "stamp": str(end_ts), "expected": expected}
            )
        checked += 1
    if mismatches:
        raise SystemExit(f"O3_PARITY_VIOLATION: {mismatches[:5]}")
    return {
        "deadlines_checked": checked,
        "deadlines_open_unknown": open_unknown,
        "estimated_deadlines": 0,
    }


def run() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_PATH.exists():
        raise SystemExit(f"DATA_GAP: missing {DATA_PATH}")
    started = time.perf_counter()

    print("=" * 78, flush=True)
    print("E1 — E-OWNED PARALLEL BOOK (Hybrid, research only)", flush=True)
    print(
        f"run={RUN_TAG} exec {WINDOW_START.date()}..{WINDOW_END.date()} (M5) "
        f"warmup {WARMUP_START.date()}",
        flush=True,
    )
    print(
        "E-only DAY tier via instance injection; product default untouched; "
        "no threshold / C3 / session / O3 / R7 edits. No edge claim.",
        flush=True,
    )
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
    print(
        f"  M15 window bars={len(m15_window)} -> "
        f"batch instants={len(batch_instants)}",
        flush=True,
    )

    # ---- production stack (identical wiring to the A/B/C close-outs) ---- #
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
            allowed_sessions=(
                mtf.Session.ASIA, mtf.Session.LONDON, mtf.Session.NEW_YORK,
            ),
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

    loop_start = window_bars[0].timestamp
    end_timestamp = window_bars[-1].timestamp
    if SMOKE_BARS:
        end_timestamp = window_bars[min(SMOKE_BARS, len(window_bars)) - 1].timestamp
        print(f"  SMOKE MODE: loop stops at {end_timestamp.isoformat()}", flush=True)
    cycle.total_bars = sum(
        1 for c in exec_all if loop_start <= c.timestamp <= end_timestamp
    )

    stats = None
    hints_restore, hints_stats = (
        install_series_hints(menu) if HINTS else (None, Counter())
    )
    try:
        with E1Tap(menu, adapter) as tap:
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
    finally:
        if hints_restore is not None:
            hints_restore()

    # ---- M3: the anchor invariant is asserted, not described ----------- #
    tap.audit.assert_no_pre_anchor()
    PRODUCT_DEFAULT_E = not product_default_unchanged()
    if PRODUCT_DEFAULT_E:
        raise SystemExit(
            "PRODUCT_DEFAULT_VIOLATION: the default tier table was narrowed"
        )

    result = runner.result()
    menu_counters = menu.counters()
    adapter_counters = adapter.menu_counters()

    # ---- episode ledger ------------------------------------------------ #
    episode_rows: list[dict] = []
    for episode in menu.episodes():
        episode_rows.append(
            {
                "episode_id": episode.episode_id,
                "poi_id": episode.poi_id,
                "tier": episode.tier.name,
                "detection_tf": _tf_name(episode.tier.detection_tf),
                "sweep_ts": episode.sweep_ts.isoformat()
                if episode.sweep_ts else None,
                "sweep_close_ts": episode.sweep_close_ts.isoformat()
                if episode.sweep_close_ts else None,
                "armed_ts": episode.armed_ts.isoformat()
                if episode.armed_ts else None,
                "status": getattr(episode.status, "value", str(episode.status)),
                "winner_tf": _tf_name(episode.winner_tf),
                "winner_route_id": episode.winner_route_id,
                "decisions": ";".join(episode.decisions),
            }
        )
    day_episodes = [r for r in episode_rows if r["tier"] == "DAY"]

    # ---- route rows + placement join ----------------------------------- #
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
        poi = str(winner.get("poi_id"))
        submit = submit_by_poi.get(poi)
        block = blocks_by_poi.get(poi)
        duplicate = duplicate_by_poi.get(poi)
        order = order_by_poi.get(poi)
        fill = fill_by_poi.get(poi)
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
                "t_sweep": stamp.get("sweep_ts"),
                "t_confirm_utc": confirm_at.isoformat() if confirm_at else None,
                "session_at_route": _session_name(confirm_at),
                "confirm_bar": winner.get("confirm_bar"),
                "t_submit_utc": submit["at"] if submit else None,
                "intake": submit["intake"] if submit else "not_submitted",
                "block_reason": block.blocked_by if block else None,
                "placed": "YES" if order else "NO",
                "placed_at_utc": (
                    order["placed_at"].isoformat()
                    if order and order.get("placed_at") else None
                ),
                "filled": "YES" if fill else "NO",
                "duplicate_owner": duplicate["owner"] if duplicate else None,
                "stage": stage,
            }
        )

    # ---- fail-loud trigger mix (an E-only book must be 100% E) --------- #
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
            f"TRIGGER_MIX_VIOLATION: {violations[:10]} ({len(violations)} rows) "
            "— the E-only book must be 100% E"
        )

    # ---- funnel -------------------------------------------------------- #
    completions = len(tap.audit.completions)
    routes = len(route_rows)
    c3_rejects = len(tap.c3_rejects)
    one_story_drops = sum(1 for r in route_rows if r["stage"] == "dropped_one_story")
    not_submitted = sum(1 for r in route_rows if r["stage"] == "not_submitted")
    submitted_no_verdict = sum(
        1 for r in route_rows if r["stage"] == "submitted_no_verdict"
    )
    placed = sum(1 for r in route_rows if r["placed"] == "YES")
    fills = sum(1 for r in route_rows if r["filled"] == "YES")
    terminal_blocks = sum(
        1 for r in route_rows if r["stage"].startswith("blocked_")
    )
    submitted = routes - one_story_drops - not_submitted
    completion_surplus = completions - c3_rejects - routes
    if completion_surplus < 0:
        raise SystemExit(
            f"FUNNEL_NEGATIVE_SURPLUS completions={completions} "
            f"c3={c3_rejects} routes={routes}"
        )

    funnel = {
        "detections": len(day_episodes),
        "eligible": tap.audit.evaluations,
        "completions": completions,
        "routes": routes,
        "places": placed,
        "fills": fills,
    }
    counts = {
        "completions": completions,
        "c3_rejects": c3_rejects,
        "routes": routes,
        "completion_surplus": completion_surplus,
        "one_story_drops": one_story_drops,
        "not_submitted": not_submitted,
        "submitted": submitted,
        "placed": placed,
        "terminal_blocks": terminal_blocks,
        "submitted_no_verdict": submitted_no_verdict,
        "fills": fills,
        "unfilled": placed - fills,
    }
    assert_funnel_closes(counts)

    through_stop = sum(
        1 for entry in result.blocked
        if getattr(entry, "blocked_by", None) == SKIP_PLACE_THROUGH_STOP
    )
    o3 = _o3_parity(menu, cycle)

    funnel_rows = [
        {"stage": stage, "count": funnel[stage]} for stage in FUNNEL_STAGES
    ]

    summary = {
        "RUN": "e1_parallel_book",
        "RUN_TAG": RUN_TAG,
        "DESIGN": "E_HYBRID_DESIGN.md §5.2 (E1, research-only parallel book)",
        "LOGIC_CHANGED": "RESEARCH BOOK ONLY (tag-owned tier injection)",
        "PRODUCT_DEFAULT_E": "NO",
        "SCOPING": (
            "E-only DAY tier via ProductMenuEngine(tiers=e_research_tiers()); "
            "H4/H1/M15 admit no trigger (frozen _TIER_ADF); detection/"
            "confirmation TFs and MENU_EXPIRY_BARS frozen; no global edit"
        ),
        "E_TIER_TABLE": {
            tier.name: [t.value for t in tier.trigger_types] for tier in E_TIERS
        },
        "PRODUCT_TIER_TABLE_DAY_TRIGGERS": [
            t.value for t in PRODUCT_MENU_TIERS[0].trigger_types
        ],
        "E_EXPIRY_BARS": window_bars_for(TriggerType.E_RSI_DIVERGENCE),
        "MENU_EXPIRY_BARS": MENU_EXPIRY_BARS,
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
        "SMOKE_BARS": SMOKE_BARS or None,
        "SERIES_HINTS": HINTS,
        "SERIES_HINTS_STATS": dict(hints_stats),
        "ARMED_POIS": len(tap.armed_pois),
        "EPISODES": {
            "total": len(episode_rows),
            "day": len(day_episodes),
            "by_tier": dict(Counter(r["tier"] for r in episode_rows)),
            "by_tier_status": dict(
                Counter(f"{r['tier']}:{r['status']}" for r in episode_rows)
            ),
        },
        "FUNNEL": funnel,
        "FUNNEL_COUNTS": counts,
        "FIRST_ZERO_GATE": first_zero_stage(funnel),
        "PRE_ANCHOR_COMPLETIONS": len(tap.audit.pre_anchor()),
        "M3_ASSERTED": True,
        "M2_IDENTITIES_CLOSED": True,
        "M6_PRODUCT_DEFAULT_UNCHANGED": True,
        "M7": {
            "through_stop_refusals": through_stop,
            **o3,
            "episode_window_bars": MENU_EXPIRY_BARS,
            "e_expiry_bars": window_bars_for(TriggerType.E_RSI_DIVERGENCE),
        },
        "E_EVALUATIONS": tap.audit.evaluations,
        "E_C3_REJECTS": c3_rejects,
        "MENU_COUNTERS": menu_counters,
        "MENU_RETRY": adapter_counters,
        "STORY_STATS": dict(getattr(adapter, "_story_stats", {}) or {}),
        "ELAPSED_SECONDS": round(max(time.perf_counter() - started, 1e-9), 1),
    }

    _write_csv(OUT_DIR / "completions.csv", tap.audit.rows())
    _write_csv(OUT_DIR / "c3_rejects.csv", tap.c3_rejects)
    _write_csv(OUT_DIR / "routes.csv", route_rows)
    _write_csv(OUT_DIR / "episodes.csv", episode_rows)
    _write_csv(OUT_DIR / "orders.csv", list(order_book.records))
    _write_csv(OUT_DIR / "fills.csv", list(positions.fills))
    _write_csv(OUT_DIR / "funnel.csv", funnel_rows)

    artifact_names = [
        "completions.csv",
        "c3_rejects.csv",
        "routes.csv",
        "episodes.csv",
        "orders.csv",
        "fills.csv",
        "funnel.csv",
    ]
    summary["ARTIFACT_SHA256"] = {
        name: _sha256(OUT_DIR / name) for name in artifact_names
    }
    with (OUT_DIR / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, default=str)

    print(json.dumps(
        {
            "RUN_TAG": RUN_TAG,
            "WINDOW": [summary["WINDOW_START"], summary["WINDOW_END_EXCLUSIVE"]],
            "EXEC_BARS_RUN": summary["EXEC_BARS_RUN"],
            "BATCHES": summary["BATCHES"],
            "BATCH_ERRORS": summary["BATCH_ERRORS"],
            "MENU_ERRORS": summary["MENU_ERRORS"],
            "E_TIER_TABLE": summary["E_TIER_TABLE"],
            "FUNNEL": funnel,
            "FUNNEL_COUNTS": counts,
            "FIRST_ZERO_GATE": summary["FIRST_ZERO_GATE"],
            "PRE_ANCHOR_COMPLETIONS": summary["PRE_ANCHOR_COMPLETIONS"],
            "EPISODES": summary["EPISODES"],
            "M7": summary["M7"],
            "ELAPSED_MIN": round(summary["ELAPSED_SECONDS"] / 60.0, 1),
            "OUT": str(OUT_DIR),
        },
        indent=2,
        default=str,
    ), flush=True)
    print(f"artifacts: {OUT_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(run())
