"""Backtest runner — RiskEngine integration (Phase 6, Milestone 3).

Implements the LOCKED per-bar runner contract (SMC_PHASE_6_DESIGN.md §2 /
M3 instruction) as an M1 :class:`~smc.backtest.bar_loop.BarHandler`, so the
same loop that walked bars in M1 now drives the full risk composition:

1. UTC date change → ``RiskEngine.reset_day()``;
2. ``evaluate_friday_close(now)`` → close ALL positions + cancel ALL
   pendings (portfolio-level, once per bar, before anything else);
3. ``hard_cancel_pending(now, news_events)`` → cancel pending limits (§11);
4. per-position ``evaluate_exit`` (FVG invalidation on the CLOSED bar +
   PureRunner BE proposal) → apply EXIT / MOVE_SL through the M2 store,
   calling ``on_be_applied()`` ONLY after a successful simulated modify;
5. M2 fill model: pending-limit fills + physical SL/TP hits (same-bar
   SL-first rule); a fill calls ``on_trade_opened()``;
6. entry path: externally supplied candidate entries (M3 seam — full
   signal generation is later) run through ``evaluate_entry``; an ENTER
   decision places a pending limit into the M2 book with the POLICY-sized
   lots; a blocked decision places nothing;
7. state updates on every closed trade: ``record_result`` (breaker),
   ``record_sl_close`` (same-level guard), ``record_failed_sweep`` (sweep
   guard — recorded ONLY when the candidate carried a sweep level; never
   fabricated).

Boundary preserved: the RiskEngine stays pure (decisions only); every
broker-like mutation happens in the M2 stores. Injected time only —
``now`` is the bar clock; there is no wall-clock read and no MT5 import.

Same-bar sequencing note (deterministic): exits are evaluated BEFORE
physical SL/TP, so a risk exit wins the bar when both would fire (design
§2.2). BE modifies are applied against the CURRENT store SL; a position
whose SL was already moved does not re-propose (the PureRunner latch).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime

from smc.backtest.bar_loop import BarHandler
from smc.backtest.clock import BarClock
from smc.backtest.cost_model import CostConfig, CostModel
from smc.backtest.fill_model import CloseKind
from smc.backtest.intents import IntentBook
from smc.backtest.orders import PendingOrderBook
from smc.execution.order_identity import book_comment
from smc.backtest.positions import ClosedPosition, PositionStore
from smc.config.timeframe import Timeframe
from smc.core.candle import Candle
from smc.core.enums import Direction
from smc.risk.fill_regime_policy import (
    SKIP_PLACE_FAR_FROM_ZONE,
    SKIP_PLACE_THROUGH_STOP,
    market_reentered_zone,
    plan_stop_valid,
    rest_bars_for,
    zone_place_allowed,
)
from smc.risk.risk_engine import (
    BLOCK_NEWS,
    BLOCK_SESSION,
    EntryDecision,
    EntryRequest,
    ExitDecision,
    PositionState,
    RiskAction,
    RiskEngine,
)

__all__ = [
    "CandidateEntry",
    "RunnerConfig",
    "BacktestRunner",
    "BLOCKED_BY_NEWS",
    "BLOCKED_BY_SESSION",
]

# M4 sweep-level plumbing: the adapter records a candidate's sweep level
# on the pending order → fill ticket → losing close so the §28.6 sweep
# guard is fed (record_failed_sweep). No trigger in the frozen Phase 4 set
# exposes a sweep level on its signal yet, so the plumbing is complete but
# usually dormant — no sweep level is ever fabricated.

BLOCKED_BY_NEWS = BLOCK_NEWS
BLOCKED_BY_SESSION = BLOCK_SESSION


@dataclass(slots=True)
class CandidateEntry:
    """One externally supplied candidate entry (the M3 test seam).

    Full Stage 0–4 detection is deliberately out of M3 scope: tests (and a
    later M4+ integration) inject candidates; the runner converts them
    into a RiskEngine ``EntryRequest`` and, on ENTER, a pending limit in
    the M2 book. ``sweep_level`` / ``poi_id`` / ``trigger`` are optional
    identity for the sweep guard and the trade log.
    """

    direction: Direction
    entry_price: float
    sl_price: float
    tp_price: float | None = None
    score: float = 0.0
    sweep_level: float | None = None
    poi_id: str | None = None
    trigger: object | None = None
    route_id: str | None = None  # §11 event identity string (POI:trigger@bar)
    # M4: zero-arg callable → FvgContext | None, bound by the pipeline bridge
    # at construction (frozen dataclass — never mutated after creation).
    fvg_provider: object | None = None
    # Identity enrichment (logging only — never read by risk/fill/trigger
    # decisions): POI model tags, validation pillar path, displacement
    # magnitude in ATR units. None = unknown (never invented).
    model_tags: tuple | None = None
    pillar_path: str | None = None
    disp_magnitude_atr: float | None = None
    # Placement-time geometry (logging only — set once at creation, NEVER
    # overwritten by BE modifies: original_sl is the stop intended at
    # placement; zone bounds come from the route POI when available).
    original_sl: float | None = None
    zone_low: float | None = None
    zone_high: float | None = None
    signal_data_json: str | None = None
    # E1: first-class entry-anchor provenance from the trigger signal
    # (``signal.data["entry_anchor"]`` — e.g. "zone_edge_reanchor" /
    # "ob_proximal"). Logging/audit only; never read by risk/fill logic.
    # None = unknown (non-F triggers, legacy candidates — never invented).
    entry_anchor: str | None = None
    # Structural TP provenance (design lock 2026-10-05): "structural_swing"
    # when the TP came from the first-swing selector, "atr_fallback" when
    # the 4×ATR branch produced it, None = unknown/legacy. Logging/audit
    # only — never read by risk/fill logic.
    tp_source: str | None = None
    # FR fill-regime policy (R8 provenance, set by the pipeline bridge;
    # None = unknown/legacy → runner-timeframe §23 default applies).
    detection_tf: object | None = None
    is_m8: bool = False

    def fvg_context(self):
        """FVG context for this candidate (None when the signal supplies none).

        The M4 bridge binds ``fvg_provider`` (honest derivation only — see
        ``pipeline_bridge.fvg_context_for_route``); the M3 seam leaves it
        None so FVG invalidation is skipped for such trades.
        """
        provider = self.fvg_provider
        return None if provider is None else provider()


@dataclass(slots=True)
class RunnerConfig:
    """Sizing + environment inputs the runner threads into EntryRequest.

    ``risk_fraction`` stays a caller choice INSIDE the frozen §28.7 band —
    the policy layer clamps (single sizing path, no second path here).
    """

    equity: float = 10_000.0
    risk_fraction: float = 0.01
    pip_value_per_lot: float = 10.0
    min_lots: float = 0.01
    lot_step: float = 0.01
    allowed_sessions: tuple | list | None = None   # None = no session gate
    news_events: list = field(default_factory=list)
    # M4/I1: the runner's execution timeframe (drives the frozen §23
    # unfilled-order expiry: M5 = 12 / M1 = 30 bars) and the per-bar
    # spread input for the §28.5 spread gate (PRICE units; 0.0 leaves the
    # gate off — a caller enabling spread grading must configure it here).
    timeframe: Timeframe = Timeframe.M5
    spread_price: float = 0.0
    # V1 cost model (Tier-1, 2026-10-11): measurement configuration, NOT
    # strategy law — intentionally NOT a locked constant. Default prices
    # every close at zero cost (legacy zero-cost path reproduces exactly);
    # research runs set nonzero values explicitly. See
    # 06_RESEARCH/COST_MODEL_DESIGN.md.
    cost: CostConfig = field(default_factory=CostConfig)


@dataclass(slots=True)
class BlockedEntry:
    """Log record for a gated-out candidate (KPI/report data).

    Identity fields mirror the candidate (logging only — blocked reasons
    are counted exactly as before; these fields never gate anything).
    """

    bar_index: int
    now: datetime
    blocked_by: str
    poi_id: str | None = None
    trigger: object | None = None
    route_id: str | None = None
    # M-4: book attribution for risk blocks (None = unknown/legacy/unstamped).
    book_id: str | None = None


def _candidate_book_id(candidate) -> str | None:
    """M-4: book attribution from the candidate's menu stamp (None if unknown).

    Reads ``product_menu.book_id`` out of ``signal_data_json``; never reads
    any decision field. Returns ``None`` for legacy/unstamped candidates.
    """
    raw = getattr(candidate, "signal_data_json", None)
    if not raw:
        return None
    try:
        payload = json.loads(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None
    stamp = payload.get("product_menu")
    if not isinstance(stamp, dict):
        return None
    book = stamp.get("book_id")
    return str(book) if book else None


@dataclass(frozen=True, slots=True)
class RunnerResult:
    """Immutable snapshot of a completed run's reporting artifacts (M5).

    A pure projection over the stores — the runner stays usable without
    reports; :func:`smc.backtest.reports.build_report` consumes this.
    ``route_ids`` maps a CLOSED trade's ticket to its §11 event identity
    (``None``-free dict: identity-absent trades are simply not keyed).
    """

    closed: list  # list[ClosedPosition] — close order
    blocked: list  # list[BlockedEntry] — occurrence order
    route_ids: dict  # closed ticket → route_id string


class BacktestRunner(BarHandler):
    """Owns the per-bar order of operations over the M1/M2 primitives."""

    #: F7 runner capability advertisement: this runner reports outcomes
    #: (_notify_candidate_outcome), so a confirmed menu winner can be
    #: held across session boundaries and placed when session opens.
    supports_candidate_outcomes = True

    def __init__(
        self,
        *,
        risk_engine: RiskEngine,
        order_book: PendingOrderBook,
        position_store: PositionStore,
        config: RunnerConfig | None = None,
    ) -> None:
        self.risk = risk_engine
        self.orders = order_book
        self.positions = position_store
        # R9: deferred placements for R7-skipped candidates (see
        # 00_LOCKED/R9_PLACE_ON_REENTRY_DESIGN.md) — armed when the market
        # is far from the zone, placed on band re-entry or limit touch
        # within an R8-sized clock from signal time.
        self.intents = IntentBook()
        self.config = config if config is not None else RunnerConfig()
        # V1 cost model (Tier-1, 2026-10-11): bind the position store to a
        # pricer built from the run's cost config + ledger divisor. Fill
        # prices are untouched — costs are an additive close ledger only.
        self.positions.bind_cost_model(
            CostModel(config=self.config.cost,
                      pip_value_per_lot=self.config.pip_value_per_lot)
        )
        # I2 (coherence patch): RUNNING equity — starts at the configured
        # value and moves with realized P/L (see _record_close). Sizing
        # reads this, never the static config, after the first close.
        self._equity: float = self.config.equity
        self.blocked_log: list[BlockedEntry] = []
        self._fvg_by_ticket: dict[int, object] = {}   # ticket → FvgContext
        self._sweep_level_by_ticket: dict[int, float | None] = {}
        self._last_date: object | None = None
        # M3 seams (per-instance — never class-level mutable state):
        self._pending_entries: list[CandidateEntry] = []
        self._atr: float = 0.0  # current ATR for entries AND exits (M4 feeds)
        self._spread_price: float = 0.0
        # M4: optional pipeline adapter — when attached, the entry step
        # pulls candidate entries from real detection instead of the M3
        # submit_entry() test seam (see set_pipeline_adapter()).
        self._pipeline_adapter = None
        # M4: per-order context captured at placement, consumed at fill.
        self._sweep_by_order: dict[int, float | None] = {}
        self._fvg_by_order: dict[int, object] = {}
        # M5: §11 event identity captured at placement, moved to the fill
        # ticket at fill, and to the closed-tickets map on close —
        # ``result()`` projects it onto the closed-trade list.
        self._route_by_order: dict[int, str] = {}
        self._route_by_position: dict[int, str] = {}
        self._route_ids_closed: dict[int, str] = {}

    # ------------------------------------------------------------------ #
    # BarHandler entry point (called by the M1 BarLoop)
    # ------------------------------------------------------------------ #
    def on_bar(self, bar: Candle, bar_index: int, clock: BarClock) -> None:
        now = clock.now  # injected time — the ONLY clock in the loop
        self._maybe_reset_day(now)

        # 2. Portfolio-level Friday EOD (once per bar, first).
        if self.risk.evaluate_friday_close(now):
            self._close_everything(bar, bar_index, reason="friday_eod")
            self._cancel_all_pending()
            # R9: portfolio event — deferred placements die with it.
            self.intents.drop_all(bar_index, "dropped_portfolio_friday")
            return

        # 3. §11 news hard-cancel of pending limits.
        if self.config.news_events and self.risk.hard_cancel_pending(
            now, self.config.news_events
        ):
            self._cancel_all_pending()
            # R9: §11 kills resting orders — intents die with them.
            self.intents.drop_all(bar_index, "dropped_portfolio_news")

        # 3b. I1: feed ATR + spread per bar so the ATR-dependent gates
        # (PureRunner BE, §28.5 spread, same-level) are never silently
        # disabled in the integrated path. ATR comes from the pipeline
        # adapter's honest candle prefix (capped at this bar — no
        # lookahead); the M3 test seam keeps its explicit set_atr().
        if self._pipeline_adapter is not None:
            self.set_atr(self._pipeline_adapter.current_atr(bar_index))
        self.set_spread_price(self.config.spread_price)

        # 3c. C1: §23/§24 unfilled-order expiry — resting limits past the
        # frozen bars (M5 = 12 / M1 = 30; give-up backstop elsewhere) are
        # cancelled BEFORE this bar's fills are evaluated, so an expired
        # order can never fill. Affected POIs go TESTED through the
        # state machine (engine authority).
        self._expire_orders(bar_index)
        # 3c-i. R9: intent expiry — an intent whose R8 clock ends on this
        # bar is dropped BEFORE the re-entry step (it can never place on
        # its expiry bar; design §2a/§4).
        self.intents.expire_due(bar_index)

        # 4. Per-position risk exits (FVG invalidation + PureRunner BE).
        self._manage_open_positions(bar, bar_index, now)

        # 5. M2 fills: pending limits, then physical SL/TP (SL first).
        self._apply_fills(bar, bar_index)
        self._apply_physical_closes(bar, bar_index)

        # 6. Entry path: the M4 pipeline adapter (real detection) when
        #    attached, else the M3 candidate seam. Both end in the same
        #    risk-gated pending-limit placement. Runs BEFORE the R9 intent
        #    step so a same-bar in-band re-proposal places immediately and
        #    SUPERSEDES the alive intent (REPLACED) — never two orders for
        #    one route on the same bar (design §4).
        if self._pipeline_adapter is not None:
            # I4: retire terminal POIs (workflow-live + order/position-
            # tied ids retained by the adapter) before this bar's scan.
            self._prune_engine_state(bar_index)
            self._pipeline_adapter.generate_candidates(bar, bar_index, now)
        self._process_entries(bar, bar_index, now)

        # 5.5/7. R9: intent re-entry placements — AFTER the candidate step
        # (a re-proposal that placed immediately left nothing alive) and
        # AFTER this bar's fills (a bar-B placement cannot fill on B:
        # no lookahead, no retroactive fill). Insertion order.
        self._place_due_intents(bar, bar_index, now)

    # ------------------------------------------------------------------ #
    # Steps
    # ------------------------------------------------------------------ #
    def _maybe_reset_day(self, now: datetime) -> None:
        utc_date = now.date() if hasattr(now, "date") else None
        if self._last_date is not None and utc_date != self._last_date:
            self.risk.reset_day()
        self._last_date = utc_date

    def _close_everything(self, bar: Candle, bar_index: int, *, reason: str) -> None:
        """Close ALL open positions at the bar close (portfolio event)."""
        for position in list(self.positions.open_positions()):
            self._record_close(
                self.positions.close(
                    ticket=position.ticket,
                    exit_price=bar.close,
                    exit_bar=bar_index,
                    exit_at=bar.timestamp,
                    kind=reason,
                    exit_spread_price=self._spread_price,
                ),
                bar_index=bar_index,
            )

    def _cancel_all_pending(self) -> None:
        for order in self.orders.active():
            self.orders.cancel(order.ticket)

    def _expire_orders(self, bar_index: int) -> None:
        """C1: apply the frozen §23/§24 unfilled-order expiry (audit fix).

        ``PendingOrderBook.expired_by_section23`` / ``expired_by_give_up``
        cancel resting limits past their window (M5 = 12 / M1 = 30 bars;
        the 20-bar §24 give-up backstop for timeframes without a §23
        rule). Each affected POI is driven to TESTED through the engine's
        state machine (the sole §5 authority) via the adapter seam, and
        the runner's per-order context maps are cleaned up. Runs BEFORE
        fills each bar so an order reaching expiry on this bar can never
        fill on it.
        """
        expired = self.orders.expired_by_section23(bar_index, self.config.timeframe)
        expired += self.orders.expired_by_give_up(bar_index)
        for order in expired:
            self._sweep_by_order.pop(order.ticket, None)
            self._fvg_by_order.pop(order.ticket, None)
            self._route_by_order.pop(order.ticket, None)
            if self._pipeline_adapter is not None and order.poi_id is not None:
                bars_open = bar_index - order.placed_bar + 1
                self._pipeline_adapter.notify_order_expired(order.poi_id, bars_open)
    def _manage_open_positions(self, bar: Candle, bar_index: int, now: datetime) -> None:
        for position in list(self.positions.open_positions()):
            fvg_context = self._fvg_by_ticket.get(position.ticket)
            decision: ExitDecision = self.risk.evaluate_exit(
                PositionState(
                    direction=position.direction,
                    entry_price=position.entry_price,
                    current_sl=position.sl if position.sl is not None else position.entry_price,
                    atr=self._atr,  # injected ATR (0.0 disables the BE gate)
                    current_price=bar.close,
                    closed_close=bar.close,  # the just-closed bar (contract)
                    bar_index=bar_index,
                ),
                now=now,
                fvg_context=fvg_context,
                trade_key=position.ticket,  # §28.1 one-shot is PER TRADE
            )
            if decision.action is RiskAction.EXIT:
                record = self.positions.close(
                    ticket=position.ticket,
                    exit_price=bar.close,
                    exit_bar=bar_index,
                    exit_at=bar.timestamp,
                    kind=decision.reason or "risk_exit",
                    exit_spread_price=self._spread_price,
                )
                self._record_close(record, bar_index=bar_index)
            elif decision.action is RiskAction.MOVE_SL:
                # Simulated modify: succeed when it genuinely improves the
                # protective level (mirrors broker acceptance semantics).
                current = position.sl if position.sl is not None else position.entry_price
                improves = (
                    decision.new_sl > current
                    if position.direction is Direction.LONG
                    else decision.new_sl < current
                )
                if improves:
                    self.positions.modify_sl(position.ticket, decision.new_sl)
                    # Latch ONLY after "acceptance" — keyed by THIS trade's
                    # ticket so concurrent positions never un-latch it
                    # (Phase B fidelity fix 2026-09-12).
                    self.risk.on_be_applied(position.ticket)

    def _apply_fills(self, bar: Candle, bar_index: int) -> None:
        from smc.backtest.fill_model import fill_price, limit_filled

        for order in self.orders.active():  # placement order — deterministic
            if not limit_filled(order.direction, order.entry_price, bar):
                continue
            price = fill_price(order.direction, order.entry_price, bar)
            self.orders.cancel(order.ticket)
            position = self.positions.open(
                direction=order.direction,
                volume=order.volume,
                entry_price=price,
                sl=order.sl,
                tp=order.tp,
                entry_bar=bar_index,
                entry_at=bar.timestamp,
                symbol=order.symbol,
                poi_id=order.poi_id,
                trigger=order.trigger,
                model_tags=order.model_tags,
                pillar_path=order.pillar_path,
                disp_magnitude_atr=order.disp_magnitude_atr,
                original_sl=order.original_sl,
                zone_low=order.zone_low,
                zone_high=order.zone_high,
                signal_data_json=order.signal_data_json,
                entry_anchor=order.entry_anchor,
                tp_source=order.tp_source,
                entry_spread_price=self._spread_price,
            )
            # M4 identity/context capture at trade open: the pending order
            # carries the sweep level + FVG context its candidate was built
            # with; both attach to the fill's ticket here.
            # FVG mapping (design note §FVG): the context is the trigger
            # signal's OWN signal FVG when the signal can supply one
            # (Trigger F emits its origin FVG); otherwise it stays ABSENT
            # and FVG invalidation is skipped for this trade — geometry is
            # never invented (M4 constraint).
            self._sweep_level_by_ticket[position.ticket] = self._sweep_by_order.pop(
                order.ticket, None
            )
            route_id = self._route_by_order.pop(order.ticket, None)
            if route_id is not None:
                self._route_by_position[position.ticket] = route_id
            fvg_context = self._fvg_by_order.pop(order.ticket, None)
            if fvg_context is not None:
                self._fvg_by_ticket[position.ticket] = fvg_context
            self.risk.on_trade_opened()  # re-arm the BE latch for THIS trade

    def _apply_physical_closes(self, bar: Candle, bar_index: int) -> None:
        for record in self.positions.apply_bar(
            bar, bar_index, exit_spread_price=self._spread_price
        ):
            self._record_close(record, bar_index=bar_index)

    def _process_entries(self, bar: Candle, bar_index: int, now: datetime) -> None:
        for candidate in self._pending_entries:
            request = EntryRequest(
                direction=candidate.direction,
                entry_price=candidate.entry_price,
                sl_price=candidate.sl_price,
                atr=self._atr,
                current_bar=bar_index,
                now=now,
                equity=self._equity,  # I2: running equity, not the static config
                risk_fraction=self.config.risk_fraction,
                pip_value_per_lot=self.config.pip_value_per_lot,
                min_lots=self.config.min_lots,
                lot_step=self.config.lot_step,
                score=candidate.score,
                current_spread_price=self._spread_price,
                sweep_level=candidate.sweep_level,
                news_events=list(self.config.news_events),
                allowed_sessions=self.config.allowed_sessions,
            )
            decision: EntryDecision = self.risk.evaluate_entry(request)
            if decision.action is not RiskAction.ENTER:
                # M4: a BLOCKED entry consumes nothing — the candidate's POI
                # one-shot stays armed and may fire on a later bar (see
                # PipelineAdapter.on_candidates: the episode is marked fired
                # ONLY on an accepted placement).
                self.blocked_log.append(
                    BlockedEntry(bar_index=bar_index, now=now, blocked_by=decision.blocked_by or "unknown",
                                 poi_id=candidate.poi_id, trigger=candidate.trigger,
                                 route_id=candidate.route_id,
                                 book_id=_candidate_book_id(candidate))
                )
                self._notify_candidate_outcome(
                    candidate, accepted=False, reason=decision.blocked_by or "unknown"
                )
                continue
            # R7-O1 place validity (2026-12-05): a plan whose own stop has
            # already been traded through is a dead thesis — REFUSE AND
            # RETIRE. No R9 intent is armed, because deferral would simply
            # re-offer the stale plan one bar later (R9's limit-touch path is
            # already satisfied when the market sits beyond the limit). The
            # adapter sees a hard-block reason, so the pending confirmation is
            # evicted and the route is never resubmitted.
            if not plan_stop_valid(
                    candidate.direction, candidate.sl_price,
                    getattr(bar, "close", None)):
                self.blocked_log.append(
                    BlockedEntry(bar_index=bar_index, now=now,
                                 blocked_by=SKIP_PLACE_THROUGH_STOP,
                                 poi_id=candidate.poi_id, trigger=candidate.trigger,
                                 route_id=candidate.route_id)
                )
                self._notify_candidate_outcome(
                    candidate, accepted=False, reason=SKIP_PLACE_THROUGH_STOP
                )
                continue
            # R7 fill-regime place guard: a risk-accepted candidate whose
            # MARKET reference (this bar's close) has left the POI zone
            # beyond the EXISTING FR-3 band is NOT placed — the limit is
            # zone-anchored (FR-3.1), so the runaway signal is the market,
            # not the order. Machine-readable skip, retryable candidate
            # (the one-shot burns ONLY on accepted placement, so this
            # behaves exactly like news/session blocks; documented in
            # FR_FILL_REGIME_R7_R8_NOTE.md).
            if not zone_place_allowed(
                    candidate.direction, candidate.zone_low, candidate.zone_high,
                    getattr(bar, "close", None), self._atr):
                self.blocked_log.append(
                    BlockedEntry(bar_index=bar_index, now=now,
                                 blocked_by=SKIP_PLACE_FAR_FROM_ZONE,
                                 poi_id=candidate.poi_id, trigger=candidate.trigger,
                                 route_id=candidate.route_id)
                )
                # R9: the placement is deferred, not dropped — arm an
                # intent carrying the FULL accepted placement (design
                # 00_LOCKED/R9_PLACE_ON_REENTRY_DESIGN.md). Dedupe: one
                # intent per route per run, clock never refreshed; the
                # one-shot stays unburned until a real place.
                self.intents.arm(
                    candidate, decision.lots, bar_index,
                    rest_bars_for(candidate.detection_tf, candidate.is_m8,
                                  execution_tf=self.config.timeframe))
                self._notify_candidate_outcome(
                    candidate, accepted=True, reason="deferred_intent"
                )
                continue
            order = self._place_accepted(
                candidate, decision.lots, bar_index, now,
                rest_bars=rest_bars_for(candidate.detection_tf,
                                        candidate.is_m8,
                                        execution_tf=self.config.timeframe))
            # R9: an alive intent for this route is superseded by the real
            # order — drop it (never two orders for one route; design §3).
            intent = self.intents.find_alive(candidate)
            if intent is not None:
                self.intents.mark_replaced(intent, bar_index)
        self._pending_entries = []

    def _place_accepted(self, candidate: CandidateEntry, lots: float,
                        bar_index: int, now, *, rest_bars: int):
        """Place ONE pending limit for an ACCEPTED candidate (single path).

        The only placement path in the runner — used by the immediate
        (in-band) route AND by R9 intent re-entries, so both produce
        byte-identical orders, context maps, and one-shot consumption.
        ``rest_bars`` is the R8 clock for an immediate placement or the
        inherited remaining life for an intent placement (design §2a).
        """
        order = self.orders.place(
            direction=candidate.direction,
            entry_price=candidate.entry_price,
            sl=candidate.sl_price,
            tp=candidate.tp_price,
            volume=lots,  # policy-sized (sized_lots) — no second path
            placed_bar=bar_index,
            placed_at=now,
            poi_id=candidate.poi_id,
            trigger=candidate.trigger,
            # Order identity: a parallel-book candidate stamps its book id on
            # the menu stamp and gets an ``SMC-<TAG>-`` prefix; a production /
            # unstamped candidate returns the comment unchanged.
            comment=book_comment(candidate, candidate.route_id or ""),
            model_tags=candidate.model_tags,
            pillar_path=candidate.pillar_path,
            disp_magnitude_atr=candidate.disp_magnitude_atr,
            original_sl=candidate.original_sl,
            zone_low=candidate.zone_low,
            zone_high=candidate.zone_high,
            signal_data_json=candidate.signal_data_json,
            entry_anchor=candidate.entry_anchor,
            tp_source=candidate.tp_source,
            rest_bars=rest_bars,
            detection_tf=candidate.detection_tf,
        )
        # Identity/context ride along the order so the fill can attach
        # them to the trade (see _apply_fills).
        if candidate.sweep_level is not None:
            self._sweep_by_order[order.ticket] = candidate.sweep_level
        if candidate.route_id is not None:
            self._route_by_order[order.ticket] = candidate.route_id
        fvg_context = self._fvg_of_candidate(candidate)
        if fvg_context is not None:
            self._fvg_by_order[order.ticket] = fvg_context
        self._notify_candidate_accepted(candidate)
        self._notify_candidate_outcome(candidate, accepted=True, reason="placed")
        return order

    # ------------------------------------------------------------------ #
    # R9 — place-on-reentry intents (design: R9_PLACE_ON_REENTRY_DESIGN.md)
    # ------------------------------------------------------------------ #
    def _place_due_intents(self, bar: Candle, bar_index: int, now) -> None:
        """R9 step 5.5: place resting limits for re-entered intents.

        Runs AFTER this bar's fills (a bar-B placement cannot fill on B —
        no lookahead, no retroactive fill) and BEFORE the candidate entry
        step. Insertion order. A placement requires >= 3 remaining bars
        (>= 1 fill-eligible bar under the frozen §23 convention — design
        §2b: fewer would be a born-expired order, never fabricated).
        Re-entry = band re-entry (R7 geometry on this bar's close) OR
        limit touch (fill-model rule on this bar's range).
        """
        for intent in self.intents.alive_intents():
            remaining = intent.remaining_bars(bar_index)
            if remaining < 3:
                continue  # born-expired placement is never fabricated
            candidate = intent.candidate
            # R7-O1 (2026-12-05): a live intent does not earn a placement
            # while the plan's own stop is behind the market. The check is
            # re-tested every bar (it is validity, not a one-time verdict);
            # the R8 clock keeps governing the intent's life, so a bar that
            # fails here simply does not place and the intent expires
            # normally — never silently, and never fabricated.
            if not plan_stop_valid(
                    candidate.direction, candidate.sl_price,
                    getattr(bar, "close", None)):
                continue
            if not market_reentered_zone(
                    candidate.direction, candidate.zone_low,
                    candidate.zone_high, candidate.entry_price,
                    getattr(bar, "close", None), self._atr, bar=bar):
                continue
            order = self._place_accepted(candidate, intent.lots, bar_index,
                                         now, rest_bars=remaining)
            self.intents.mark_placed(intent, bar_index, order.ticket)

    # ------------------------------------------------------------------ #
    # M3 seams (replaced by real integration in M4+)
    # ------------------------------------------------------------------ #
    def submit_entry(self, candidate: CandidateEntry) -> None:
        """Queue a candidate entry for the NEXT bar's entry step (M3 seam)."""
        self._pending_entries.append(candidate)

    # ------------------------------------------------------------------ #
    # M4 — pipeline integration (real detection → validation → triggers)
    # ------------------------------------------------------------------ #
    def story_live_plans(self) -> list:
        """Everything in this book that may still trade (locked-story liveness).

        Read by ``PipelineAdapter`` for the ONE STORY rule: a resting limit,
        an open position or a live R9 intent all mean that plan is already
        being traded, so an identical plan arriving now must not place. Pure
        projection over the stores — never mutated, never an input to risk.
        """
        plans: list = list(self.orders.active())
        plans.extend(self.positions.open_positions())
        plans.extend(intent.candidate for intent in self.intents.alive_intents())
        return plans

    def set_pipeline_adapter(self, adapter) -> None:
        """Attach the M4 pipeline adapter (real detection each bar).

        The adapter is invoked as ``generate_candidates(bar, bar_index, now)``
        at the entry step of every bar; candidates it queues through
        :meth:`submit_entry` run the SAME risk-gated path as M3's seam.
        ``None`` detaches (falls back to the M3 seam only).
        """
        self._pipeline_adapter = adapter

    def _prune_engine_state(self, bar_index: int) -> None:
        """I4: drop terminal engine POIs whose state fully resolved.

        Retained ids: any POI with a resting pending limit or an open
        position in this runner's stores (its trade may still resolve).
        Workflow-live ids and POIs still inside the first-touch routing
        window are retained inside the adapter itself. Safe when no
        adapter is attached (backtest-only runs keep every POI the caller
        armed — there is no engine bookkeeping to prune).
        """
        adapter = self._pipeline_adapter
        prune = getattr(adapter, "prune_terminal_pois", None)
        if prune is None:
            return
        retain = {o.poi_id for o in self.orders.active() if o.poi_id}
        retain |= {p.poi_id for p in self.positions.open_positions() if p.poi_id}
        # LEG 5 (design R3.1/F-2): an alive R9 intent is a live obligation
        # (it may still place) — its POI's dedup key must not retire under it.
        retain |= {i.candidate.poi_id for i in self.intents.alive_intents()
                   if getattr(i.candidate, "poi_id", None)}
        prune(retain, bar_index)

    def current_equity(self) -> float:
        """I2: running account equity (config start + realized P/L).

        Unit note: ``realized_pnl`` is raw price×volume; it is converted
        to the account-currency units of ``equity`` via
        ``pip_value_per_lot`` — the exact inverse of the sizing formula's
        divisor (``sl_distance × pip_value_per_lot``), so a winning close
        of +1.0 raw P/L on a 10.0 pip-value symbol adds 10.0 to equity.
        """
        return self._equity

    def _fvg_of_candidate(self, candidate: CandidateEntry):
        """FVG context attached to a candidate (None when not supplied).

        The adapter (not the runner) owns the honest-derivation rule: it
        attaches a context ONLY when the trigger signal can supply a real
        FVG. The runner never invents geometry here.
        """
        getter = getattr(candidate, "fvg_context", None)
        if getter is None:
            return None
        try:
            return getter()
        except Exception:  # noqa: BLE001 — a broken adapter must not kill the bar
            return None

    def _notify_candidate_accepted(self, candidate: CandidateEntry) -> None:
        """Tell the adapter its candidate was ACCEPTED (one-shot consumption)."""
        callback = getattr(self._pipeline_adapter, "on_candidate_accepted", None)
        if callback is not None:
            callback(candidate)

    def _notify_candidate_outcome(self, candidate: CandidateEntry, *, accepted: bool, reason=None) -> None:
        """F7 runner->adapter seam: did this candidate get accepted this bar?

        Adapters without the seam (protocol stubs) simply keep their own
        semantics — the call is optional by contract.
        """
        notify = getattr(self._pipeline_adapter, "notify_candidate_outcome", None)
        if callable(notify):
            notify(candidate, accepted=accepted, reason=reason)

    def result(self) -> RunnerResult:
        """Snapshot the run's reporting artifacts (M5 seam — pure read).

        Collects the position store's closed-trade history, the blocked
        log, and the closed tickets' §11 route identities. No mutation,
        no clock, no MT5 — callable at any time; consume it with
        :func:`smc.backtest.reports.build_report`.
        """
        return RunnerResult(
            closed=self.positions.closed_positions(),
            blocked=list(self.blocked_log),
            route_ids=dict(self._route_ids_closed),
        )

    def set_atr(self, atr: float) -> None:
        """Inject the current ATR (M3 seam — M4/paper feed it per bar).

        Consumed by BOTH the entry gates/sizing (``EntryRequest.atr``) and
        the exit management (``PositionState.atr`` → PureRunner BE). ATR
        0.0 (the default) disables the ATR-dependent BE gate; FVG
        invalidation is ATR-independent and still works.
        """
        self._atr = atr

    def set_spread_price(self, spread: float) -> None:
        """Inject the current spread in PRICE units (M4/paper feed this)."""
        self._spread_price = spread

    def cancel_pending_for_poi(self, poi_id: str, bar_index: int | None = None) -> int:
        """M4: cancel every resting limit minted from ``poi_id``.

        The pipeline adapter calls this when the POI's §5 state dies
        (VIOLATED): a violated zone is a dead thesis, so its unfilled
        limit must not linger and fill later. Returns the count cancelled.
        R9: the POI's alive place-intent dies with it (``bar_index`` is
        optional bookkeeping for the intent event log).
        """
        cancelled = 0
        for order in self.orders.active():
            if order.poi_id == poi_id:
                self.orders.cancel(order.ticket)
                cancelled += 1
        self.intents.drop_for_poi(poi_id, bar_index if bar_index is not None else 0)
        return cancelled

    def set_fvg_context(self, ticket: int, fvg_context) -> None:
        """Attach an FvgContext to an open position (design §8.7 seam)."""
        self._fvg_by_ticket[ticket] = fvg_context

    # ------------------------------------------------------------------ #
    # State updates on closed trades
    # ------------------------------------------------------------------ #
    def _record_close(self, record: ClosedPosition, *, bar_index: int) -> None:
        self.risk.record_result(win=record.win, at=record.exit_at)
        # I2: running equity moves with realized P/L (currency conversion:
        # raw price×volume × pip value per lot — see current_equity).
        # V1 costs (Tier-1): equity moves with the NET ledger — gross minus
        # the close's cost ledger. Identical to legacy when costs are zero.
        self._equity += ((record.realized_pnl - record.cost_ledger)
                         * self.config.pip_value_per_lot)
        if record.kind == CloseKind.STOP_LOSS:
            self.risk.record_sl_close(sl_level=record.exit_price, bar_index=bar_index)
        # M4 sweep plumbing: a losing close on a trade whose candidate
        # carried a sweep level feeds the sweep guard. No level → nothing
        # recorded (never fabricated).
        sweep_level = self._sweep_level_by_ticket.pop(record.position.ticket, None)
        # M5: keep the §11 route identity reachable for the report snapshot.
        route_id = self._route_by_position.pop(record.position.ticket, None)
        if route_id is not None:
            self._route_ids_closed[record.position.ticket] = route_id
        if (
            not record.win
            and sweep_level is not None
            and sweep_level != 0.0
        ):
            self.risk.record_failed_sweep(
                sweep_level=sweep_level,
                bar_index=bar_index,
                is_long=record.position.direction is Direction.LONG,
            )
        self._fvg_by_ticket.pop(record.position.ticket, None)
        self.risk.on_trade_closed(record.position.ticket)  # release the BE key
