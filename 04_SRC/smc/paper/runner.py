"""Phase 6 M6 — paper runner: the shared stack against a demo broker.

Composes the FROZEN pieces exactly as the backtest does —
``PipelineEngine`` (driven through the M4 ``PipelineAdapter``)
finds/validates/routes, ``RiskEngine`` gates/sizes/manages (pure
decisions), and the broker boundary applies them — but the broker side
is the LIVE execution layer (``OrderManager`` / ``PositionManager`` over
an ``MT5Connector``) instead of the M2 simulated stores. Composition,
not a copy of ``BacktestRunner``: the runner holds NO detection /
validation / sizing logic of its own.

Per-bar order (the locked backtest order, applied live — the loop calls
``run_one_cycle(bar)`` when a bar closes):

1. UTC date change → ``RiskEngine.reset_day()``;
2. ``evaluate_friday_close(now)`` → close ALL positions + cancel ALL
   pendings through the adapter, KPI-logged, and skip everything else;
3. ``hard_cancel_pending(now, news_events)`` → cancel all pendings (§11);
4. observe broker state → fills (pending → position) and closes
   (position gone) → risk lifecycle hooks + KPI records;
5. per-position ``evaluate_exit`` → EXIT (close) / MOVE_SL (modify) —
   ``on_be_applied()`` ONLY after a successful modify (M6 constraint);
6. entry step LAST: drive the pipeline (scan + feed through the M4
   adapter), run queued routes through ``RiskEngine.evaluate_entry``,
   place ENTER verdicts as real pending limits via the adapter. A
   blocked verdict places nothing and consumes nothing (engine I2
   semantics — the route may be re-attempted later).

Fill/close observation is broker-truth-based: a pending is FILLED when
the broker reports a position whose (symbol, magic, comment) matches
the pending's order identity (MT5 ``POSITION_MAGIC`` /
``POSITION_COMMENT`` carry from the order to the position record; the
position's own ticket is a DIFFERENT identifier from the order ticket,
so ticket equality is never used as a fill key — audit C2); a position
is CLOSED when it disappears from ``positions_get``. Close outcomes are
determined HONESTLY from tracked state (coherence patch CR2): runner-
issued closes (Friday EOD / risk exit) exit at the bar close price, so
win/loss is exact; broker closes are matched to THIS bar's range — an
SL-piercing bar means the stop-loss closed (loss → circuit breaker +
same-level guard), a TP-reaching bar means take-profit closed (win),
and a bar reaching neither (or both levels ambiguously) stays UNKNOWN
and feeds no guard (documented V1 limitation; the closing deal's exact
price/kind/P/L is not reconstructed from MT5 history in V1).

Determinism: the ONLY clock inputs are the injected ``now`` (bar
timestamp) and the injected ``perf`` monotonic source; KPI records are
therefore reproducible under fakes. No wall-clock read, no sleep.

Safety posture (demo): :meth:`start` refuses to run when
``connector.initialize()`` fails; symbol/magic live on the injected
managers; ``dry_run`` evaluates and logs decisions but never sends an
order. The paper package shares nothing mutable with the backtest fill
model — backtest stores stay backtest-pure.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from smc.backtest.intents import IntentBook
from smc.execution.order_identity import book_comment
from smc.backtest.pipeline_adapter import PipelineAdapter
from smc.config.timeframe import Timeframe
from smc.core.candle import Candle
from smc.core.enums import Direction
from smc.orchestration.multi_tf_runtime import (
    MultiTFBatchReport,
    MultiTFProductRuntime,
    build_htf_prefixes,
)
from smc.execution.order_manager import OrderKind, OrderRequest
from smc.orchestration.product_menu_mtf import completion_zone_edge_distance_atr
from smc.paper.broker_adapter import BrokerAdapter
from smc.paper.kpi_logger import KPILogger
from smc.triggers.trigger_expiry import poi_give_up_bars
from smc.validation.state_machine import expiry_bars_for
from smc.risk.fill_regime_policy import (
    SKIP_PLACE_FAR_FROM_ZONE,
    SKIP_PLACE_THROUGH_STOP,
    market_reentered_zone,
    plan_stop_valid,
    rest_bars_for,
    zone_place_allowed,
)
from smc.risk.risk_engine import (
    EntryDecision,
    EntryRequest,
    ExitDecision,
    PositionState,
    RiskAction,
    RiskEngine,
)

__all__ = ["PaperConfig", "PaperRunner"]


# OPT-4 place-side join (logging only): the menu-stamp keys carried verbatim
# onto the place/skip/block records so a measurement can join confirm → place
# on the same identity. Absent inputs stay ``None`` (never invented).
#: Display ring size for ``last_blocks`` (never a decision input).
_BLOCK_LOG_LIMIT = 50

_MENU_JOIN_KEYS = (
    "tier",
    "detection_tf",
    "confirmation_tf",
    "sweep_ts",
    "completion_ts",
    "completion_close",
    "atr_at_confirm",
    "distance_at_confirm_atr",
    "label_at_confirm",
)


def _place_distance_atr(candidate, market_close, atr) -> float | None:
    """Nearest zone-edge distance in ATR at the submit bar (OPT-1 convention).

    One formula, read from the frozen helper: 0.0 inside the zone, ``None``
    when the zone bounds, the market close or the ATR are unknown.
    """
    return completion_zone_edge_distance_atr(
        getattr(candidate, "zone_low", None),
        getattr(candidate, "zone_high", None),
        market_close,
        atr,
    )


def _menu_join_keys(candidate) -> dict:
    """Carry the OPT-1 menu stamp's join keys off a candidate (verbatim)."""
    raw = getattr(candidate, "signal_data_json", None)
    stamp: dict = {}
    if raw:
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError):
            payload = {}
        if isinstance(payload, dict):
            found = payload.get("product_menu")
            if isinstance(found, dict):
                stamp = found
    return {key: stamp.get(key) for key in _MENU_JOIN_KEYS}


@dataclass(slots=True)
class PaperConfig:
    """Demo-safety + sizing configuration (single sizing path — §28.7)."""

    risk_fraction: float = 0.01
    pip_value_per_lot: float = 10.0
    min_lots: float = 0.01
    lot_step: float = 0.01
    allowed_sessions: tuple | list | None = None   # None = no session gate
    news_events: list = field(default_factory=list)
    dry_run: bool = False          # True → evaluate + log, never place
    atr_period: int = 14           # indicator parameter (matches smc.utils.atr)
    spread_price: float = 0.0      # current spread in PRICE units


