"""Phase 4 — Trigger E: double top/bottom + RSI(14) divergence (R1 §7).

Fixtures are generated programmatically so the RSI relationship at the two
pattern extremes is deterministic:

* bearish: closes rise strictly through the first top (RSI saturates 100),
  then decline + grind to an EQUAL second top (RSI < 100 → divergence);
* bullish: closes fall strictly through the first bottom (RSI 0), then a
  rally + drift to an EQUAL second bottom (RSI > 0 → divergence).

AMENDMENT E1A (2026-11-30): the neckline-break guard only scans bars during
which the second peak was knowable — ``peak2 + N(confirmation TF)``. On the
test M5 series N = 3, so PEAK_2 (33) is knowable at 36 and the break must be
live at or after that bar. The bars between PEAK_2 and KNOWABLE model the
observation-blind window that killed the only real pattern in six months.
"""

from smc.config.timeframe import Timeframe
from smc.config.model_type import ModelType
from smc.core.enums import Direction, TriggerType
from smc.core.poi import POI
from smc.core.zone import Zone
from smc.triggers.base_trigger import TriggerContext, structural_sl
from smc.triggers.trigger_e_rsi_divergence import RsiDivergenceTrigger
from smc.utils.atr import latest_atr

TF = Timeframe.M5

HIGH = 110.0
LOW = 95.0
PEAK_1 = 18      # first top/bottom index (after the RSI warm-up)
PEAK_2 = 33      # second (equal) top/bottom index
N_CONFIRM = Timeframe.n_bar_confirmation(TF)   # §27: 3 on the M5 test series
KNOWABLE = PEAK_2 + N_CONFIRM                  # first bar the pair is visible
BREAK_BAR = KNOWABLE                           # break live at knowability

#: Tail closes for the bearish fixture (neckline = 102.7).
SHORT_ABOVE = 103.4   # closes above the neckline (no break)
SHORT_BELOW = 102.0   # closes below the neckline (break)
#: Tail closes for the bullish fixture (neckline = 104.5).
LONG_ABOVE = 103.6    # closes below the neckline (no break)
LONG_BELOW = 105.4    # closes above the neckline (break)


def _bearish_rows(tail=(SHORT_ABOVE, SHORT_ABOVE, SHORT_BELOW)):
    """Strictly rising closes through PEAK_1, then drop + slow grind to an
    equal second high at PEAK_2 (RSI lower there), then the tail bars."""
    rows = []
    price = 99.0
    for _ in range(5):                      # idx 0..4
        price += 0.2
        rows.append((price, price + 0.3, price - 0.2, price))
    for _ in range(14):                     # idx 5..18 strict rise (RSI=100)
        price += 0.5
        rows.append((price, price + 0.2, price - 0.1, price))
    for _ in range(6):                      # idx 19..24 decline (neckline low)
        price -= 0.7
        rows.append((price, price + 0.2, price - 0.3, price))
    for _ in range(8):                      # idx 25..32 slow grind higher
        price += 0.15
        rows.append((price, price + 0.2, price - 0.1, price))
    rows.append((price, HIGH, price - 0.1, price))  # idx 33 second equal high
    for close in tail:
        rows.append((close + 0.2, close + 0.4, close - 0.3, close))
    return rows


def _bullish_rows(tail=(LONG_ABOVE, LONG_ABOVE, LONG_BELOW)):
    """Mirror image for the double bottom: strict decline to PEAK_1, rally +
    slow drift to an equal second low at PEAK_2 (RSI higher there), then the
    tail bars."""
    rows = []
    price = 108.0
    for _ in range(5):                      # idx 0..4
        price -= 0.2
        rows.append((price, price + 0.2, price - 0.3, price))
    for _ in range(14):                     # idx 5..18 strict decline (RSI=0)
        price -= 0.5
        rows.append((price, price + 0.1, price - 0.2, price))
    for _ in range(6):                      # idx 19..24 rally (neckline high)
        price += 0.7
        rows.append((price, price + 0.3, price - 0.2, price))
    for _ in range(8):                      # idx 25..32 slow drift lower
        price -= 0.15
        rows.append((price, price + 0.1, price - 0.2, price))
    rows.append((price, price + 0.1, LOW, price))  # idx 33 second equal low
    for close in tail:
        rows.append((close - 0.2, close + 0.3, close - 0.4, close))
    return rows


