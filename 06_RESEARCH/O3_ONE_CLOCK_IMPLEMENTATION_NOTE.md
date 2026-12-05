# O3 — ONE CLOCK (BAR-INDEX AUTHORITY) — IMPLEMENTATION NOTE

**Date:** 2026-12-03
**Authority:** Lead Architect — *O3 IMPLEMENT* (after `A_P2_WINDOW_GAP_DESIGN.md` `RECOMMENDED_OPTION: O3`
and `A_P1_WINDOW_STAMP_FORENSICS.md` `DIAGNOSIS_CONFIRMED: YES`)
**Status:** IMPLEMENTED + MEASURED on the frozen 6m window (A dual-run, B and C controls)
**`LOGIC_CHANGED: YES` — deadline encoding only.** `MENU_EXPIRY_BARS` (20), session hours (F‑1), C3,
R7, ONE‑STORY, lot and risk are untouched; `locked_constants.py` diff is empty.
**Deliverables:** this note · `06_RESEARCH/scripts/o3_one_clock_compare.py` (fail-loud comparator)

---

## 1. The defect, in one line

The engine carried two clocks for the same window: an **index** clock (20 detection bars, the frozen
F‑5 eligibility rule) and a **wall-clock** clock invented for the F7 retry deadline whenever the
window's last detection bar was still open (`sweep_close + 20 × detection-TF minutes`). The second
clock ignores weekend/holiday closures, so it can already be in the past when a confirmation is
queued — and `_resubmit_menu_pending` tests `now > deadline` **before** the session gate, so the
confirmation dies on the first bar after queueing while the index clock still holds its window open.
A‑P1 measured this on all three gap routes (stamps 49.0 / 49.0 / 44.0 h early, deadline already past
at queue 5/5, confirmations inside the bar window 5/5).

## 2. What now happens (the contract)

**Nothing estimates a deadline any more.** Three changes, one rule: *the bar count is the only
authority; a timestamp is only ever read from a CLOSED detection bar.*

| Layer | Before | After |
|---|---|---|
| `ProductMenuEngine._win` | `_window_end_ts(...) or sweep_close + 20 × det-minutes` | `_window_end_ts(...)` verbatim — `None` while the window bar is open, **never estimated** |
| candidate stamp | `window_end_ts` (always present, sometimes fabricated) | `window_end_ts` (may be `None`) **+ `window_end_bar_index`** = `sweep_index + expiry_bars` |
| `ProductMenuEngine.window_state_for(poi_id, sweep_ts)` | — (new) | `("closed", end_ts)` / `("open", None)` / `("unknown", None)` — `end_ts` is the **close of the closed bar** at the window's last index |
| `PipelineAdapter._menu_deadline` | stamp, else `sweep_ts + MENU_EXPIRY_BARS × det-minutes` | stamp only; no stamp → `None` (no invented deadline) |
| `PipelineAdapter.queue_menu_candidate` | hold only if a deadline is known | hold if a deadline is known **or** the stamp carries the bar index and the attached menu can resolve it |
| `PipelineAdapter._resubmit_menu_pending` | compare against the stored deadline | resolve the index clock **per bar**; expire only once it reports `closed` and `now > close` |

**Lookahead rule (requirement 1).** `window_state_for` reads only `self._series[tf]` — bars the engine
has already ingested — and returns `("closed", _close_ts(series[end_index]))` only when that index
exists. The timestamp is therefore always the close of a bar that has already closed; no branch of
the deadline derivation reads a bar whose close is after the current cycle. If a batched feed ever
ingests a detection bar whose close is beyond the exec bar (pre-existing engine semantics), the
deadline is *later* than the estimate would have been → the hold survives longer, never shorter, and
no forward information reaches a placement decision.

**Unresolvable holds are dropped, not leaked.** A pending whose episode the menu cannot locate
(`("unknown", None)`) is removed and counted as `menu_dropped_unknown_window` — a **new counter**,
always 0 in every run below, kept separate from `menu_expired_unplaced` so the record never claims a
window closed when the index clock simply had no episode. Without an attached menu that can resolve
the index (no `window_state_for`), a stamp-only candidate keeps the historical one-submit semantics:
no invented deadline and no unbounded hold.

**Unchanged by construction:** the 20-bar length and anchor, the session allow-list and the
20:00–24:00 gap, C3, R7, ONE‑STORY, consumption/one-shot, R9, §23 order expiry, lot/risk. The window
is **restored to F‑5**, not extended: a confirmation is held exactly as long as the bar count says.

## 3. Code surface

