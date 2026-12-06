"""E1 — E-owned parallel book (research only) + Hybrid anchor invariants.

Design: ``06_RESEARCH/E_HYBRID_DESIGN.md`` §5.2 (option E1) and §6.2 (M1–M7).
Implementation note: ``06_RESEARCH/E1_PARALLEL_BOOK_IMPLEMENTATION_NOTE.md``.

What these tests pin down:

* the E book is built by **instance injection** only — the product default
  table (``PRODUCT_MENU_TIERS`` / ``_DAY_TRIGGERS``) is never narrowed, so the
  product path cannot silently start trading E-only ordering;
* a tag-owned table can only REMOVE triggers a tier already admitted (no tier
  map change, no mid-tier E injection);
* the Hybrid anchor rule (E2-1 / H2) is machine-assertable: a completion with
  ``peak2 < from_bar`` or ``completion < knowable_at`` fails loud, and missing
  anchor metadata fails closed;
* the two clocks stay separate: the episode window is 20 detection bars (O3)
  and E's own expiry is 15 bars from ``completion_index``;
* R7-O1 (through-stop refusal) applies to an E-stamped plan exactly as to A:
  the guard is in the shared runner seam and reads no trigger.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from smc.backtest.orders import PendingOrderBook
from smc.backtest.positions import PositionStore
from smc.backtest.runner import BacktestRunner, CandidateEntry, RunnerConfig
from smc.config.timeframe import Timeframe
from smc.core.candle import Candle
from smc.core.enums import Direction, TriggerType
from smc.execution.session_filter import Session
from smc.orchestration.product_menu_mtf import (
    MENU_EXPIRY_BARS,
    PRODUCT_MENU_TIERS,
    ProductMenuEngine,
)
from smc.orchestration.research_books import (
    ANCHOR_COMPLETION_BEFORE_KNOWABLE,
    ANCHOR_METADATA_MISSING,
    ANCHOR_PEAK2_BEFORE_ANCHOR,
    E_BOOK_TRIGGER,
    FUNNEL_STAGES,
    FunnelArithmeticError,
    HybridBookAudit,
    HybridCompletion,
    PreAnchorCompletion,
    assert_funnel_closes,
    e_research_tiers,
    first_zero_stage,
    product_default_unchanged,
    tag_owned_tiers,
)
from smc.risk.fill_regime_policy import (
    SKIP_PLACE_THROUGH_STOP,
    plan_stop_valid,
)
from smc.risk.risk_engine import RiskEngine
from smc.triggers.trigger_expiry import window_bars_for

TF = Timeframe.M5
TS = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)  # Tuesday, Asia


class _Signal:
    """Minimal stand-in for a ``TriggerSignal`` (only the read fields matter)."""

    def __init__(self, *, completion_index, peak1, peak2, knowable_at,
                 direction=Direction.SHORT):
        self.completion_index = completion_index
        self.direction = direction
        self.data = {
            "peak1_index": peak1,
            "peak2_index": peak2,
            "knowable_at": knowable_at,
        }


# ---------------------------------------------------------------------- #
# Tier injection — E book by instance, never by a global edit
# ---------------------------------------------------------------------- #
def test_e_book_narrows_day_to_e_and_mid_tiers_to_empty():
    tiers = e_research_tiers()
    day = tiers[0]
    assert day.name == "DAY"
    assert day.trigger_types == (TriggerType.E_RSI_DIVERGENCE,)
    assert day.detection_tf is Timeframe.D1
    assert tuple(day.confirmation_tfs) == (Timeframe.H1,)
    assert day.expiry_bars == MENU_EXPIRY_BARS
    for tier in tiers[1:]:
        assert tier.trigger_types == ()


def test_tag_owned_tiers_can_only_remove_admitted_triggers():
    tiers = e_research_tiers(PRODUCT_MENU_TIERS)
    assert len(tiers) == len(PRODUCT_MENU_TIERS)
    for base, narrowed in zip(PRODUCT_MENU_TIERS, tiers):
        assert narrowed.detection_tf is base.detection_tf
        assert narrowed.confirmation_tfs == base.confirmation_tfs
        assert narrowed.expiry_bars == base.expiry_bars
        # never a widening: (subset) and no new trigger can appear
        assert set(narrowed.trigger_types) <= set(base.trigger_types)


def test_trigger_outside_a_tier_is_never_injected():
    # The DAY tier admits every trigger (``_DAY_TRIGGERS``), so C survives
    # there; the mid tiers do NOT admit C (``_TIER_ADF``), so the narrowing
    # must leave them empty rather than injecting C onto them.
    tiers = tag_owned_tiers(TriggerType.C_ENDING_DIAGONAL)
    assert tiers[0].trigger_types == (TriggerType.C_ENDING_DIAGONAL,)
    assert all(not tier.trigger_types for tier in tiers[1:])


def test_product_default_table_is_untouched_by_building_the_book():
    _ = e_research_tiers()
    assert product_default_unchanged() is True
    day = PRODUCT_MENU_TIERS[0]
    assert set(day.trigger_types) == set(TriggerType)
    assert E_BOOK_TRIGGER in day.trigger_types


def test_parallel_book_does_not_leak_into_the_default_engine():
    book = ProductMenuEngine(symbol="E", tiers=e_research_tiers())
    default = ProductMenuEngine(symbol="PRODUCT")
    assert book.tier_for(Timeframe.D1).trigger_types == (
        TriggerType.E_RSI_DIVERGENCE,
    )
    assert default.tier_for(Timeframe.D1).trigger_types == tuple(TriggerType)
    # and the module global is still the full product table
    assert set(PRODUCT_MENU_TIERS[0].trigger_types) == set(TriggerType)


def test_two_books_coexist_with_different_admission():
    e_book = ProductMenuEngine(symbol="E", tiers=e_research_tiers())
    a_book = ProductMenuEngine(
        symbol="A", tiers=tag_owned_tiers(TriggerType.A_CHOCH)
    )
    assert e_book.tier_for(Timeframe.D1).trigger_types == (
        TriggerType.E_RSI_DIVERGENCE,
    )
    assert a_book.tier_for(Timeframe.D1).trigger_types == (
        TriggerType.A_CHOCH,
    )


# ---------------------------------------------------------------------- #
# Hybrid anchor audit (M3) — fail loud, fail closed
# ---------------------------------------------------------------------- #
def test_pre_anchor_peak2_is_named():
    completion = HybridCompletion(
        poi_id="p1", from_bar=100, peak1_index=90, peak2_index=95,
        knowable_at=100, completion_index=104,
    )
    assert completion.anchor_breaches == (ANCHOR_PEAK2_BEFORE_ANCHOR,)
    assert completion.pre_anchor is True


def test_completion_before_knowable_at_is_named():
    completion = HybridCompletion(
        poi_id="p1", from_bar=100, peak1_index=120, peak2_index=130,
        knowable_at=135, completion_index=131,
    )
    assert completion.anchor_breaches == (
        ANCHOR_COMPLETION_BEFORE_KNOWABLE,
    )


def test_valid_post_anchor_completion_has_no_breach():
    completion = HybridCompletion(
        poi_id="p1", from_bar=100, peak1_index=120, peak2_index=130,
        knowable_at=135, completion_index=136,
    )
    assert completion.anchor_breaches == ()
    assert completion.pre_anchor is False
    row = completion.as_row()
    assert row["pre_anchor"] == "NO"
    assert row["peak2_minus_from_bar"] == 30
    assert row["completion_minus_knowable_at"] == 1


def test_missing_anchor_metadata_fails_closed():
    completion = HybridCompletion(
        poi_id="p1", from_bar=None, peak1_index=120, peak2_index=130,
        knowable_at=135, completion_index=136,
    )
    assert completion.anchor_breaches == (ANCHOR_METADATA_MISSING,)


def test_audit_records_signal_metadata_and_raises_on_pre_anchor():
    audit = HybridBookAudit()
    good = _Signal(completion_index=136, peak1=120, peak2=130, knowable_at=135)
    audit.record(poi_id="p1", from_bar=100, signal=good)
    audit.assert_no_pre_anchor()  # no raise
    assert audit.evaluations == 0  # the tap increments this, not record()

    bad = _Signal(completion_index=104, peak1=90, peak2=95, knowable_at=100)
    audit.record(poi_id="p2", from_bar=100, signal=bad)
    assert len(audit.pre_anchor()) == 1
    with pytest.raises(PreAnchorCompletion) as excinfo:
        audit.assert_no_pre_anchor()
    assert "p2" in str(excinfo.value)


def test_audit_accepts_zero_completions():
    audit = HybridBookAudit()
    audit.assert_no_pre_anchor()
    assert audit.rows() == []


# ---------------------------------------------------------------------- #
# Funnel arithmetic (M2) + first-zero gate (M5)
# ---------------------------------------------------------------------- #
def _closed_counts() -> dict:
    return {
        "completions": 4,
        "c3_rejects": 1,
        "routes": 2,
        "completion_surplus": 1,
        "one_story_drops": 0,
        "not_submitted": 0,
        "submitted": 2,
        "placed": 1,
        "terminal_blocks": 1,
        "submitted_no_verdict": 0,
        "fills": 1,
        "unfilled": 0,
    }


def test_funnel_identities_close():
    assert_funnel_closes(_closed_counts())


def test_funnel_names_the_broken_seam():
    counts = _closed_counts()
    counts["placed"] = 2  # falsifies submitted == placed + blocks + no_verdict
    with pytest.raises(FunnelArithmeticError) as excinfo:
        assert_funnel_closes(counts)
    assert "submitted" in str(excinfo.value)


def test_funnel_rejects_missing_fields():
    counts = _closed_counts()
    counts.pop("completion_surplus")
    with pytest.raises(FunnelArithmeticError):
        assert_funnel_closes(counts)


def test_first_zero_stage_is_named_in_book_order():
    assert first_zero_stage({s: 1 for s in FUNNEL_STAGES}) is None
    funnel = {s: 1 for s in FUNNEL_STAGES}
    funnel["completions"] = 0
    funnel["routes"] = 0
    funnel["places"] = 0
    funnel["fills"] = 0
    assert first_zero_stage(funnel) == "completions"
    assert first_zero_stage({"detections": 0, "eligible": 0}) == "detections"


# ---------------------------------------------------------------------- #
# Two clocks (O3 untouched, E expiry own)
# ---------------------------------------------------------------------- #
def test_e_expiry_and_episode_window_are_separate():
    assert window_bars_for(TriggerType.E_RSI_DIVERGENCE) == 15
    assert MENU_EXPIRY_BARS == 20
    for tier in e_research_tiers():
        assert tier.expiry_bars == MENU_EXPIRY_BARS
    assert hasattr(ProductMenuEngine, "window_state_for")


# ---------------------------------------------------------------------- #
# R7-O1 parity — an E plan is refused through its stop like any other
# ---------------------------------------------------------------------- #
def _e_candidate(*, sl_price: float) -> CandidateEntry:
    return CandidateEntry(
        direction=Direction.LONG,
        entry_price=2495.0,
        sl_price=sl_price,
        score=10.0,
        poi_id="poi-e-1",
        route_id="DAY:E_RSI_DIVERGENCE@7",
        zone_low=2490.0,
        zone_high=2500.0,
        signal_data_json=json.dumps({
            "product_menu": {
                "tier": "DAY",
                "trigger": "E_RSI_DIVERGENCE",
                "window_end_ts": (TS + timedelta(hours=10)).isoformat(),
            }
        }),
    )


def _runner() -> BacktestRunner:
    runner = BacktestRunner(
        risk_engine=RiskEngine(),
        order_book=PendingOrderBook(),
        position_store=PositionStore(),
        config=RunnerConfig(
            allowed_sessions=(Session.ASIA, Session.LONDON, Session.NEW_YORK),
            timeframe=TF,
            spread_price=0.0,
        ),
    )
    runner.set_atr(2.0)
    return runner


def _bar(close: float) -> Candle:
    return Candle(
        timestamp=TS,
        open=close,
        high=close + 1.0,
        low=close - 1.0,
        close=close,
        timeframe=TF,
    )


def test_e_plan_through_its_stop_is_refused_and_retired():
    assert plan_stop_valid(Direction.LONG, 2489.0, 2488.0) is False
    runner = _runner()
    runner.submit_entry(_e_candidate(sl_price=2489.0))
    runner._process_entries(_bar(2488.0), 1, TS)

    assert len(runner.orders) == 0
    assert runner.intents.alive_intents() == []
    assert runner.blocked_log[-1].blocked_by == SKIP_PLACE_THROUGH_STOP


def test_e_plan_on_the_valid_side_still_places():
    runner = _runner()
    runner.submit_entry(_e_candidate(sl_price=2489.0))
    runner._process_entries(_bar(2495.5), 1, TS)

    assert len(runner.orders.active()) == 1
    assert runner.intents.alive_intents() == []
