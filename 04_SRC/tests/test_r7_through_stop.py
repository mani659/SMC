"""R7-O1 — through-stop place refusal (design lock 2026-12-05).

Rule (``06_RESEARCH/R7_STALE_PLAN_DESIGN.md`` O1, implemented here):

* At the immediate place seam, a plan whose own stop has already been
  traded through is a DEAD THESIS: REFUSE AND RETIRE — no order, no R9
  intent (deferral would re-offer the stale plan one bar later, because
  R9's limit-touch path is already satisfied beyond the limit).
* A live R9 intent is re-tested on every bar before it may place; the R8
  clock still governs its life, so a failing bar just does not place.
* Direction-aware and inclusive at the stop; fail closed when the stop or
  the price is unlocatable.
* R7 (``zone_place_allowed``) stays COMPOSITION-only — this rule does not
  widen it, and the zone band is not consulted here.

O3's clock (bar-index authority) is untouched: ``MENU_EXPIRY_BARS`` stays
20 and the window rule is not read by this guard.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from smc.backtest.orders import PendingOrderBook
from smc.backtest.pipeline_adapter import PipelineAdapter
from smc.backtest.positions import PositionStore
from smc.backtest.runner import BacktestRunner, CandidateEntry, RunnerConfig
from smc.config.timeframe import Timeframe
from smc.core.candle import Candle
from smc.core.enums import Direction
from smc.execution.session_filter import Session
from smc.orchestration.engine import PipelineEngine
from smc.orchestration.product_menu_mtf import MENU_EXPIRY_BARS, ProductMenuEngine
from smc.risk.fill_regime_policy import (
    SKIP_PLACE_FAR_FROM_ZONE,
    SKIP_PLACE_THROUGH_STOP,
    plan_stop_valid,
)
from smc.risk.risk_engine import RiskEngine

TF = Timeframe.M5
TS = datetime(2026, 11, 3, 0, 0, tzinfo=timezone.utc)  # Tuesday, Asia
SESSIONS = (Session.ASIA, Session.LONDON, Session.NEW_YORK)


# ---------------------------------------------------------------------- #
# Fixtures
# ---------------------------------------------------------------------- #
def _candidate(
    *,
    direction: Direction = Direction.LONG,
    entry_price: float = 2495.0,
    sl_price: float = 2489.0,
    poi_id: str = "poi-stop-1",
) -> CandidateEntry:
    return CandidateEntry(
        direction=direction,
        entry_price=entry_price,
        sl_price=sl_price,
        score=10.0,
        poi_id=poi_id,
        route_id="H4:A_CHOCH@0",
        zone_low=2490.0,
        zone_high=2500.0,
        # A bounded menu window, so the adapter HOLDS the confirmation in
        # ``_menu_pending`` and the retire contract is observable there.
        signal_data_json=json.dumps({
            "product_menu": {
                "tier": "H4",
                "window_end_ts": (TS + timedelta(hours=10)).isoformat(),
            }
        }),
    )


def _bar(close: float, *, low: float | None = None, high: float | None = None,
         ts: datetime = TS) -> Candle:
    return Candle(
        timestamp=ts,
        open=close,
        high=high if high is not None else close + 1.0,
        low=low if low is not None else close - 1.0,
        close=close,
        timeframe=TF,
    )


def _runner() -> BacktestRunner:
    runner = BacktestRunner(
        risk_engine=RiskEngine(),
        order_book=PendingOrderBook(),
        position_store=PositionStore(),
        config=RunnerConfig(
            allowed_sessions=SESSIONS,
            timeframe=TF,
            spread_price=0.0,
        ),
    )
    runner.set_atr(2.0)
    return runner


# ---------------------------------------------------------------------- #
# Unit — the pure predicate
# ---------------------------------------------------------------------- #
def test_long_is_valid_only_above_its_stop():
    assert plan_stop_valid(Direction.LONG, 2489.0, 2489.01) is True
    assert plan_stop_valid(Direction.LONG, 2489.0, 2489.0) is False   # at stop
    assert plan_stop_valid(Direction.LONG, 2489.0, 2488.99) is False  # through


def test_short_is_valid_only_below_its_stop():
    assert plan_stop_valid(Direction.SHORT, 2500.0, 2499.99) is True
    assert plan_stop_valid(Direction.SHORT, 2500.0, 2500.0) is False  # at stop
    assert plan_stop_valid(Direction.SHORT, 2500.0, 2500.01) is False  # through


def test_unlocatable_inputs_fail_closed():
    assert plan_stop_valid(Direction.LONG, None, 2495.0) is False
    assert plan_stop_valid(Direction.LONG, 2489.0, None) is False
    assert plan_stop_valid(Direction.LONG, float("nan"), 2495.0) is False
    assert plan_stop_valid(Direction.LONG, 2489.0, float("inf")) is False


def test_unknown_direction_fails_closed():
    assert plan_stop_valid(None, 2489.0, 2495.0) is False


def test_predicate_reads_no_band_and_no_zone():
    # The signature carries neither ATR nor zone bounds: this rule cannot be
    # widened by a band change, and R7's composition geometry is untouched.
    import inspect

    params = list(inspect.signature(plan_stop_valid).parameters)
    assert params == ["direction", "sl_price", "price"]


# ---------------------------------------------------------------------- #
# Integration — immediate place seam (refuse AND retire)
# ---------------------------------------------------------------------- #
def test_through_stop_refuses_and_arms_no_intent():
    runner = _runner()
    runner.submit_entry(_candidate(sl_price=2489.0))
    bar = _bar(2488.0)  # twice the stop distance through, as measured on the hazard
    runner._process_entries(bar, 1, TS)

    assert len(runner.orders) == 0                      # nothing placed
    assert runner.intents.alive_intents() == []         # nothing deferred
    assert runner.blocked_log[-1].blocked_by == SKIP_PLACE_THROUGH_STOP


def test_market_exactly_at_the_stop_is_refused():
    runner = _runner()
    runner.submit_entry(_candidate(sl_price=2489.0))
    runner._process_entries(_bar(2489.0), 1, TS)  # inclusive boundary

    assert len(runner.orders) == 0
    assert runner.intents.alive_intents() == []
    assert runner.blocked_log[-1].blocked_by == SKIP_PLACE_THROUGH_STOP


def test_short_through_stop_refused():
    runner = _runner()
    runner.submit_entry(_candidate(direction=Direction.SHORT, entry_price=2495.0,
                                   sl_price=2501.0))
    runner._process_entries(_bar(2501.5), 1, TS)

    assert len(runner.orders) == 0
    assert runner.intents.alive_intents() == []


def test_favourable_side_still_places():
    runner = _runner()
    runner.submit_entry(_candidate(sl_price=2489.0))
    runner._process_entries(_bar(2495.5), 1, TS)

    assert len(runner.orders.active()) == 1
    assert runner.intents.alive_intents() == []


def test_through_stop_retires_instead_of_deferring():
    """R7 would defer (arm an intent); R7-O1 must not.

    Same far-from-zone geometry that arms an intent when the plan is valid:
    the difference here is only the stop breach, and the refusal must not
    produce an intent that could place on the next bar.
    """
    runner = _runner()
    runner.submit_entry(_candidate(sl_price=2489.0))
    through = _bar(2488.0)  # outside the [2489, 2501] R7 band too
    runner._process_entries(through, 1, TS)

    assert runner.intents.alive_intents() == []
    reasons = [b.blocked_by for b in runner.blocked_log]
    assert SKIP_PLACE_THROUGH_STOP in reasons
    assert SKIP_PLACE_FAR_FROM_ZONE not in reasons  # validity is checked first


# ---------------------------------------------------------------------- #
# Integration — intent seam
# ---------------------------------------------------------------------- #
def test_live_intent_does_not_place_while_through_its_stop():
    runner = _runner()
    runner.submit_entry(_candidate(sl_price=2489.0))
    # Valid plan but far from the zone band [2489, 2501] -> R7 defers.
    runner._process_entries(_bar(2510.0, low=2509.0, high=2511.0), 0, TS)
    assert len(runner.intents.alive_intents()) == 1

    # Bar that would satisfy the limit touch (low <= 2495) but whose market
    # is through the stop: must not place.
    runner._place_due_intents(_bar(2488.0, low=2487.0, high=2489.0), 1, TS)
    assert len(runner.orders) == 0
    assert len(runner.intents.alive_intents()) == 1  # still armed, not expired

    # A valid bar that touches the limit places as before.
    runner._place_due_intents(_bar(2494.0, low=2493.0, high=2496.0), 2, TS)
    assert len(runner.orders.active()) == 1


# ---------------------------------------------------------------------- #
# Adapter contract — the refusal is a HARD block (retire, not retry)
# ---------------------------------------------------------------------- #
def test_adapter_retires_the_pending_on_a_through_stop_reason():
    menu = ProductMenuEngine(symbol="TEST")
    adapter = PipelineAdapter(PipelineEngine(), timeframe=TF, menu_confirmation=menu)
    runner = _runner()
    adapter.attach(runner)

    cand = _candidate()
    adapter.queue_menu_candidate(cand)
    assert adapter.menu_counters()["menu_pending"] == 1

    adapter.notify_candidate_outcome(
        cand, accepted=False, reason=SKIP_PLACE_THROUGH_STOP
    )
    counters = adapter.menu_counters()
    assert counters["menu_pending"] == 0          # retired, not held
    assert counters["menu_dropped_hard_block"] == 1
    assert "poi-stop-1" not in adapter._menu_claimed_pois


# ---------------------------------------------------------------------- #
# Regression — O3 clock untouched
# ---------------------------------------------------------------------- #
def test_o3_window_length_is_unchanged_by_the_place_rule():
    assert MENU_EXPIRY_BARS == 20
    assert hasattr(ProductMenuEngine, "window_state_for")