| File | Change |
|---|---|
| `04_SRC/smc/orchestration/product_menu_mtf.py` | `_win` no longer projects; stamp gains `window_end_bar_index`; new `window_state_for`; `MenuWinner.window_end_ts` documented as possibly `None` |
| `04_SRC/smc/orchestration/parallel_books.py` | `ParallelBookMenu.window_state_for` fan-out (first non-`unknown` book wins) |
| `04_SRC/smc/backtest/pipeline_adapter.py` | `_menu_deadline` (no fallback), `_menu_index_bounded`, `_menu_resolved_deadline`, `_drop_menu_pending`, `menu_dropped_unknown_window`; `queue_menu_candidate` / `_resubmit_menu_pending` reworked around the index clock |
| `04_SRC/tests/test_f5_f7_menu_lifecycle.py` | 4 new O3 tests + 2 rewritten (the old ones asserted the fabricated stamp) |
| `04_SRC/tests/test_parallel_books.py` | C‑1 test reads the window end from `window_state_for` instead of the (now `None`) stamp |
| `06_RESEARCH/scripts/branch_{a,b,c}_closeout_6m.py` | `_candidate` tap accepts the new `window_end_bar_index` kwarg (measurement only) |
| `06_RESEARCH/scripts/o3_one_clock_compare.py` | new: before/after + B/C identity proof, fail-loud |

No temporary production probe was added. The three measured instants (stamp, deadline, bar end) are
still read from the artefacts A‑P1 exported.

## 4. A — before → after (same window, same composition, dual-run)

`BRANCH_A_PROFILE=6m BRANCH_A_HINTS=1`, 35,725 M5 bars, 249 batches, `MENU_ERRORS=0`.

| Funnel | Before (baseline `a_isolation_baseline/run1`) | After (`o3_one_clock/a_run1`) | Δ |
|---|---:|---:|---:|
| completions | 120 | 120 | 0 |
| C3 rejects | 73 | 73 | 0 |
| **routes** | **47** | **47** | **0 — no route added or removed** |
| ONE‑STORY drops | 18 | 18 | 0 |
| claims (`menu_submitted`) | 29 | 29 | 0 |
| accepted (`menu_accepted`) | 24 | **29** | **+5** |
| window closed unplaced | 5 | **0** | **−5** |
| **placed** | **24** | **29** | **+5** |
| **fills** | **23** | **26** | **+3** |
| placed-but-unfilled | 1 | 3 | +2 |

`A_ROUTES_PLACES_FILLS: 47 / 24 / 23 → 47 / 29 / 26`.

Accounting closes on both books (asserted by the comparator): `completions = C3 + routes`;
`funnel submitted = routes`; `menu_submitted = menu_accepted + menu_expired_unplaced`;
`placed = fills + unfilled`; `menu_pending = 0`.

### 4.1 The five stamp-class routes, per route

All five were `menu_expired_unplaced` before; **all five were rescued** (`STAMP_CLASS_RESCUED: 5 / 5`).

| POI | Confirm (UTC) | Session | Before | After | Placed at | Filled |
|---|---|---|---|---|---|---|
| `poi-001020` | 2025-06-30 01:20 | asia | expired unplaced | **placed, unfilled** | 2025-06-30 01:15 † | no |
| `poi-002374` | 2025-08-12 06:05 | asia | expired unplaced | **filled** | 2025-08-12 06:00 † | 07:30 |
| `poi-011682` | 2025-10-12 22:15 | none (gap) | expired unplaced | **placed, unfilled** | 2025-10-13 00:00 | no |
| `poi-013832` | 2025-11-16 23:05 | none (gap) | expired unplaced | **filled** | 2025-11-17 00:00 | 00:05 |
| `poi-013339` | 2025-11-18 20:15 | none (gap) | expired unplaced | **filled** | 2025-11-19 00:00 | 00:05 |

† the harness stamps `placed_at_utc` with the placement bar's own instant; for the two in-session
routes that value precedes the recorded confirmation instant (`01:15` vs `01:20`, `06:00` vs `06:05`),
so it is a bar label, not proof of placement before confirmation. Recorded as-is, not corrected.

### 4.2 The two in-session rescues — a deviation from A‑P2 §6.3, stated openly

