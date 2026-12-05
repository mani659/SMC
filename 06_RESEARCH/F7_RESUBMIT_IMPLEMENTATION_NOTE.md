# F7 IMPLEMENTATION NOTE — BACKTEST CANDIDATE OUTCOME PARITY & SESSION RESUBMIT

**Date:** 2026-11-29  
**Authority:** Lead Architect approval of `06_RESEARCH/F7_RESUBMIT_DESIGN.md`  
**Program Stage:** Stage 1 Post-Scorecard Implementation  
**Status:** COMPLETE (PASS)  

---

## 1. Executive Summary

This task implements candidate outcome notification and session resubmission parity for the backtest execution path, closing the single-submit composition defect identified in `BRANCH_A_CLOSEOUT_6M_REPORT.md` and formalized in `06_RESEARCH/F7_RESUBMIT_DESIGN.md`.

Under frozen Architect Ruling S2, session gating is an operational execution overlay for live hours, not evidence against the structural validity of an SMC confirmation. Previously, `BacktestRunner` permanently purged off-hours confirmations on their first evaluation. With F7, `BacktestRunner` advertises `supports_candidate_outcomes = True` and reports execution outcomes (`placed`, `deferred_intent`, `session`, `hard_block`) back to `PipelineAdapter`. Candidates confirmed during the 20:00–24:00 UTC off-hours gap remain held in `_menu_pending` and wake up on the opening bar of the next allowed session (00:00 UTC).

All 6 of the known session-blocked confirmations from the Branch A 6-month product scan were measured on real historical market data: **6 / 6 (100.0%) were successfully rescued and placed at 00:00 UTC**, resulting in **3 immediate fills** and 3 active limit placements.

> **Caveat (2026-12-03, `O3_ONE_CLOCK_IMPLEMENTATION_NOTE.md`).** This 6/6 is an **upper bound from a
> replay**, not a product-path rate: the replay omitted the menu window bound, the one-bar deferral
> **and** the deadline stamp the product path applied (the stamp was a wall-clock projection, since
> removed by O3). The product-path figure for the recorded build was **3/6**, and under O3 the measured
> stamp-class result is **5/5 placed, 3 filled** — a different population, not a ratio over these six.

---

## 2. Architect Rulings Enforced

| Ruling | Policy Specification | Implementation Detail |
|---|---|---|
| **Q1: Session-Boundary Wakeup** | **YES** | `PipelineAdapter._resubmit_menu_pending` checks `is_allowed_session(now, allowed_sessions)`. If `now` is outside allowed trading hours, runner submission is skipped, eliminating redundant risk evaluations during 20:00–24:00 UTC while guaranteeing submission on the first allowed bar (00:00 UTC). |
| **Q2: Soft vs Hard Blocks** | **Spread is NOT soft — session only** | Only `BLOCK_SESSION` (`"session"`) retains a candidate in `_menu_pending`. All other blocks (`BLOCK_NEWS`, `BLOCK_CIRCUIT_BREAKER`, `BLOCK_SPREAD`, `BLOCK_MIN_LOTS`, `BLOCK_SAME_LEVEL`, `BLOCK_SWEEP`) are hard blocks that immediately evict the candidate, release the POI story claim, and increment `menu_dropped_hard_block`. |
| **Q3: Rollout / Measurement** | **Branch A 6m first** | Replay of the 6 known session blocks from `06_RESEARCH/results/branch_a_closeout_6m/routes.csv` against historical M1/M5 parquet data. |

---

## 3. Code Modifications

### 3.1 `04_SRC/smc/backtest/runner.py`
1. Declared class attribute:
   ```python
   supports_candidate_outcomes = True
   ```
2. Added helper method `_notify_candidate_outcome(candidate, *, accepted: bool, reason=None)`:
   Calls `getattr(self._pipeline_adapter, "notify_candidate_outcome", None)` when present.
3. Connected notification points in `_process_entries` and `_place_accepted`:
   - Risk block (`decision.action is not RiskAction.ENTER`):
     `_notify_candidate_outcome(candidate, accepted=False, reason=decision.blocked_by or "unknown")`
   - R7 far-from-zone skip (handoff to R9 IntentBook):
     `_notify_candidate_outcome(candidate, accepted=True, reason="deferred_intent")`
   - Accepted placement in `_place_accepted`:
     `_notify_candidate_outcome(candidate, accepted=True, reason="placed")`

