"""Tests for F7 backtest candidate outcome parity and session resubmission.

Rulings & Design:
- 06_RESEARCH/F7_RESUBMIT_DESIGN.md
- Q1 session-boundary wakeup: skip submit when not is_allowed_session; submit on first allowed bar.
- Q2 spread NOT soft — session only (news, circuit breaker, spread, etc. are hard blocks).
- BacktestRunner advertises supports_candidate_outcomes = True and notifies adapter.
- R9 deferred_intent settles pending (accepted=True).
- ONE-STORY claim held while pending and released on eviction / expiry.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from smc.backtest.orders import PendingOrderBook
from smc.backtest.pipeline_adapter import PipelineAdapter
from smc.backtest.positions import PositionStore
from smc.backtest.runner import BacktestRunner, CandidateEntry, RunnerConfig
from smc.config.model_type import ModelType
from smc.config.timeframe import Timeframe
from smc.core.candle import Candle
from smc.core.enums import Direction, POIState, TriggerType
from smc.core.poi import POI
from smc.core.zone import Zone
from smc.execution.session_filter import Session
from smc.orchestration.engine import PipelineEngine
from smc.orchestration.product_menu_mtf import (
    MENU_EXPIRY_BARS,
    ProductMenuEngine,
)
from smc.risk.risk_engine import (
    BLOCK_CIRCUIT_BREAKER,
    BLOCK_NEWS,
    BLOCK_SESSION,
    BLOCK_SPREAD,
    RiskEngine,
)
from smc.triggers.base_trigger import Trigger, TriggerContext, TriggerSignal
from smc.triggers.trigger_router import TriggerRouter

# Monday 2026-11-02 21:00 UTC (in 20:00-24:00 off-hours gap)
OFF_HOURS_TS = datetime(2026, 11, 2, 21, 0, tzinfo=timezone.utc)
ASIA_OPEN_TS = datetime(2026, 11, 3, 0, 0, tzinfo=timezone.utc)
ALLOWED_SESSIONS = (Session.ASIA, Session.LONDON, Session.NEW_YORK)


class StubTrigger(Trigger):
    type = TriggerType.A_CHOCH

    def evaluate(self, context: TriggerContext) -> TriggerSignal | None:
        return None


def _menu() -> ProductMenuEngine:
    engine = ProductMenuEngine(symbol="TEST")
    engine._router = TriggerRouter(triggers=[StubTrigger()])
    return engine


def _candidate(
    poi_id: str = "poi-1",
    *,
    window_end_ts: datetime | None = None,
    entry_price: float = 2495.0,
    sl_price: float = 2489.0,
    score: float = 10.0,
    route_id: str = "H4:A_CHOCH@0",
) -> CandidateEntry:
    stamp = {
        "armed_ts": OFF_HOURS_TS.isoformat(),
        "tier": "H4",
        "detection_tf": "H4",
    }
    if window_end_ts is not None:
        stamp["window_end_ts"] = window_end_ts.isoformat()
    return CandidateEntry(
        direction=Direction.LONG,
        entry_price=entry_price,
        sl_price=sl_price,
        score=score,
        poi_id=poi_id,
        route_id=route_id,
        zone_low=2490.0,
        zone_high=2500.0,
        signal_data_json=json.dumps({"product_menu": stamp}),
    )


def _bar(stamp: datetime, *, close: float = 2495.0, low: float = 2490.0, high: float = 2500.0) -> Candle:
    return Candle(
        timestamp=stamp,
        open=close,
        high=high,
        low=low,
        close=close,
        timeframe=Timeframe.M5,
    )


def _make_backtest_env(*, allowed_sessions=ALLOWED_SESSIONS, risk_engine=None):
    risk = risk_engine or RiskEngine()
    runner = BacktestRunner(
        risk_engine=risk,
        order_book=PendingOrderBook(),
        position_store=PositionStore(),
        config=RunnerConfig(
            allowed_sessions=allowed_sessions,
            timeframe=Timeframe.M5,
            spread_price=0.0,
        ),
    )
    menu = _menu()
    adapter = PipelineAdapter(
        PipelineEngine(),
        timeframe=Timeframe.M5,
        menu_confirmation=menu,
    )
    adapter.attach(runner)
    return runner, adapter


def test_backtest_runner_supports_candidate_outcomes():
    """F7 parity requirement: BacktestRunner advertises candidate outcome support."""
    assert BacktestRunner.supports_candidate_outcomes is True


def test_session_block_pending_and_places_on_session_open():
    """Q1 / F7: Candidate arriving in off-hours is held and placed on session open."""
    runner, adapter = _make_backtest_env()
    deadline = ASIA_OPEN_TS + timedelta(hours=10)
    cand = _candidate("poi-session-1", window_end_ts=deadline)

    # 1. Candidate queued during off-hours (21:00 UTC)
    adapter.queue_menu_candidate(cand)
    assert adapter.menu_counters()["menu_pending"] == 1
    assert adapter.menu_counters()["menu_submitted"] == 1

    # 2. Pipeline generates candidates at 21:00 UTC (off-hours)
    bar_off = _bar(OFF_HOURS_TS)
    adapter.generate_candidates(bar_off, 0, OFF_HOURS_TS)
    # Session-boundary wakeup (Q1): skipped submitting to runner during off-hours
    assert len(runner._pending_entries) == 0
    assert len(runner.orders.active()) == 0
    assert adapter.menu_counters()["menu_pending"] == 1

    # 3. Pipeline generates candidates at 00:00 UTC (Asia session open)
    bar_open = _bar(ASIA_OPEN_TS)
    adapter.generate_candidates(bar_open, 36, ASIA_OPEN_TS)
    # Submitted to runner on opening bar!
    assert len(runner._pending_entries) == 1

    # 4. Runner processes entry for bar_open
    runner._process_entries(bar_open, 36, ASIA_OPEN_TS)
    assert len(runner.orders.active()) == 1
    order = runner.orders.active()[0]
    assert order.poi_id == "poi-session-1"

    # Outcome settled: pending popped, accepted incremented
    counters = adapter.menu_counters()
    assert counters["menu_pending"] == 0
    assert counters["menu_accepted"] == 1


def test_hard_block_evicts_from_pending_and_releases_claim():
    """Q2 / R4: Hard block (news, breaker, spread) evicts pending candidate immediately."""
    runner, adapter = _make_backtest_env()
    deadline = ASIA_OPEN_TS + timedelta(hours=10)
    cand = _candidate("poi-hard-1", window_end_ts=deadline)

    adapter.queue_menu_candidate(cand)
    assert adapter.menu_counters()["menu_pending"] == 1
    assert "poi-hard-1" in adapter._menu_claimed_pois

    # Outcome notify with hard block: news
    adapter.notify_candidate_outcome(cand, accepted=False, reason=BLOCK_NEWS)

    counters = adapter.menu_counters()
    assert counters["menu_pending"] == 0
    assert counters["menu_dropped_hard_block"] == 1
    assert "poi-hard-1" not in adapter._menu_claimed_pois
    assert "poi-hard-1" not in adapter._routed


def test_spread_block_is_hard_and_evicts():
    """Q2 ruling: Spread is NOT soft — spread block evicts pending."""
    runner, adapter = _make_backtest_env()
    deadline = ASIA_OPEN_TS + timedelta(hours=10)
    cand = _candidate("poi-spread-1", window_end_ts=deadline)

    adapter.queue_menu_candidate(cand)
    assert adapter.menu_counters()["menu_pending"] == 1

    # Outcome notify with BLOCK_SPREAD
    adapter.notify_candidate_outcome(cand, accepted=False, reason=BLOCK_SPREAD)

    counters = adapter.menu_counters()
    assert counters["menu_pending"] == 0
    assert counters["menu_dropped_hard_block"] == 1
    assert "poi-spread-1" not in adapter._menu_claimed_pois


def test_r9_deferred_intent_settles_pending():
    """R4 / R7 / R9: Far-from-zone skip hands off to R9 IntentBook and settles pending."""
    runner, adapter = _make_backtest_env()
    deadline = ASIA_OPEN_TS + timedelta(hours=10)
    # Entry price 2495, but current market close is 2530 (far from 2490..2500 zone)
    cand = _candidate("poi-r9-1", window_end_ts=deadline, entry_price=2495.0)

    adapter.queue_menu_candidate(cand)
    assert adapter.menu_counters()["menu_pending"] == 1

    # Bar at Asia open, market far from zone
    bar_open = _bar(ASIA_OPEN_TS, close=2550.0)
    runner._atr = 1.0
    adapter.generate_candidates(bar_open, 0, ASIA_OPEN_TS)
    assert len(runner._pending_entries) == 1

    runner._process_entries(bar_open, 0, ASIA_OPEN_TS)
    # R7 place guard skipped placement, armed R9 intent
    assert len(runner.orders.active()) == 0
    assert len(runner.intents.alive_intents()) == 1

    # Outcome settled: pending popped (accepted=True reason="deferred_intent")
    counters = adapter.menu_counters()
    assert counters["menu_pending"] == 0
    assert counters["menu_accepted"] == 1


def test_deadline_expiry_releases_claim_and_story():
    """R3 / R5: Past deadline, pending candidate expires unplaced and claim is freed."""
    runner, adapter = _make_backtest_env()
    deadline = OFF_HOURS_TS + timedelta(hours=1)
    cand = _candidate("poi-exp-1", window_end_ts=deadline)

    adapter.queue_menu_candidate(cand)
    assert adapter.menu_counters()["menu_pending"] == 1
    assert "poi-exp-1" in adapter._menu_claimed_pois

    # Resubmit past deadline
    past_ts = deadline + timedelta(minutes=5)
    adapter._resubmit_menu_pending(past_ts)

    counters = adapter.menu_counters()
    assert counters["menu_pending"] == 0
    assert counters["menu_expired_unplaced"] == 1
    assert "poi-exp-1" not in adapter._menu_claimed_pois
    assert "poi-exp-1" not in adapter._routed


def test_one_story_holds_during_pending_and_drops_duplicates():
    """R5: While a candidate is pending in _menu_pending, duplicate story is dropped."""
    runner, adapter = _make_backtest_env()
    deadline = ASIA_OPEN_TS + timedelta(hours=10)
    cand1 = _candidate("poi-story-1", window_end_ts=deadline)

    adapter.queue_menu_candidate(cand1)
    assert adapter.menu_counters()["menu_pending"] == 1

    # Candidate 2 with identical plan
    cand2 = _candidate("poi-story-2", window_end_ts=deadline)
    adapter.queue_menu_candidate(cand2)

    # Candidate 2 dropped as duplicate story
    assert adapter.menu_counters()["menu_pending"] == 1
    assert adapter._story_stats["duplicate_story_menu"] == 1