`A_P2_WINDOW_GAP_DESIGN.md` §6 test 3 expected `poi-001020` and `poi-002374` to **remain expired**
(the session-gap option was supposed to touch only the three gap routes). They do not: they were
inside their bar-counted window too, and their fabricated stamp was **1 h** early (A‑P1 §3: 15 routes
carry a 1 h gap, both of these among them), which is enough to expire them on the first resubmit bar
in-session. O3 expires only when the bar count is exhausted, so both are now legal — and both were
accepted. This is the rule doing what it says, not a widened scope: the affected population is
*every* confirmation whose window bar was still open, and A‑P1 measured that as 28 of 47 routes.
Test 3 as written belongs to the **O1/deferral** framing (a session-clock exception); under O3 the
governing statement is test 2 ("no early expiry on an estimate"), and `poi-001020` / `poi-002374`
satisfy it. No threshold, hour or tier was touched to produce this.

## 5. The measured hazard — R7 did not catch the stale plan

A‑P2 §1.3 predicted that at the first allowed bar `poi-013832` would arrive with price **through its
stop**. That is now measured on the placement instant (M1 close at 2025‑11‑17 00:00 UTC):

| POI | Side | Entry | Stop | Market at placement | Distance past stop | R7 | Outcome |
|---|---|---:|---:|---:|---:|---|---|
| `poi-013832` | short | 4078.849 | 4088.991 | **4094.638** | **5.65 through** | **admitted** | filled 00:05 at 4078.849 |
| `poi-013339` | short | 4073.375 | 4083.603 | 4073.355 | 0.02 (inside) | admitted | filled 00:05 |
| `poi-011682` | long | 4021.075 | 3998.009 | 4035.335 | 14.26 favourable-side | admitted | unfilled limit |

`skip_place_far_from_zone` stayed at **1** in both books — i.e. **R7's band did not refuse
`poi-013832`** and the plan was placed and filled with its stop already violated. The fill is at the
plan's own entry price; what happened to the position afterwards is not in this book (these artefacts
carry entries, not exits), so this note makes **no** outcome, expectancy or PF claim.

**Consequence for the Architect:** O3 hands staleness to the guards that exist (A‑P2 §5 point 4), and
one measurement now shows the guard's band is wide enough to admit a plan whose stop is 5.65 points
behind market. That is a **separate question** (R7 band adequacy / a staleness check at placement),
not a reason to re-open O3's clock: the window itself was never closed. It is recorded here and in
governance as the one measured trade-off of the change.

## 6. Controls — B and C must stay bit-identical (hard gate)

`BRANCH_{B,C}_PROFILE=6m BRANCH_{B,C}_HINTS=1`, same composition as their baselines.

| Branch | Baseline funnel (completions / C3 / routes / … / placed / fills) | After | CSVs | Verdict |
|---|---|---|---|---|
| **B** | 16 / 13 / **3** / 2 one-story / 1 submitted / **1** / **1** | identical | all six **byte-identical** (`c3_rejects`, `completions`, `episodes`, `fills`, `orders`, `routes`) | **B_IDENTICAL: YES** |
| **C** | 2 / 1 / **1** / 0 / **1** / **1** / **1** | identical | all six **byte-identical** | **C_IDENTICAL: YES** |

Summary diffs: **none**, after removing wall-clock keys and the new counter. `menu_dropped_unknown_window
= 0` in both. B and C never had a gap-spanning confirmation, so O3 is inert on both books — which is
exactly the falsifiable expectation A‑P2 §4 set.

## 7. Determinism and suite

- **A dual-run:** `a_run1` vs `a_run2` — normalised `summary.json` **equal** (0 diffs),
  `completions.csv` / `fills.csv` / `orders.csv` / `routes.csv` **byte-identical**,
  `ARTIFACT_SHA256` equal.
- **Suite:** `1580 passed, 7 skipped` (`python -m pytest tests`, exit 0). The tests added/rewritten
  pin: no estimate while the window bar is open; the index clock closing on exactly the window bar;
  an open-window hold surviving a past projection by two days and dying only after the bar closes;
  an unlocatable episode dropped and counted; the deadline never derived from the wall clock.

## 8. Disclosure — one discarded run pair

The first B and C runs were produced **before** their harness taps learned the new `window_end_bar_index`
kwarg. The taps raised `TypeError` inside the engine's per-bar error path, which the harness counts as
`MENU_ERROR` and continues — so both runs *completed* with C3/routing dead (B: `c3_rejects` 13 → 0,
routes 3 → 0). The comparator caught it immediately. Those artefacts are kept under
`results/o3_one_clock/{b,c}_run1.invalid_harness_tap/` (gitignored) and **every number in §6 comes
from the reruns on the fixed taps**. The A harness tap was fixed before its first run, so `a_run1` /
`a_run2` are clean (`MENU_ERRORS = 0`).

## 9. Errata closed by this round