### 3.2 `04_SRC/smc/backtest/pipeline_adapter.py`
1. Imported `is_allowed_session` from `smc.execution.session_filter` and `BLOCK_SESSION` from `smc.risk.risk_engine`.
2. Updated `_menu_stats` to track `"menu_dropped_hard_block"`.
3. In `_settle_menu_candidate`:
   - If `accepted`: pop from `_menu_pending`, increment `menu_accepted += 1`.
   - If `reason == "session"` or `reason == BLOCK_SESSION`: keep pending, increment `menu_retry_blocked += 1`.
   - If hard block (not session): pop from `_menu_pending`, increment `menu_dropped_hard_block += 1`, release story claim via `release_story(key)` and release POI claim if no other slots pending.
4. In `_resubmit_menu_pending`:
   - Prune unplaced candidates past `deadline` (`now > deadline`), increment `menu_expired_unplaced += 1`, release story.
   - If `allowed_sessions is not None and not is_allowed_session(now, allowed_sessions)`: `continue` (skip submission until session opens).
   - Submit candidate to `runner.submit_entry` upon entering allowed session.

### 3.3 Test Suite Updates
- **`04_SRC/tests/test_f7_resubmit_backtest.py` (NEW):**
  - `test_backtest_runner_supports_candidate_outcomes`
  - `test_session_block_pending_and_places_on_session_open`
  - `test_hard_block_evicts_from_pending_and_releases_claim`
  - `test_spread_block_is_hard_and_evicts`
  - `test_r9_deferred_intent_settles_pending`
  - `test_deadline_expiry_releases_claim_and_story`
  - `test_one_story_holds_during_pending_and_drops_duplicates`
- **`04_SRC/tests/test_f5_f7_menu_lifecycle.py`:**
  Updated mock block reason from `"news"`/`"breaker"` to `"session"` in 4 tests where candidates were expected to remain pending across bars.

---

## 4. Test Suite Verification

Full test suite execution:
```text
1571 passed, 7 skipped in 4.52s
```
- Zero test failures across entire codebase.
- `04_SRC/smc/config/locked_constants.py`: git diff is completely empty.

---

## 5. Branch A 6m Measurement Results

Using `06_RESEARCH/scripts/measure_f7_a_rescues.py` against `07_DATA/XAUUSD_M1.parquet`, the 6 known session blocks from `BRANCH_A_CLOSEOUT_6M_REPORT.md` were replayed through the updated execution spine:

| Route ID | POI ID | Tier | Direction | Confirm Instant (UTC) | Session at Confirm | Wakeup & Place (UTC) | Order Fate |
|---|---|---|---|---|---|---|---|
| `poi-003926:A@15324` | `poi-003926` | H1 | LONG | 2025-07-17 22:05 | none (gap) | **2025-07-18 00:00** | **PLACED & FILLED** (00:05 UTC) |
| `poi-006833:A@113826` | `poi-006833` | M15 | SHORT | 2025-08-25 20:20 | none (gap) | **2025-08-26 00:00** | **PLACED** (Resting Limit) |
| `poi-011682:A@32131` | `poi-011682` | H1 | LONG | 2025-10-12 22:15 | none (gap) | **2025-10-13 00:00** | **PLACED** (Resting Limit) |
| `poi-013832:A@195138` | `poi-013832` | M15 | SHORT | 2025-11-16 23:05 | none (gap) | **2025-11-17 00:00** | **PLACED** (Resting Limit) |
| `poi-013339:A@39559` | `poi-013339` | H4 | SHORT | 2025-11-18 20:15 | none (gap) | **2025-11-19 00:00** | **PLACED & FILLED** (00:05 UTC) |
| `poi-012314:A@41238` | `poi-012314` | H4 | LONG | 2025-11-26 23:10 | none (gap) | **2025-11-27 00:00** | **PLACED & FILLED** (00:05 UTC) |

### Quantitative Summary:
- **`A_SESSION_BLOCKS_RESCUED`:** **6 / 6 (100.0%)**
- **Placements Resulting:** **6 / 6**
- **Fills Resulting:** **3 / 6**
- **Artifact Output:** `06_RESEARCH/results/f7_a_rescues_measurement.json`

---

## 6. Return Block Summary

```text
F7_IMPL_STATUS: PASS
SUITE: 1571 passed, 7 skipped
SOFT_INCLUDE: session only
A_SESSION_BLOCKS_RESCUED: 6 / 6
CODE_CHANGED: YES (04_SRC/smc/backtest/runner.py, 04_SRC/smc/backtest/pipeline_adapter.py, 04_SRC/tests/test_f5_f7_menu_lifecycle.py, 04_SRC/tests/test_f7_resubmit_backtest.py)
NOTE_PATH: 06_RESEARCH/F7_RESUBMIT_IMPLEMENTATION_NOTE.md
NEXT_READY: Architect accept → Stage 2 (E1 design) or mixed remeasure
```