@dataclass(slots=True)
class _TrackedPending:
    """A pending we placed at the broker (identity kept client-side).

    ``symbol`` / ``magic`` / ``comment`` are the order-identity linkage
    used to match a broker fill back to THIS pending (M6 audit fix): in
    MT5 the filled position's ticket differs from the order ticket, so
    fills are matched on (symbol, magic, comment) — the fields that carry
    through from the order to the position record.
    """

    ticket: int
    poi_id: str | None
    trigger: object
    route_id: str | None
    fvg_context: object | None
    sweep_level: float | None
    placed_at: datetime
    symbol: str = ""
    magic: int | None = None
    comment: str = ""
    # Identity enrichment (logging only — carried pending → position).
    model_tags: tuple | None = None
    pillar_path: str | None = None
    disp_magnitude_atr: float | None = None
    # Placement-time geometry (logging only — never modified after place).
    original_sl: float | None = None
    zone_low: float | None = None
    zone_high: float | None = None
    signal_data_json: str | None = None
    # E1: trigger entry-anchor provenance (see CandidateEntry.entry_anchor).
    entry_anchor: str | None = None
    # FR fill-regime policy (R8): this pending's own lifetime in bars
    # (§23 bars_open convention). None = runner-timeframe default.
    rest_bars: int | None = None
    # Executable plan (locked ONE STORY rule, 2026-11-15): the resting
    # order's own entry/SL/TP, so ``story_live_plans`` can prove that a plan
    # is already being traded without re-deriving it from the candidate.
    entry_price: float | None = None
    sl: float | None = None
    tp: float | None = None


@dataclass(slots=True)
class _TrackedPosition:
    """An open position we know about (identity + risk context)."""

    ticket: int
    direction: Direction
    volume: float
    entry_price: float
    sl: float | None
    poi_id: str | None
    trigger: object
    route_id: str | None
    fvg_context: object | None
    sweep_level: float | None
    tp: float | None = None
    # Identity enrichment (logging only — copied from the tracked pending).
    model_tags: tuple | None = None
    pillar_path: str | None = None
    disp_magnitude_atr: float | None = None
    # Placement-time geometry (logging only — copied verbatim, never modified).
    original_sl: float | None = None
    zone_low: float | None = None
    zone_high: float | None = None
    signal_data_json: str | None = None
    # E1: trigger entry-anchor provenance (copied verbatim from the pending).
    entry_anchor: str | None = None