- `A_ISOLATION_BASELINE_REPORT.md` §5.1/§5.2 and `ISOLATION_SYNTHESIS_A_B_C.md` §4: the mechanism
  sentence ("their one-shot window closed inside the off-session gap") is now **superseded in place**
  with a pointer here. The **3/6** figure stays as the historical product-path result for the
  recorded build and is **not rewritten**. After O3 the operative statement is not a ratio over the
  old six: the measured stamp-class population is five routes, **5 / 5 now place and 3 fill** (§4.1),
  while the six session-blocked instants of `F7_RESUBMIT_IMPLEMENTATION_NOTE.md` remain a replay
  bound, never a product-path rate. No rescue **rate** is claimed across the two populations.
- `F7_RESUBMIT_IMPLEMENTATION_NOTE.md` §1 gains a caveat: its 6/6 replay omitted the menu bound, the
  one-bar deferral **and** the stamped deadline (the thing O3 deletes), so it was never the product
  path.

## 10. Reproduction

```
# A dual-run (post-O3)
BRANCH_A_PROFILE=6m BRANCH_A_HINTS=1 BRANCH_A_OUT=06_RESEARCH/results/o3_one_clock/a_run1 \
  python 06_RESEARCH/scripts/branch_a_closeout_6m.py
BRANCH_A_PROFILE=6m BRANCH_A_HINTS=1 BRANCH_A_OUT=06_RESEARCH/results/o3_one_clock/a_run2 \
  python 06_RESEARCH/scripts/branch_a_closeout_6m.py

# controls
BRANCH_B_PROFILE=6m BRANCH_B_HINTS=1 BRANCH_B_OUT=06_RESEARCH/results/o3_one_clock/b_run1 \
  python 06_RESEARCH/scripts/branch_b_closeout_6m.py
BRANCH_C_PROFILE=6m BRANCH_C_HINTS=1 BRANCH_C_OUT=06_RESEARCH/results/o3_one_clock/c_run1 \
  python 06_RESEARCH/scripts/branch_c_closeout_6m.py

# comparison + identity proof (fails loud)
python 06_RESEARCH/scripts/o3_one_clock_compare.py
```

Artifacts are gitignored under `06_RESEARCH/results/o3_one_clock/`.

---

## RETURN BLOCK

```
O3_STATUS: PASS
A_ROUTES_PLACES_FILLS: 47/24/23 -> 47/29/26
STAMP_CLASS_RESCUED: 5 (of 5 measured: poi-001020 placed, poi-002374 filled, poi-011682 placed,
                      poi-013832 filled, poi-013339 filled)
B_IDENTICAL: YES (funnel 3/1/1; six CSVs byte-identical; 0 summary diffs)
C_IDENTICAL: YES (funnel 1/1/1; six CSVs byte-identical; 0 summary diffs)
A_DETERMINISM: PASS (run1 == run2, summary equal + 4 CSVs identical + ARTIFACT_SHA equal)
SUITE: 1580 passed / 7 skipped (exit 0)
LOGIC_CHANGED: YES - F7 deadline encoding only (no MENU_EXPIRY_BARS, session hour, C3, R7 policy,
               ONE-STORY, lot or risk change; locked_constants.py diff empty)
CODE_CHANGED: YES -
  04_SRC/smc/orchestration/product_menu_mtf.py
  04_SRC/smc/orchestration/parallel_books.py
  04_SRC/smc/backtest/pipeline_adapter.py
  04_SRC/tests/test_f5_f7_menu_lifecycle.py
  04_SRC/tests/test_parallel_books.py
  06_RESEARCH/scripts/branch_a_closeout_6m.py (tap only)
  06_RESEARCH/scripts/branch_b_closeout_6m.py (tap only)
  06_RESEARCH/scripts/branch_c_closeout_6m.py (tap only)
  06_RESEARCH/scripts/o3_one_clock_compare.py (new)
NEW_COUNTER: menu_dropped_unknown_window = 0 in A/B/C
HAZARD: poi-013832 placed with market 4094.638 vs stop 4088.991 (5.65 through); R7 admitted it and it
        filled at 00:05 -> R7 band adequacy is a NEW open question, not an O3 defect
DEVIATION FROM A-P2 §6.3: poi-001020 / poi-002374 were also rescued (in-session, 1 h early stamp);
  under O3 the governing test is §6.2 ("no early expiry on an estimate"), not §6.3's O1 framing
DISCARDED: first B/C run pair invalid (harness tap TypeError, MENU_ERROR) - kept aside, not used
NEXT_READY: Architect accept O3 + commit OR rollback
```