def _divergence_free_bearish_rows():
    """Equal second high whose RSI is NOT lower than the first top's.

    Both tops close a 14-bar strict rise, so RSI(14) = 100 at each. Levels
    are equal within tolerance, the second top is at the zone and the break
    is live at knowability — only ``r2 < r1`` fails.
    """
    rows = []
    price = 100.0
    for _ in range(5):                      # idx 0..4 mild decline
        price -= 0.3
        rows.append((price, price + 0.2, price - 0.3, price))
    for _ in range(14):                     # idx 5..18 rise -> top 1 (RSI 100)
        price += 0.5
        rows.append((price, price + 0.2, price - 0.1, price))
    for _ in range(15):                     # idx 19..33 rise -> top 2 (RSI 100)
        price += 0.2
        rows.append((price, price + 0.2, price - 0.1, price))
    # Equal-high wick on top 2 (the fixture's swing level is 110).
    rows[-1] = (rows[-1][0], HIGH, rows[-1][2], rows[-1][3])
    for close in (106.2, 106.2, 104.5):     # idx 34..36, break at knowability
        rows.append((close + 0.2, close + 0.4, close - 0.3, close))
    return rows


def _ctx(candles, swings, direction, bar=BREAK_BAR, from_bar=0, zone=None):
    if zone is None:
        if direction is Direction.SHORT:
            zone = Zone(
                top=HIGH + 5.0, bottom=HIGH - 5.0, direction=direction,
                timeframe=TF,
            )
        else:
            zone = Zone(top=LOW + 10.0, bottom=LOW, direction=direction, timeframe=TF)
    poi = POI(zone=zone, models=[ModelType.M6])
    return TriggerContext(
        poi=poi, candles=candles, swings=swings, bar_index=bar, from_bar=from_bar
    )


def test_bearish_double_top_with_divergence(candle_factory, swing_factory):
    candles = candle_factory(_bearish_rows(), timeframe=TF)
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    signal = RsiDivergenceTrigger().evaluate(_ctx(candles, swings, Direction.SHORT))
    assert signal is not None
    assert signal.trigger is TriggerType.E_RSI_DIVERGENCE
    assert signal.direction is Direction.SHORT
    # Entry at the neckline (lowest low between the two peaks).
    neckline = min(c.low for c in candles[PEAK_1 + 1 : PEAK_2 + 1])
    assert signal.entry_price == neckline
    # R5: pattern extreme plus 0.3×ATR completion-bar buffer (SHORT).
    assert signal.stop_reference == structural_sl(
        HIGH, Direction.SHORT,
        latest_atr(candles[:signal.completion_index + 1]))
    assert signal.stop_reference > HIGH  # buffer actually applied
    assert signal.completion_index == BREAK_BAR == KNOWABLE
    assert signal.expiry_bars == 15
    # R9 instrumentation: the knowability anchor is stamped on the signal.
    assert signal.data["knowable_at"] == KNOWABLE
    assert signal.completion_index >= signal.data["knowable_at"]


def test_bullish_double_bottom_with_divergence(candle_factory, swing_factory):
    candles = candle_factory(_bullish_rows(), timeframe=TF)
    swings = [
        swing_factory(candles, PEAK_1, False, level=LOW),
        swing_factory(candles, PEAK_2, False, level=LOW),
    ]
    signal = RsiDivergenceTrigger().evaluate(_ctx(candles, swings, Direction.LONG))
    assert signal is not None
    assert signal.direction is Direction.LONG
    neckline = max(c.high for c in candles[PEAK_1 + 1 : PEAK_2 + 1])
    assert signal.entry_price == neckline
    # R5: pattern extreme minus 0.3×ATR completion-bar buffer (LONG).
    assert signal.stop_reference == structural_sl(
        LOW, Direction.LONG,
        latest_atr(candles[:signal.completion_index + 1]))
    assert signal.stop_reference < LOW  # buffer actually applied
    assert signal.data["knowable_at"] == KNOWABLE


def test_no_signal_without_divergence(candle_factory, swing_factory):
    rows = _bearish_rows()
    # Second top LOWER than the first — not an equal/higher high (no pattern).
    candles = candle_factory(rows, timeframe=TF)
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH - 3.0),
    ]
    assert RsiDivergenceTrigger().evaluate(_ctx(candles, swings, Direction.SHORT)) is None