class PaperRunner:
    """One-cycle bar-close paper loop over the frozen shared stack.

    The M4 ``PipelineAdapter`` protocol is honoured directly: this class
    IS the adapter's runner (``submit_entry`` / ``set_pipeline_adapter``
    / ``cancel_pending_for_poi``), so the exact same adapter drives the
    backtest and the paper path.
    """

    #: F7 capability: this runner reports a per-candidate outcome
    #: (``notify_candidate_outcome``), so a confirmed menu winner can be
    #: resubmitted until it is accepted or its window closes. Research
    #: submit-captures do NOT set this and keep one-submit semantics.
    supports_candidate_outcomes = True

    def __init__(
        self,
        *,
        connector,
        risk_engine: RiskEngine,
        pipeline: PipelineAdapter,
        order_manager,
        position_manager,
        config: PaperConfig | None = None,
        kpi: KPILogger | None = None,
        perf=None,
        timeframe: Timeframe = Timeframe.M5,
        runtime: MultiTFProductRuntime | None = None,
    ) -> None:
        self.connector = connector
        self.risk = risk_engine
        self.adapter = pipeline          # the M4 adapter drives the engine
        self.broker = BrokerAdapter(
            order_manager=order_manager, position_manager=position_manager, perf=perf
        )
        self.config = config if config is not None else PaperConfig()
        self.kpi = kpi if kpi is not None else KPILogger()
        self._perf = perf                # injected monotonic () -> float
        self.timeframe = timeframe
        # C1 product seam: paper detection/arming goes through the SAME
        # multi-TF runtime live and research use (contract §2). Product mode
        # by default (no silent single-TF fallback).
        self.runtime = (runtime if runtime is not None
                        else MultiTFProductRuntime(
                            execution_timeframe=timeframe))
        self._last_date: object | None = None
        self._last_bar_at: datetime | None = None
        self._pendings: dict[int, _TrackedPending] = {}
        self._positions: dict[int, _TrackedPosition] = {}
        self._entry_queue: list = []     # candidates the adapter queued this bar
        # OPT-4 (logging only): machine-readable block-reason tally for the
        # console/diagnostics. Never read by a risk or placement decision.
        self._block_reasons: dict[str, int] = {}
        # Bounded, oldest-first ring of the most recent blocked candidates
        # (display only — the tally above is the authoritative count).
        self._block_log: list[dict] = []
        self._bar_count = 0              # monotonically increasing bar anchor
        # F3 sizing KPI (logging only): how often the §28.7 safety cap is
        # the binding constraint and what risk the accepted size really
        # carries. Never read by a risk or placement decision.
        self._sizing: dict[str, float] = {
            "entries_sized": 0,
            "sizing_capped": 0,
            "max_effective_risk_fraction": 0.0,
            "last_effective_risk_fraction": 0.0,
        }
        # R9: deferred placements for R7-skipped candidates (same shared
        # IntentBook the backtest runner uses — design §7; the paper bar
        # anchor is ``_bar_index`` of the adapter's scan series).
        self.intents = IntentBook()
        # I2: wire the REAL M4 adapter in directly (its ``attach`` sets
        # ``adapter._runner`` and calls ``set_pipeline_adapter``), so the
        # identical adapter object drives backtest AND paper without a
        # manual wiring step. Protocol-conformant stubs without ``attach``
        # (tests) bind themselves as before.
        attach = getattr(self.adapter, "attach", None)
        if callable(attach):
            attach(self)

    # ------------------------------------------------------------------ #
    # M4 adapter-runner protocol (same seam the backtest runner exposes)
    # ------------------------------------------------------------------ #
    def block_reasons(self) -> dict:
        """Per-code tally of entry-blocked candidates this run (read-only)."""
        return dict(self._block_reasons)

    def sizing_kpi(self) -> dict:
        """F3 sizing KPI: accepted sizes, cap events, effective risk %.

        Read-only measurement surface. ``sizing_capped`` counts accepted
        entries whose volume was reduced by ``LOT_MAX_SAFETY``;
        ``max_effective_risk_fraction`` is the largest risk actually carried
        (``lots × SL × unit value / equity``) — the honest counterpart of the
        requested ``risk_fraction``.
        """
        return dict(self._sizing)

    def _notify_candidate_outcome(self, candidate, *, accepted, reason=None) -> None:
        """F7 runner→adapter seam: did this candidate get accepted this bar?

        Adapters without the seam (protocol stubs) simply keep their own
        semantics — the call is optional by contract.
        """
        notify = getattr(self.adapter, "notify_candidate_outcome", None)
        if not callable(notify):
            return
        notify(candidate, accepted=accepted, reason=reason)

    def _record_sizing(self, now, bar_index, candidate, decision) -> None:
        """F3: record one accepted size (cap flag + effective risk %).

        Called once per accepted sizing verdict — the same size a dry-run
        logs, an R9 intent defers, or the broker receives — so the KPI can
        never disagree with the volume actually used.
        """
        capped = bool(getattr(decision, "sizing_capped", False))
        effective = float(getattr(decision, "effective_risk_fraction", 0.0) or 0.0)
        self._sizing["entries_sized"] += 1
        if capped:
            self._sizing["sizing_capped"] += 1
        self._sizing["last_effective_risk_fraction"] = effective
        if effective > self._sizing["max_effective_risk_fraction"]:
            self._sizing["max_effective_risk_fraction"] = effective
        self.kpi.record(
            "entry_sized", at=now,
            poi_id=candidate.poi_id,
            route_id=candidate.route_id,
            bar_index=bar_index,
            lots=float(decision.lots),
            uncapped_lots=float(getattr(decision, "uncapped_lots", 0.0) or 0.0),
            sizing_capped=capped,
            effective_risk_pct=round(effective * 100.0, 4),
            **_menu_join_keys(candidate),
        )

    def last_blocks(self, limit: int = 10) -> list[dict]:
        """The most recent blocked candidates, oldest first (display only)."""
        if limit <= 0:
            return []
        return [dict(row) for row in self._block_log[-int(limit):]]

    def book_counts(self) -> dict:
        """Live book sizes for the operator board (pendings / positions)."""
        return {
            "pendings": len(self._pendings),
            "positions": len(self._positions),
        }

    def set_pipeline_adapter(self, adapter) -> None:
        """Called by ``PipelineAdapter.attach`` — wiring parity with backtest."""
        self._entry_queue = []

    def story_live_plans(self) -> list:
        """Everything this paper book may still trade (locked-story liveness).

        Parity with ``BacktestRunner.story_live_plans``: a tracked resting
        pending, a tracked open position or a live R9 intent means the plan
        is already being traded. Read-only projection; the adapter never
        mutates it and no risk decision reads it.
        """
        plans: list = list(self._pendings.values())
        plans.extend(self._positions.values())
        plans.extend(intent.candidate for intent in self.intents.alive_intents())
        return plans

    def submit_entry(self, candidate) -> None:
        """Adapter seam: queue a candidate for THIS bar's entry step."""
        self._entry_queue.append(candidate)

    # ------------------------------------------------------------------ #
    # C1 product seam — multi-TF detection/arming (contract §2)
    # ------------------------------------------------------------------ #
    def arm_multi_tf(
        self,
        series_by_tf: dict,
        *,
        as_of=None,
        arm_bar: int | None = None,
        execution_candles: list | None = None,
        dedup=None,
    ) -> MultiTFBatchReport:
        """Validate + arm one product multi-TF batch via the shared runtime.

        ``series_by_tf`` carries the HTF series (H4/H1 required; D1 optional
        for M8). ``as_of`` trims honest prefixes per timeframe (bars with
        ``timestamp <= as_of``); ``None`` uses the series verbatim (callers
        that already built prefixes). ``arm_bar`` defaults to the last known
        execution bar (the adapter's growing scan series) so §24 anchors
        match the per-bar runtime. Loud by contract: missing HTF raises
        ``MissingHtfSeriesError`` unless the runtime explicitly opted into
        the test-only degraded mode.
        """
        engine = getattr(self.adapter, "engine", None)
        if engine is None:
            raise RuntimeError(
                "paper arm_multi_tf requires the real M4 adapter (no engine "
                "on the attached adapter)"
            )
        if arm_bar is None:
            arm_bar = max(len(getattr(self.adapter, "_candles", []) or []) - 1, 0)
        prefixes = (build_htf_prefixes(series_by_tf, as_of)
                    if as_of is not None else dict(series_by_tf))
        return self.runtime.run_batch(
            engine=engine,
            series_by_tf=prefixes,
            as_of=as_of,
            arm_bar=arm_bar,
            adapter=self.adapter,
            execution_candles=(execution_candles
                              if execution_candles is not None
                              else getattr(self.adapter, "_candles", None)),
            dedup=dedup,
        )

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #
    def start(self) -> bool:
        """Initialize the connector (refuse to run when it fails)."""
        return bool(self.connector.initialize())

    def stop(self) -> None:
        """Release the connector (idempotent for fakes without shutdown)."""
        shutdown = getattr(self.connector, "shutdown", None)
        if callable(shutdown):
            shutdown()

    def run_one_cycle(self, bar: Candle) -> None:
        """Process ONE closed bar (bar-close driven V1 loop step)."""
        now = bar.timestamp  # injected time — the ONLY clock in the loop
        self._log_missed_bars(now)
        self._maybe_reset_day(now)
        self._remember_bar(bar)
        self._bar_count += 1

        # 2. Portfolio-level Friday EOD (once per bar, first).
        if self.risk.evaluate_friday_close(now):
            self._friday_close(now, bar)
            # R9: portfolio event — deferred placements die with it.
            self.intents.drop_all(self._bar_index(bar),
                                  "dropped_portfolio_friday")
            self._last_bar_at = now
            return

        # 3. §11 news hard-cancel of pending limits.
        if self.config.news_events and self.risk.hard_cancel_pending(
            now, self.config.news_events
        ):
            self._hard_cancel_all(now)
            # R9: §11 kills resting orders — intents die with them.
            self.intents.drop_all(self._bar_index(bar),
                                  "dropped_portfolio_news")

        # 3b. C1: §23/§24 unfilled-order age expiry. The broker places GTC
        # orders (no MT5-side expiry), so the runner cancels by age:
        # M5 = 12 / M1 = 30 bars; the §24 give-up backstop elsewhere.
        self._expire_pendings(now)
        # 3b-i. R9: intent expiry (R8 clock from signal; design §2a).
        self._expire_intents(bar)

        # 4. Observe the broker: fills + closes (broker truth).
        self._observe_fills(now)
        self._observe_closes(now, bar)

        # 5. Per-position risk exits (FVG invalidation + PureRunner BE).
        self._manage_open_positions(bar, now)

        # 6. Entry step — pipeline scan → risk gate → broker limit. Runs
        # BEFORE the R9 intent step so a same-bar in-band re-proposal
        # places immediately and SUPERSEDES the alive intent (REPLACED)
        # — never two orders for one route on the same bar (design §4).
        self._entry_step(bar, now)

        # 6b. R9: intent re-entry placements — AFTER the entry step (a
        # re-proposal that placed immediately left nothing alive) and
        # after fills/closes were observed (a bar-B placement cannot fill
        # on B: no lookahead, no retroactive fill). Insertion order.
        self._place_due_intents(bar, now)
        self._last_bar_at = now

    # ------------------------------------------------------------------ #
    # Step helpers
    # ------------------------------------------------------------------ #
    def _maybe_reset_day(self, now: datetime) -> None:
        utc_date = now.date() if hasattr(now, "date") else None
        if self._last_date is not None and utc_date != self._last_date:
            self.risk.reset_day()
        self._last_date = utc_date

    def _remember_bar(self, bar: Candle) -> None:
        """Append the closed bar to the adapter's scan series (no dupes).

        The adapter's ``_candles`` is the scan universe; live bars extend
        it so per-bar prefixes ``[: bar_index + 1]`` stay the honest
        known-at-that-time history (same causal contract as backtest).
        """
        candles = self.adapter._candles
        if not candles or candles[-1].timestamp != bar.timestamp:
            candles.append(bar)

    def _bar_index(self, bar: Candle) -> int:
        """Index of ``bar`` inside the adapter's scan series (the anchor).

        The adapter uses it as the no-lookahead scan cap, the §24 expiry
        anchor, and the first-touch window bound — all relative to the
        same growing series, so the last known bar is the honest index.
        """
        return max(len(self.adapter._candles) - 1, 0)

    def _log_missed_bars(self, now: datetime) -> None:
        """Detect feed gaps against the expected next bar timestamp."""
        if self._last_bar_at is None:
            return
        expected = self._last_bar_at + timedelta(minutes=self.timeframe.minutes)
        if now > expected:
            gap_minutes = int((now - expected).total_seconds() // 60)
            gap_bars = max(gap_minutes // self.timeframe.minutes, 1)
            self.kpi.record_missed_bar(at=now, expected_at=expected, gap_bars=gap_bars)

    def _friday_close(self, now: datetime, bar: Candle) -> None:
        """§28.4: close ALL positions + cancel ALL pendings (portfolio).

        The forced close exits at the bar close price (the same convention
        as the backtest runner's risk exits), so win/loss is exact and the
        circuit breaker / sweep guard are fed honestly (CR2).
        """
        bar_index = self._bar_index(bar)
        closed = 0
        for snapshot in list(self._broker_positions()):
            outcome = self.broker.close_position(
                snapshot.ticket, snapshot.direction, snapshot.volume
            )
            self.kpi.record_management(
                at=now, op="close", ticket=snapshot.ticket,
                success=outcome.success, latency_ms=outcome.latency_ms,
            )
            if outcome.success:
                closed += 1
                tracked = self._positions.pop(snapshot.ticket, None)
                win = self._derive_close_win(tracked, bar.close)
                if tracked is not None and win is not None:
                    self._feed_risk_close(
                        tracked, win=win, sl_level=None,
                        now=now, bar_index=bar_index,
                    )
                self.kpi.record_trade_closed(
                    at=now, ticket=snapshot.ticket, kind="friday_eod",
                    win=win,
                    poi_id=tracked.poi_id if tracked else None,
                )
        cancelled = self._cancel_all_pendings(now)
        self.kpi.record_friday_close(at=now, closed=closed, cancelled=cancelled)

    def _hard_cancel_all(self, now: datetime) -> None:
        """§11: cancel every resting pending (open positions stay)."""
        cancelled = self._cancel_all_pendings(now)
        self.kpi.record_hard_cancel(at=now, cancelled=cancelled)

    def _cancel_all_pendings(self, now: datetime) -> int:
        """Cancel every tracked pending through the adapter; count successes."""
        cancelled = 0
        for ticket in sorted(self._pendings):  # deterministic order
            tracked = self._pendings[ticket]
            outcome = self.broker.cancel_pending(ticket)
            self.kpi.record_management(
                at=now, op="cancel", ticket=ticket,
                success=outcome.success, latency_ms=outcome.latency_ms,
            )
            if outcome.success:
                cancelled += 1
                self._pendings.pop(ticket, None)
            _ = tracked  # identity retained only while the order rests
        return cancelled

    def _expire_pendings(self, now: datetime) -> None:
        """C1: §23/§24 unfilled-order age expiry (runner-side, audit fix).

        The broker places GTC pendings (``ORDER_TIME_GTC`` — no MT5-side
        expiry), so the runner cancels by AGE: M5 = 12 / M1 = 30 bars
        (§23); timeframes without a frozen rule fall back to the §24
        give-up backstop (20 bars). Cancelled pendings emit a
        ``management`` KPI record; the POI one-shot was already consumed
        at placement, so no engine state is touched here.
        """
        default_limit = expiry_bars_for(self.timeframe)
        bar_seconds = self.timeframe.minutes * 60
        give_up = poi_give_up_bars()
        for ticket in sorted(self._pendings):  # deterministic order
            tracked = self._pendings[ticket]
            # R8: per-pending lifetime (H1→36 / H4, M8, D1→48 bars),
            # falling back to the runner-timeframe §23 default for orders
            # without provenance. Mirrors the backtest book's dual checks
            # EXACTLY: the §23 threshold and the give-up backstop are
            # independent — the order dies at whichever hits FIRST
            # (min of the applicable limits). The backstop raises only
            # R8-extended lifetimes above 20; it must never raise the
            # frozen M5/M1 §23 defaults (12/30) — that would silently
            # lengthen the locked rule.
            s23_limit = tracked.rest_bars if tracked.rest_bars is not None else default_limit
            backstop = max(give_up, tracked.rest_bars) if tracked.rest_bars is not None else give_up
            applicable = [limit for limit in (s23_limit, backstop) if limit is not None]
            if not applicable:
                continue  # no §23 rule for this timeframe and no backstop
            limit = min(applicable)
            age_bars = int((now - tracked.placed_at).total_seconds() // bar_seconds)
            if age_bars < limit:
                continue
            outcome = self.broker.cancel_pending(ticket)
            self.kpi.record_management(
                at=now, op="cancel", ticket=ticket,
                success=outcome.success, latency_ms=outcome.latency_ms,
            )
            if outcome.success:
                self._pendings.pop(ticket, None)

    def cancel_pending_for_poi(self, poi_id: str) -> int:
        """M4 parity: cancel a violated POI's resting limits (dead thesis).

        R9: the POI's alive place-intent dies with it — a violated zone
        is a dead thesis, mirroring the resting-order rule.
        """
        cancelled = 0
        for ticket in sorted(self._pendings):
            if self._pendings[ticket].poi_id == poi_id:
                outcome = self.broker.cancel_pending(ticket)
                if outcome.success:
                    cancelled += 1
                    self._pendings.pop(ticket, None)
        self.intents.drop_for_poi(poi_id, self._bar_count)
        return cancelled

    # ------------------------------------------------------------------ #
    # R9 — place-on-reentry intents (design: R9_PLACE_ON_REENTRY_DESIGN.md)
    # ------------------------------------------------------------------ #
    def _expire_intents(self, bar: Candle) -> None:
        """R9 step 3b-i: expire intents whose R8 clock ended (design §2a).

        Runs BEFORE the re-entry step, so an intent whose clock ends on
        this bar can never place on it. Machine-readable KPI record per
        expired intent (the IntentBook's own event log keeps the full
        lifecycle for reports).
        """
        bar_index = self._bar_index(bar)
        now = bar.timestamp
        for intent in self.intents.expire_due(bar_index):
            self.kpi.record(
                "intent_expired_no_reentry", at=now,
                intent_id=intent.intent_id,
                poi_id=intent.candidate.poi_id,
                trigger=getattr(intent.candidate.trigger, "value",
                                str(intent.candidate.trigger)),
                route_id=intent.candidate.route_id,
                signal_bar=intent.signal_bar, rest_bars=intent.rest_bars,
            )

    def _place_due_intents(self, bar: Candle, now: datetime) -> None:
        """R9 step 5.5: place resting limits for re-entered intents.

        Runs AFTER fills/closes are observed and managed, BEFORE the
        entry step. Insertion order. A placement requires >= 3 remaining
        bars (>= 1 fill-eligible bar under the frozen §23 convention —
        design §2b: fewer would be a born-expired order, never
        fabricated). Re-entry = band re-entry (R7 geometry on this bar's
        close) OR limit touch (fill-model rule on this bar's range).
        Dry-run: the KPI event is recorded but NOTHING is sent and the
        intent stays armed (parity with the candidate dry-run path).
        """
        bar_index = self._bar_index(bar)
        atr = self._current_atr()
        for intent in self.intents.alive_intents():
            remaining = intent.remaining_bars(bar_index)
            if remaining < 3:
                continue  # born-expired placement is never fabricated
            candidate = intent.candidate
            # R7-O1 (2026-12-05): re-test validity every bar before an
            # intent earns a placement; the R8 clock still governs its
            # life, so a failing bar does not place and the intent
            # expires normally (never silently, never fabricated).
            if not plan_stop_valid(candidate.direction, candidate.sl_price,
                                   bar.close):
                continue
            if not market_reentered_zone(
                    candidate.direction, candidate.zone_low,
                    candidate.zone_high, candidate.entry_price,
                    bar.close, atr, bar=bar):
                continue
            if self.config.dry_run:
                self.kpi.record(
                    "intent_place_dry_run", at=now,
                    intent_id=intent.intent_id,
                    poi_id=candidate.poi_id,
                    route_id=candidate.route_id,
                    bar_index=bar_index, remaining_bars=remaining,
                )
                continue  # nothing placed, nothing consumed, intent stays armed
            outcome = self.broker.place_limit(
                OrderRequest(
                    symbol=self.broker.orders.symbol,
                    kind=OrderKind.LIMIT,
                    direction=candidate.direction,
                    volume=intent.lots,  # frozen at signal acceptance
                    price=candidate.entry_price,
                    sl=candidate.sl_price,
                    tp=candidate.tp_price,
                    comment=book_comment(candidate, candidate.route_id or ""),
                )
            )
            self.kpi.record_order_ack(
                at=now, latency_ms=outcome.latency_ms,
                success=outcome.success, retcode=outcome.retcode,
                ticket=outcome.ticket,
            )
            if outcome.success:
                self._pendings[outcome.ticket] = _TrackedPending(
                    ticket=outcome.ticket,
                    poi_id=candidate.poi_id,
                    trigger=candidate.trigger,
                    route_id=candidate.route_id,
                    fvg_context=candidate.fvg_context(),
                    sweep_level=candidate.sweep_level,
                    placed_at=now,
                    # Locked ONE STORY rule (2026-11-15): the plan exactly
                    # as placed — liveness proof for the story guard.
                    entry_price=candidate.entry_price,
                    sl=candidate.sl_price,
                    tp=candidate.tp_price,
                    model_tags=candidate.model_tags,
                    pillar_path=candidate.pillar_path,
                    disp_magnitude_atr=candidate.disp_magnitude_atr,
                    original_sl=candidate.original_sl,
                    zone_low=candidate.zone_low,
                    zone_high=candidate.zone_high,
                    signal_data_json=candidate.signal_data_json,
                    entry_anchor=candidate.entry_anchor,
                    # R9: the order inherits the intent's REMAINING bars
                    # (design §2a) under the same §23 age convention.
                    rest_bars=remaining,
                    symbol=self.broker.orders.symbol,
                    magic=getattr(self.broker.orders, "magic", None),
                    comment=book_comment(candidate, candidate.route_id or ""),
                )
                self.intents.mark_placed(intent, bar_index, outcome.ticket)
                accepted = getattr(self.adapter, "on_candidate_accepted", None)
                if accepted is not None:
                    accepted(candidate)  # consume the §11 one-shot (a real place)

    # ------------------------------------------------------------------ #
    # Broker observation (fills + closes — broker truth, not simulation)
    # ------------------------------------------------------------------ #
    def _broker_positions(self) -> list:
        return self.broker.positions.list_positions()

    def _observe_fills(self, now: datetime) -> None:
        """Pending → position transitions reported by the broker.

        Fill matching is by ORDER IDENTITY LINKAGE, not ticket equality
        (M6 audit fix): in MT5 a filled pending's position ticket is a
        DIFFERENT identifier from the order ticket, so a pending is
        matched to a position on (symbol, magic, comment) — the fields
        that carry from the order record to the position record
        (POSITION_SYMBOL / POSITION_MAGIC / POSITION_COMMENT). The
        pending's tracked identity transfers to the position keyed by the
        POSITION's ticket.
        """
        by_linkage: dict[tuple, list[int]] = {}
        for ticket, tracked in self._pendings.items():
            key = (tracked.symbol, tracked.magic, tracked.comment)
            by_linkage.setdefault(key, []).append(ticket)
        for snapshot in self._broker_positions():
            key = (snapshot.symbol, snapshot.magic, snapshot.comment)
            candidates = by_linkage.get(key) or []
            ticket = candidates.pop(0) if candidates else None
            if ticket is None:
                continue  # not a pending we placed (identity never guessed)
            tracked = self._pendings.pop(ticket, None)
            if tracked is None:
                continue
            self._positions[snapshot.ticket] = _TrackedPosition(
                ticket=snapshot.ticket,
                direction=snapshot.direction,
                volume=snapshot.volume,
                entry_price=snapshot.open_price,
                sl=snapshot.sl,
                tp=snapshot.tp,
                poi_id=tracked.poi_id,
                trigger=tracked.trigger,
                route_id=tracked.route_id,
                fvg_context=tracked.fvg_context,
                sweep_level=tracked.sweep_level,
                model_tags=tracked.model_tags,
                pillar_path=tracked.pillar_path,
                disp_magnitude_atr=tracked.disp_magnitude_atr,
                original_sl=tracked.original_sl,
                zone_low=tracked.zone_low,
                zone_high=tracked.zone_high,
                signal_data_json=tracked.signal_data_json,
                entry_anchor=tracked.entry_anchor,
            )
            self.kpi.record_fill(
                at=now, ticket=snapshot.ticket, poi_id=tracked.poi_id,
                trigger=tracked.trigger, volume=snapshot.volume,
            )
            self.risk.on_trade_opened()  # re-arm the BE latch for THIS trade

    def _observe_closes(self, now: datetime, bar: Candle) -> None:
        """Position disappearance = closed (SL/TP or manual — broker truth).

        Honest local determination (CR2): when THIS closed bar's range can
        only have triggered one protective level, the outcome is KNOWN —
        an SL-piercing bar means a stop-loss close (loss → circuit breaker
        + same-level guard + sweep guard when a sweep level is tracked), a
        TP-reaching bar means a take-profit close (win → circuit breaker).
        SL-first is the same-bar tie-break (mirrors the backtest fill
        model). A bar reaching neither level leaves the outcome UNKNOWN
        and no guard is fed — the V1 limitation stays honest (the closing
        deal's exact price/kind/P/L is not reconstructed from MT5
        history).
        """
        bar_index = self._bar_index(bar)
        known = set(self._positions)
        seen = {snapshot.ticket for snapshot in self._broker_positions()}
        for ticket in sorted(known - seen):  # deterministic order
            tracked = self._positions.pop(ticket)
            self.risk.on_trade_closed(ticket)  # release the BE latch key
            win: bool | None = None
            kind = "broker_close"
            sl_level: float | None = None
            if tracked.direction is Direction.LONG:
                if tracked.sl is not None and bar.low <= tracked.sl:
                    win, kind, sl_level = False, "stop_loss", tracked.sl
                elif tracked.tp is not None and bar.high >= tracked.tp:
                    win, kind = True, "take_profit"
            else:
                if tracked.sl is not None and bar.high >= tracked.sl:
                    win, kind, sl_level = False, "stop_loss", tracked.sl
                elif tracked.tp is not None and bar.low <= tracked.tp:
                    win, kind = True, "take_profit"
            if win is not None:
                self._feed_risk_close(
                    tracked, win=win, sl_level=sl_level,
                    now=now, bar_index=bar_index,
                )
            self.kpi.record_trade_closed(
                at=now, ticket=ticket, kind=kind, win=win,
                poi_id=tracked.poi_id,
            )

    # ------------------------------------------------------------------ #
    # Exit management (decisions pure, application through the adapter)
    # ------------------------------------------------------------------ #
    def _manage_open_positions(self, bar: Candle, now: datetime) -> None:
        snapshots = {s.ticket: s for s in self._broker_positions()}
        atr = self._current_atr()
        for ticket in sorted(self._positions):  # deterministic order
            tracked = self._positions[ticket]
            snapshot = snapshots.get(ticket)
            if snapshot is None:
                continue  # closed mid-cycle (observed next cycle)
            decision: ExitDecision = self.risk.evaluate_exit(
                PositionState(
                    direction=tracked.direction,
                    entry_price=tracked.entry_price,
                    current_sl=snapshot.sl if snapshot.sl is not None else tracked.entry_price,
                    atr=atr,  # 0.0 disables the ATR-dependent BE gate
                    current_price=bar.close,
                    closed_close=bar.close,  # the just-closed bar (contract)
                    bar_index=self._bar_index(bar),
                ),
                now=now,
                fvg_context=tracked.fvg_context,
                trade_key=ticket,  # §28.1 one-shot is PER TRADE
            )
            if decision.action is RiskAction.EXIT:
                outcome = self.broker.close_position(
                    ticket, tracked.direction, tracked.volume
                )
                self.kpi.record_management(
                    at=now, op="close", ticket=ticket,
                    success=outcome.success, latency_ms=outcome.latency_ms,
                )
                if outcome.success:
                    self._positions.pop(ticket, None)
                    # Risk exit at the bar close price → exact P/L (CR2).
                    win = self._derive_close_win(tracked, bar.close)
                    if win is not None:
                        self._feed_risk_close(
                            tracked, win=win, sl_level=None,
                            now=now, bar_index=self._bar_index(bar),
                        )
                    self.kpi.record_trade_closed(
                        at=now, ticket=ticket, kind=decision.reason or "risk_exit",
                        win=win,
                        poi_id=tracked.poi_id,
                    )
            elif decision.action is RiskAction.MOVE_SL:
                outcome = self.broker.modify_sl(ticket, decision.new_sl)
                self.kpi.record_management(
                    at=now, op="modify_sl", ticket=ticket,
                    success=outcome.success, latency_ms=outcome.latency_ms,
                )
                if outcome.success:
                    # Latch ONLY on real success — keyed by THIS trade's
                    # ticket (Phase B fidelity fix 2026-09-12).
                    self.risk.on_be_applied(ticket)
                    tracked.sl = decision.new_sl

    # ------------------------------------------------------------------ #
    # Entry step (pipeline → risk gate → broker limit)
    # ------------------------------------------------------------------ #
    def _entry_step(self, bar: Candle, now: datetime) -> None:
        start = self._perf() if self._perf else None
        bar_index = self._bar_index(bar)
        # I4: retire terminal engine POIs (ids with resting pendings or
        # open positions retained; workflow-live + touch-window ids are
        # retained inside the adapter) before this bar's scan.
        self._prune_engine_state(bar_index)
        # Drive the REAL pipeline (M4 adapter protocol — scan + feed);
        # candidates arrive through submit_entry().
        self.adapter.generate_candidates(bar, bar_index, now)
        queued = list(self._entry_queue)
        self._entry_queue = []

        placed = blocked = rejected = 0
        for candidate in queued:
            request = EntryRequest(
                direction=candidate.direction,
                entry_price=candidate.entry_price,
                sl_price=candidate.sl_price,
                atr=self._current_atr(),
                current_bar=bar_index,
                now=now,
                equity=self._equity(),
                risk_fraction=self.config.risk_fraction,
                pip_value_per_lot=self.config.pip_value_per_lot,
                min_lots=self.config.min_lots,
                lot_step=self.config.lot_step,
                score=candidate.score,
                current_spread_price=self.config.spread_price,
                sweep_level=candidate.sweep_level,
                news_events=list(self.config.news_events),
                allowed_sessions=self.config.allowed_sessions,
            )
            decision: EntryDecision = self.risk.evaluate_entry(request)
            if decision.action is not RiskAction.ENTER:
                blocked += 1
                # OPT-4 (logging only): the EXISTING machine-readable block
                # code is the verdict; distance follows the OPT-1 convention.
                block_code = (
                    getattr(decision, "blocked_by", None)
                    or getattr(decision, "reason", None)
                    or "unknown"
                )
                self._block_reasons[block_code] = (
                    self._block_reasons.get(block_code, 0) + 1)
                join_keys = _menu_join_keys(candidate)
                self._block_log.append({
                    "poi_id": candidate.poi_id,
                    "route_id": candidate.route_id,
                    "reason": block_code,
                    "tier": join_keys.get("tier"),
                    "bar_index": bar_index,
                })
                if len(self._block_log) > _BLOCK_LOG_LIMIT:
                    del self._block_log[:-_BLOCK_LOG_LIMIT]
                self.kpi.record(
                    "entry_blocked", at=now,
                    r7_verdict=block_code,
                    reason=block_code,
                    distance_at_place_atr=_place_distance_atr(
                        candidate, bar.close, request.atr),
                    poi_id=candidate.poi_id,
                    route_id=candidate.route_id,
                    bar_index=bar_index,
                    **_menu_join_keys(candidate),
                )
                # F7: a risk block does not destroy the confirmation — the
                # adapter resubmits it next bar while its window is open.
                self._notify_candidate_outcome(
                    candidate, accepted=False, reason=block_code
                )
                continue  # nothing placed, nothing consumed (I2 parity)
            # F3 sizing KPI at the accepted-size choke point (dry-run,
            # deferred intent and real placement all carry this volume).
            self._record_sizing(now, bar_index, candidate, decision)
            # R7-O1 place validity (2026-12-05): the plan's own stop is
            # already behind the market -> dead thesis. REFUSE AND RETIRE:
            # a hard (non-session) reason evicts the pending confirmation,
            # so the route is never resubmitted and no R9 intent is armed
            # (deferral would re-offer the stale plan one bar later, since
            # R9's limit-touch path is already satisfied out there).
            if not plan_stop_valid(candidate.direction, candidate.sl_price,
                                   bar.close):
                blocked += 1
                self._block_reasons[SKIP_PLACE_THROUGH_STOP] = (
                    self._block_reasons.get(SKIP_PLACE_THROUGH_STOP, 0) + 1)
                self._block_log.append({
                    "poi_id": candidate.poi_id,
                    "route_id": candidate.route_id,
                    "reason": SKIP_PLACE_THROUGH_STOP,
                    "tier": _menu_join_keys(candidate).get("tier"),
                    "bar_index": bar_index,
                })
                if len(self._block_log) > _BLOCK_LOG_LIMIT:
                    del self._block_log[:-_BLOCK_LOG_LIMIT]
                self.kpi.record(
                    "place_skip", at=now,
                    reason=SKIP_PLACE_THROUGH_STOP,
                    poi_id=candidate.poi_id,
                    route_id=candidate.route_id,
                    bar_index=bar_index,
                    **_menu_join_keys(candidate),
                )
                self._notify_candidate_outcome(
                    candidate, accepted=False, reason=SKIP_PLACE_THROUGH_STOP
                )
                continue  # nothing placed, nothing consumed (I2 parity)
            # R7 fill-regime place guard (same shared policy as the
            # backtest runner): the MARKET reference (this bar's close)
            # having left the POI zone beyond the EXISTING FR-3 band means
            # no placement; the candidate stays retryable (the §11 one-shot
            # is consumed only on accepted placement). Machine-readable
            # KPI record.
            if not zone_place_allowed(
                    candidate.direction, candidate.zone_low, candidate.zone_high,
                    bar.close, request.atr):
                blocked += 1
                self.kpi.record(
                    "place_skip", at=now,
                    reason=SKIP_PLACE_FAR_FROM_ZONE,
                    # OPT-4: verdict + submit-bar geometry (logging only).
                    r7_verdict=SKIP_PLACE_FAR_FROM_ZONE,
                    distance_at_place_atr=_place_distance_atr(
                        candidate, bar.close, request.atr),
                    poi_id=candidate.poi_id,
                    trigger=getattr(candidate.trigger, "value", str(candidate.trigger)),
                    route_id=candidate.route_id,
                    bar_index=bar_index,
                    **_menu_join_keys(candidate),
                )
                # R9: the placement is deferred, not dropped — arm an
                # intent carrying the FULL accepted placement (design
                # 00_LOCKED/R9_PLACE_ON_REENTRY_DESIGN.md). Dedupe: one
                # intent per route per run, clock never refreshed; the
                # one-shot stays unburned until a real place.
                self.intents.arm(
                    candidate, decision.lots, bar_index,
                    rest_bars_for(candidate.detection_tf, candidate.is_m8,
                                  execution_tf=self.timeframe))
                # F7: the R9 intent already owns the per-bar retry for this
                # candidate, so the menu must stop resubmitting it.
                self._notify_candidate_outcome(
                    candidate, accepted=True, reason="deferred_intent"
                )
                continue
            if self.config.dry_run:
                # dry-run: the decision was evaluated and logged, but no
                # order reached the broker and the §11 one-shot is not
                # consumed. ``placed`` counts "would have placed" accepted
                # verdicts, not broker acks.
                placed += 1
                self.kpi.record(
                    "place_placed", at=now,
                    r7_verdict="placed",
                    distance_at_place_atr=_place_distance_atr(
                        candidate, bar.close, request.atr),
                    poi_id=candidate.poi_id,
                    route_id=candidate.route_id,
                    bar_index=bar_index,
                    dry_run=True,
                    **_menu_join_keys(candidate),
                )
                self._notify_candidate_outcome(
                    candidate, accepted=True, reason="dry_run"
                )
                continue
            outcome = self.broker.place_limit(
                OrderRequest(
                    symbol=self.broker.orders.symbol,
                    kind=OrderKind.LIMIT,
                    direction=candidate.direction,
                    volume=decision.lots,  # policy-sized (§28.7, single path)
                    price=candidate.entry_price,
                    sl=candidate.sl_price,
                    tp=candidate.tp_price,
                    comment=book_comment(candidate, candidate.route_id or ""),
                )
            )
            self.kpi.record_order_ack(
                at=now, latency_ms=outcome.latency_ms,
                success=outcome.success, retcode=outcome.retcode,
                ticket=outcome.ticket,
            )
            if outcome.success:
                placed += 1
                self.kpi.record(
                    "place_placed", at=now,
                    r7_verdict="placed",
                    distance_at_place_atr=_place_distance_atr(
                        candidate, bar.close, request.atr),
                    poi_id=candidate.poi_id,
                    route_id=candidate.route_id,
                    bar_index=bar_index,
                    dry_run=False,
                    **_menu_join_keys(candidate),
                )
                self._pendings[outcome.ticket] = _TrackedPending(
                    ticket=outcome.ticket,
                    poi_id=candidate.poi_id,
                    trigger=candidate.trigger,
                    route_id=candidate.route_id,
                    fvg_context=candidate.fvg_context(),
                    sweep_level=candidate.sweep_level,
                    placed_at=now,
                    # Locked ONE STORY rule (2026-11-15): the plan exactly
                    # as placed — liveness proof for the story guard.
                    entry_price=candidate.entry_price,
                    sl=candidate.sl_price,
                    tp=candidate.tp_price,
                    model_tags=candidate.model_tags,
                    pillar_path=candidate.pillar_path,
                    disp_magnitude_atr=candidate.disp_magnitude_atr,
                    original_sl=candidate.original_sl,
                    zone_low=candidate.zone_low,
                    zone_high=candidate.zone_high,
                    signal_data_json=candidate.signal_data_json,
                    entry_anchor=candidate.entry_anchor,
                    # FR fill-regime policy (R8): this pending's own
                    # lifetime in bars (H1→36 / H4, M8, D1→48), applied by
                    # _expire_pendings (§23 bars_open age convention).
                    rest_bars=rest_bars_for(
                        getattr(candidate, "detection_tf", None),
                        bool(getattr(candidate, "is_m8", False))),
                    # Fill-linkage identity (M6 audit fix): the broker
                    # matches a fill to this pending on these fields — the
                    # order's symbol/magic/comment carry to the position.
                    symbol=self.broker.orders.symbol,
                    magic=getattr(self.broker.orders, "magic", None),
                    comment=book_comment(candidate, candidate.route_id or ""),
                )
                accepted = getattr(self.adapter, "on_candidate_accepted", None)
                if accepted is not None:
                    accepted(candidate)  # consume the §11 one-shot
                # R9: an alive intent for this route is superseded by the
                # real order — drop it (never two orders for one route).
                intent = self.intents.find_alive(candidate)
                if intent is not None:
                    self.intents.mark_replaced(intent, bar_index)
            else:
                rejected += 1
                # F7: a broker rejection is not acceptance — the adapter
                # retries next bar while the confirmation's window is open.
                self._notify_candidate_outcome(
                    candidate, accepted=False,
                    reason=f"order_rejected:{outcome.retcode}",
                )
        latency = (self._perf() - start) * 1000.0 if self._perf else 0.0
        self.kpi.record_decision(
            at=now, latency_ms=latency, candidates=len(queued),
            placed=placed, blocked=blocked, rejected=rejected,
            bar_index=bar_index,
        )

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #
    def _derive_close_win(self, tracked, exit_price: float) -> bool | None:
        """Win/loss for a runner-issued close at a KNOWN price (exact)."""
        if tracked is None:
            return None
        if tracked.direction is Direction.LONG:
            return exit_price > tracked.entry_price
        return exit_price < tracked.entry_price

    def _feed_risk_close(
        self, tracked, *, win: bool, sl_level: float | None,
        now: datetime, bar_index: int,
    ) -> None:
        """CR2: feed a closed trade's outcome into the risk guards.

        Circuit breaker (win/loss) always; same-level guard when the close
        was a stop-loss (``sl_level`` known); sweep guard when the trade
        carried a sweep level and the close was a loss — the exact same
        feeding rule the backtest runner uses (never fabricated).
        """
        self.risk.record_result(win=win, at=now)
        if sl_level is not None:
            self.risk.record_sl_close(sl_level=sl_level, bar_index=bar_index)
        if not win and tracked.sweep_level not in (None, 0.0):
            self.risk.record_failed_sweep(
                sweep_level=tracked.sweep_level,
                bar_index=bar_index,
                is_long=tracked.direction is Direction.LONG,
            )

    def _prune_engine_state(self, bar_index: int) -> None:
        """I4: retire terminal engine POIs (workflow-live ids kept)."""
        engine = getattr(self.adapter, "engine", None)
        if engine is None:
            return  # protocol stubs without an engine keep everything
        prune = getattr(self.adapter, "prune_terminal_pois", None)
        retain = {t.poi_id for t in self._pendings.values() if t.poi_id}
        retain |= {p.poi_id for p in self._positions.values() if p.poi_id}
        # LEG 5 (design R3.1/F-2): an alive R9 intent is a live obligation
        # (it may still place) — its POI's dedup key must not retire under it.
        retain |= {i.candidate.poi_id for i in self.intents.alive_intents()
                   if getattr(i.candidate, "poi_id", None)}
        if callable(prune):
            prune(retain, bar_index)
        else:
            engine.prune_terminal(retain)

    def _current_atr(self) -> float:
        """ATR over the adapter's known series (0.0 until enough bars)."""
        from smc.utils.atr import latest_atr

        atr = latest_atr(list(self.adapter._candles), self.config.atr_period)
        return float(atr) if atr is not None else 0.0

    def _equity(self) -> float:
        """Account equity from the connector (broker truth for sizing)."""
        try:
            info = self.connector.account_info()
            if isinstance(info, dict):
                return float(info.get("equity", 0.0) or 0.0)
            return float(getattr(info, "equity", 0.0) or 0.0)
        except Exception:  # noqa: BLE001 — sizing needs a number, not a crash
            return 0.0