def test_no_signal_without_rsi_divergence(candle_factory, swing_factory):
    # Equal highs, at the zone, with a live break — only RSI fails (r2 == r1).
    candles = candle_factory(_divergence_free_bearish_rows(), timeframe=TF)
    swings = [
        swing_factory(candles, 18, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    signal = RsiDivergenceTrigger().evaluate(
        _ctx(candles, swings, Direction.SHORT, bar=BREAK_BAR)
    )
    assert signal is None


def test_no_signal_when_second_peak_outside_zone_band(candle_factory, swing_factory):
    candles = candle_factory(_bearish_rows(), timeframe=TF)
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    far_zone = Zone(top=125.0, bottom=120.0, direction=Direction.SHORT, timeframe=TF)
    ctx = _ctx(candles, swings, Direction.SHORT, zone=far_zone)
    assert RsiDivergenceTrigger().evaluate(ctx) is None


def test_no_signal_before_knowable(candle_factory, swing_factory):
    # The break is live at 34, but the pair is not knowable until 36.
    candles = candle_factory(
        _bearish_rows((SHORT_BELOW, SHORT_ABOVE, SHORT_ABOVE)), timeframe=TF
    )
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    for bar in (PEAK_2 + 1, KNOWABLE - 1):
        assert RsiDivergenceTrigger().evaluate(
            _ctx(candles, swings, Direction.SHORT, bar=bar)
        ) is None
    # ...and E1A does not retro-accept it: no break at knowability, no signal.
    assert RsiDivergenceTrigger().evaluate(
        _ctx(candles, swings, Direction.SHORT, bar=KNOWABLE)
    ) is None


def test_pre_knowable_break_does_not_kill_a_live_break_at_knowable(
    candle_factory, swing_factory
):
    # Break at 34 (blind window), recovered at 35, live break again at 36.
    # Before E1A the guard scanned [34, 36) and vetoed the 36 break.
    candles = candle_factory(
        _bearish_rows((SHORT_BELOW, SHORT_ABOVE, SHORT_BELOW)), timeframe=TF
    )
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    signal = RsiDivergenceTrigger().evaluate(
        _ctx(candles, swings, Direction.SHORT, bar=KNOWABLE)
    )
    assert signal is not None
    assert signal.completion_index == KNOWABLE


def test_visible_earlier_break_after_knowable_still_rejects(
    candle_factory, swing_factory
):
    # No break at knowability (36); first visible break at 37; close still
    # below at 38 — the 37 break is observable, so 38 must not fire.
    candles = candle_factory(
        _bearish_rows((SHORT_ABOVE, SHORT_ABOVE, SHORT_ABOVE, SHORT_BELOW, SHORT_BELOW)),
        timeframe=TF,
    )
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    trigger = RsiDivergenceTrigger()
    first = trigger.evaluate(_ctx(candles, swings, Direction.SHORT, bar=KNOWABLE + 1))
    assert first is not None and first.completion_index == KNOWABLE + 1
    assert trigger.evaluate(
        _ctx(candles, swings, Direction.SHORT, bar=KNOWABLE + 2)
    ) is None


def test_no_signal_at_knowable_without_a_break(candle_factory, swing_factory):
    candles = candle_factory(
        _bearish_rows((SHORT_ABOVE, SHORT_ABOVE, SHORT_ABOVE, SHORT_BELOW)),
        timeframe=TF,
    )
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    assert RsiDivergenceTrigger().evaluate(
        _ctx(candles, swings, Direction.SHORT, bar=KNOWABLE)
    ) is None


def test_n_source_is_confirmation_timeframe_not_execution_timeframe(
    candle_factory, swing_factory
):
    """R1a trap: N must come from the swings' series (H1 → 5), not the
    context's execution timeframe (which the router leaves at M5 → 3)."""
    assert Timeframe.n_bar_confirmation(Timeframe.H1) == 5
    assert Timeframe.n_bar_confirmation(TF) == 3
    h1_knowable = PEAK_2 + 5

    candles = candle_factory(
        _bearish_rows(
            (SHORT_ABOVE, SHORT_ABOVE, SHORT_BELOW, SHORT_BELOW, SHORT_BELOW)
        ),
        timeframe=Timeframe.H1,
    )
    swings = [
        swing_factory(candles, PEAK_1, True, level=HIGH),
        swing_factory(candles, PEAK_2, True, level=HIGH),
    ]
    trigger = RsiDivergenceTrigger()
    # A break is live from 36 on. Under the (wrong) M5 N=3 anchor this bar
    # would fire; the H1 anchor keeps E silent until 38.
    assert trigger.evaluate(
        _ctx(candles, swings, Direction.SHORT, bar=KNOWABLE)
    ) is None
    signal = trigger.evaluate(
        _ctx(candles, swings, Direction.SHORT, bar=h1_knowable)
    )
    assert signal is not None
    assert signal.data["knowable_at"] == h1_knowable == 38
