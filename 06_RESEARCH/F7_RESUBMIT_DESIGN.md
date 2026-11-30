# F7 RESUBMIT DESIGN — BACKTEST/FORWARD PARITY & SESSION BLOCK COMPOSITION
**Design Lock Document (Stage 1 Post-Scorecard — No Production Code)**

**Date:** 2026-11-29  
**Authority:** Lead Architect directive (F7 Design Lock)  
**Program Context:** Stage 1 of the post-scorecard roadmap (following `FULL_BOOK_ENGINEERING_SCORECARD.md` freeze).  
**Mode:** DESIGN LOCK ONLY — `LOGIC_CHANGED: NO` · `CODE_CHANGED: NO` · `locked_constants.py` untouched.  
**Deliverable:** `06_RESEARCH/F7_RESUBMIT_DESIGN.md`  

---

## 1. Problem Statement

### 1.1 Current One-Submit Behavior and Measured Harm
In the current codebase, a fundamental asymmetry exists between the live/paper execution engine and the backtest runner:

1. **Paper/Live Path (`smc/paper/runner.py`):**  
   `PaperRunner` advertises `supports_candidate_outcomes = True` ([paper/runner.py:245](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/paper/runner.py#L245)). When a candidate entry from the product menu is evaluated by `RiskEngine.evaluate_entry`, any temporary risk block triggers `self._notify_candidate_outcome(candidate, accepted=False, reason=block_code)` ([paper/runner.py:1002-1004](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/paper/runner.py#L1002-L1004)). In turn, `PipelineAdapter` stores the candidate in `_menu_pending` and resubmits it on subsequent bars throughout its open menu window ([pipeline_adapter.py:533-549, 635-658](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L533-L549)).

2. **Backtest Path (`smc/backtest/runner.py`):**  
   `BacktestRunner` does **not** advertise `supports_candidate_outcomes` ([pipeline_adapter.py:562-567](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L562-L567)). Consequently:
   - When `PipelineAdapter.queue_menu_candidate` receives a winning confirmation, `self._runner_reports_outcomes()` evaluates to `False`.
   - The candidate is **not** placed into `_menu_pending`; instead, it is directly queued via `self._runner.submit_entry(candidate)` exactly **once** ([pipeline_adapter.py:551](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L551)).
   - In `BacktestRunner._process_entries`, if `self.risk.evaluate_entry(request)` returns `RiskAction.HOLD` (e.g. `blocked_by = "session"`), the runner appends to `self.blocked_log` and executes `continue` ([runner.py:523-534](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/runner.py#L523-L534)).
   - At the completion of the bar's entry processing, `self._pending_entries = []` purges the candidate ([runner.py:572](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/runner.py#L572)).
   - Because `PipelineAdapter` already sealed the POI into `_routed` and `_menu_claimed_pois` upon initial receipt ([pipeline_adapter.py:527-531](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L527-L531)), the confirmation is **permanently destroyed**. It is never retried on subsequent bars, even if the menu confirmation window (`MENU_EXPIRY_BARS = 20` detection bars) remains open for hours or days.

### 1.2 Measured Harm (Branch A 6m & Mixed Liveness)
This one-submit backtest behavior was measured directly in the Branch A close-out and mixed liveness audits:
- **6-Month Product Window (`BRANCH_A_CLOSEOUT_6M_REPORT.md:156, 180, 196-198`):**  
  Out of 47 A routes (29 submitted after ONE-STORY dedup), exactly **6 routes (12.8% of all routes, 20.7% of submitted)** were blocked at intake by `BLOCK_SESSION`. Every single one of these 6 blocks occurred within the locked §2 **20:00–24:00 UTC no-session gap** (e.g. 20:15 UTC, 23:10 UTC). Because backtest has no resubmission, all 6 routes were permanently zeroed without a chance to enter at Asia session open (00:00 UTC).
- **3-Month Product Liveness Audit (`BRANCH_A_E2E_REPORT.md:15, 48-52`):**  
  In the 3-month mixed book, Branch A emitted 3 routes. 1 was dropped as a ONE-STORY duplicate, and the remaining **2 routes were blocked by session at 20:15 and 23:10 UTC**. This single-submit drop zeroed Branch A's placement count completely (`ROUTED_ONLY`), falsely appearing as if A could not place or fill in the mixed product book.
- **Generalization:**  
  This composition defect affects every tag (A, B, C, F) whenever a confirmation bar closes between 20:00 and 24:00 UTC.

### 1.3 Why This Is Composition and Validation, Not Edge
Per Architect Ruling S2 ([BRANCH_A_STORY_CARD.md:108-117](file:///d:/Gold%20Scripts/MQL5/SMC/06_RESEARCH/BRANCH_A_STORY_CARD.md#L108-L117)):
> *"A session block is a trading-hours event, not evidence about the confirmation. The trigger's definition ends at the confirmation (gates 1–6). Whether the product chooses to trade at that instant is a separate, configurable overlay (gate 9). Therefore, on the backtest path, a session block at the first and only submission of a confirmation is a COMPOSITION gap relative to 'plan was valid' — the confirmation was never given a second chance inside the product's own trading hours."*

Fixing this is an engineering parity correction: it gives valid SMC confirmations the opportunity to be submitted when trading hours open, matching the intended live product lifecycle ([F5_F7_LIFECYCLE_NOTE.md:66-100](file:///d:/Gold%20Scripts/MQL5/SMC/06_RESEARCH/F5_F7_LIFECYCLE_NOTE.md#L66-L100)). It is **not** an edge optimization, does not widen any session window, and does not alter any trade entry criteria.

---

## 2. Scope of "Soft Block" (Normative List)

To preserve system safety and prevent the retrying of fundamentally flawed or invalidated setups, the boundary between retryable **soft blocks** and non-retryable **hard blocks** must be explicitly partitioned.

```
Candidate Evaluation Outcome
  │
  ├── [SOFT BLOCK] ──► Retained in _menu_pending (Eligible for F7 Resubmit)
  │     └── BLOCK_SESSION ("session") [risk_engine.py:83, 215-218]
  │
  └── [HARD BLOCK / DROP] ──► Terminated / Never Retried by Menu Resubmit
        ├── BLOCK_CIRCUIT_BREAKER ("circuit_breaker") [risk_engine.py:84, 220-221]
        ├── BLOCK_NEWS ("news") [risk_engine.py:82, 212-213]
        ├── BLOCK_SAME_LEVEL ("same_level") [risk_engine.py:85, 223-228]
        ├── BLOCK_SWEEP ("sweep") [risk_engine.py:86, 230-236]
        ├── BLOCK_SPREAD ("spread") [risk_engine.py:87, 242-249]
        ├── BLOCK_MIN_LOTS ("min_lots") [risk_engine.py:88, 263-268]
        ├── SKIP_PLACE_FAR_FROM_ZONE (R7 place guard) [runner.py:543-561] ──► Handoff to R9 IntentBook
        ├── C3 In-Between Reject (geometry) [product_menu_mtf.py:1030-1032] ──► Discarded before candidate exists
        ├── ONE-STORY Duplicate Plan [pipeline_adapter.py:520-522] ──► Dropped at intake, POI retired
        ├── Outside Book Tiers (M-3) [pipeline_adapter.py:703-713] ──► Dropped, POI retired
        └── Accepted Limit Placement [runner.py:562-571] ──► Placed, one-shot sealed
```

### 2.1 Explicit INCLUDE for F7 Resubmission (Soft Block)
- **`BLOCK_SESSION` (`"session"`):**  
  *Code cite:* `smc/risk/risk_engine.py:83, 215-218`.  
  *Condition:* `now` falls outside `allowed_sessions` (specifically the locked §2 20:00–24:00 UTC gap between NY close and Asia open, or weekend market closure).  
  *Rationale:* A valid confirmation formed during off-hours represents a legitimate SMC structural setup. The block is purely an operational risk restriction preventing order placement while liquidity is thin or market is closed. It is eligible for resubmission upon entering the next allowed session.

### 2.2 Explicit EXCLUDE from F7 Resubmission (Hard Blocks & Terminal Drops)
1. **`BLOCK_NEWS` (`"news"`):**  
   *Code cite:* `smc/risk/risk_engine.py:82, 212-213`; `smc/execution/news_guard.py:50-65`.  
   *Reason:* High-impact macro events (CPI, NFP, FOMC) cause severe structural volatility and price dislocations. Under §11, pending limit orders are hard-cancelled 15 minutes before news. A candidate arriving into a news blackout must **not** be blindly queued and shot into the post-news market without fresh re-evaluation.
2. **`BLOCK_CIRCUIT_BREAKER` (`"circuit_breaker"`):**  
   *Code cite:* `smc/risk/risk_engine.py:84, 220-221`; `smc/risk/circuit_breaker.py:52-85`.  
   *Reason:* §28.2 emergency halt following 3 consecutive losses. Retrying trades during an active capital protection halt directly undermines the drawdown brake.
3. **`BLOCK_SAME_LEVEL` (`"same_level"`):**  
   *Code cite:* `smc/risk/risk_engine.py:85, 223-228`; `smc/risk/same_level_guard.py:45-80`.  
   *Reason:* §28.3 anti-churn guard preventing immediate re-entry at the exact stop level of a freshly stopped trade within 4 bars.
4. **`BLOCK_SWEEP` (`"sweep"`):**  
   *Code cite:* `smc/risk/risk_engine.py:86, 230-236`; `smc/risk/sweep_guard.py:50-95`.  
   *Reason:* §28.6 guard preventing re-entry on a failed sweep level within 4 bars.
5. **`BLOCK_SPREAD` (`"spread"`):**  
   *Code cite:* `smc/risk/risk_engine.py:87, 242-249`; `smc/risk/spread_filter.py`.  
   *Reason:* Floating spread exceeds the maximum allowable spread for the POI's confluence grade. Prevents entering during severe spread blowouts.
6. **`BLOCK_MIN_LOTS` (`"min_lots"`):**  
   *Code cite:* `smc/risk/risk_engine.py:88, 263-268`.  
   *Reason:* Required stop-loss distance is so large relative to risk capital that sized volume drops below the broker minimum lot threshold (`0.01`). Non-retryable sizing failure.
7. **`SKIP_PLACE_FAR_FROM_ZONE` (R7 Place Guard):**  
   *Code cite:* `smc/backtest/runner.py:543-561`; `smc/paper/runner.py:1015-1046`.  
   *Reason:* Handed off to **`IntentBook` (R9)**. As documented in `paper/runner.py:1043-1045`: *"the R9 intent already owns the per-bar retry for this candidate, so the menu must stop resubmitting it (`accepted=True, reason='deferred_intent'`)."* It must never be retried by the menu adapter.
8. **C3 In-Between Rejection:**  
   *Code cite:* `smc/orchestration/product_menu_mtf.py:1030-1032`.  
   *Reason:* Structural failure. The completion candle closed outside the POI zone body. No candidate is ever constructed.
9. **ONE-STORY Duplicate Plan:**  
   *Code cite:* `smc/backtest/pipeline_adapter.py:520-522`.  
   *Reason:* An identical executable plan is already live or active in the book. The duplicate POI is retired at intake.

---

## 3. Normative Lifecycle Rules (R1…R6)

### Rule R1 — Soft-Blocked Eligibility Invariant
A menu-confirmed candidate blocked by `RiskEngine` enters `_menu_pending` if and only if:
1. `blocked_by == BLOCK_SESSION` (verbatim string `"session"`).
2. The candidate carries a valid menu stamp with a parsable `window_end_ts` ([pipeline_adapter.py:535-546](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L535-L546)).
3. Current simulation time does not exceed the deadline: `now <= deadline`.
4. The underlying POI remains in state `FRESH` or `TESTED` in the §5 state store ([F5_F7_LIFECYCLE_NOTE.md:51-54](file:///d:/Gold%20Scripts/MQL5/SMC/06_RESEARCH/F5_F7_LIFECYCLE_NOTE.md#L51-L54)).
5. The POI's §11 one-shot has not been consumed by an accepted order.

Any candidate failing R1 is terminated immediately; its pending entry is discarded and its claim released.

### Rule R2 — Resubmission Timing & Cadence
- **Timing:** Resubmission is evaluated inside `PipelineAdapter._resubmit_menu_pending(now)` at the start of each bar's pipeline step (`generate_candidates`), strictly before any new trigger scanning or intake ([pipeline_adapter.py:662-672](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L662-L672)).
- **Cadence Optimization (Session-Boundary Wakeup):**  
  To eliminate redundant evaluations during off-hours:
  - If `now` is not in `allowed_sessions`, resubmission skips submitting to the runner and keeps the candidate pending.
  - On the **first bar where `now` enters an allowed session** (e.g. 00:00 UTC for Asia), the pending candidate is submitted to `runner.submit_entry`.
  - This ensures zero wasted risk cycles during the 20:00–24:00 UTC gap while guaranteeing instant execution on the opening bar of the next trading session.

### Rule R3 — Anti-Spray & Lifetime Cap
- **Per-Session Attempt Bound:** A pending candidate may attempt submission at most **once per session window**. If it is submitted at Asia open and blocked again (e.g. by news or spread), it remains pending until the next transition or expires.
- **Expiry Bound:** The absolute lifetime is bounded by `deadline` (`window_end_ts`, derived from the detection bar count: `sweep_index + 20` detection bars). When `now > deadline`, the pending candidate is pruned, `menu_expired_unplaced` increments by 1, and the POI's story claim is released ([pipeline_adapter.py:642-652](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L642-L652)).
- **No Unbounded Retries:** Unstamped candidates or candidates without an explicit deadline are never placed into `_menu_pending`.

### Rule R4 — Settlement & State Transition
Upon submission to `runner.submit_entry`:
1. **Accepted (Placed):** Runner places the order $\rightarrow$ calls `adapter.notify_candidate_outcome(candidate, accepted=True, reason="placed")` $\rightarrow$ `_menu_pending.pop(key)` $\rightarrow$ `menu_accepted += 1` $\rightarrow$ one-shot sealed.
2. **Accepted (Deferred to R9 Intent):** R7 guard detects price far from zone $\rightarrow$ arms intent in `IntentBook` $\rightarrow$ calls `adapter.notify_candidate_outcome(candidate, accepted=True, reason="deferred_intent")` $\rightarrow$ `_menu_pending.pop(key)` $\rightarrow$ `IntentBook` takes exclusive ownership of retry.
3. **Soft Block Re-Encountered:** Candidate blocked again by session $\rightarrow$ calls `adapter.notify_candidate_outcome(candidate, accepted=False, reason="session")` $\rightarrow$ candidate stays in `_menu_pending` $\rightarrow$ `menu_retry_blocked += 1`.
4. **Hard Block Encountered:** Candidate hits an excluded block (e.g. news/breaker/min_lots) $\rightarrow$ calls `adapter.notify_candidate_outcome(candidate, accepted=False, reason="hard_block")` $\rightarrow$ candidate is **evicted** from `_menu_pending`, POI claim released $\rightarrow$ `menu_dropped_hard_block += 1`.

### Rule R5 — ONE-STORY Interaction
- A pending candidate in `_menu_pending` holds a live story claim via `_claim_story(candidate)` ([pipeline_adapter.py:523](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/backtest/pipeline_adapter.py#L523)).
- If a second POI emits an identical plan while Candidate 1 is pending in `_menu_pending`, Candidate 2 is detected by `_duplicate_story` and dropped at intake.
- If Candidate 1 expires unplaced (`now > deadline`), `release_story(route_key)` immediately frees the story claim, allowing future valid setups to be traded.

### Rule R6 — Runner Protocol Parity Contract
`BacktestRunner` must implement the identical outcome notification contract as `PaperRunner`:
- Must declare `supports_candidate_outcomes = True`.
- Must hold reference to `adapter` (already established via `adapter.attach(runner)`).
- Must call `adapter.notify_candidate_outcome(candidate, accepted=..., reason=...)` at every terminal branch of `_process_entries`.

---

## 4. Blast Radius

### 4.1 Modules Expected to Change in Future Implementation
1. **`04_SRC/smc/backtest/runner.py`:**
   - Add attribute `supports_candidate_outcomes = True` to `BacktestRunner`.
   - Add `self._notify_candidate_outcome(candidate, accepted, reason)` helper (mirroring `smc/paper/runner.py:329-338`).
   - Call outcome notification in `_process_entries`:
     - Risk block (`decision.action is not RiskAction.ENTER`): `accepted=False, reason=decision.blocked_by`.
     - R7 place guard skip: `accepted=True, reason="deferred_intent"` (handoff to R9).
     - Successful limit placement (`_place_accepted`): `accepted=True, reason="placed"`.
2. **`04_SRC/smc/backtest/pipeline_adapter.py`:**
   - In `_settle_menu_candidate`, handle eviction when `accepted=False` is accompanied by a non-soft reason (hard block eviction).
   - In `_resubmit_menu_pending`, incorporate R2 session-boundary check (`is_allowed_session`) to suppress redundant intraday submissions during the 20:00–24:00 UTC gap.
3. **`04_SRC/tests/test_f7_resubmit_backtest.py` (New test suite):**
   - Unit tests verifying `BacktestRunner` candidate outcome notifications.
   - Verification that session-blocked candidates are resubmitted and placed at session open.
   - Verification that hard blocks evict from `_menu_pending`.
   - Verification that R9 intent deferral settles `_menu_pending`.

### 4.2 Tags Affected
- **All Menu Tags:** A, B, C, F (and E if activated).
- Because `ProductMenuEngine` and `PipelineAdapter` serve as the shared candidate spine, every tag benefits from session resubmission parity.
- Specifically resolves the 6 session-blocked routes identified in Branch A close-out.

### 4.3 What Is Explicitly UNCHANGED
- **Detection & Sweeps:** `structural_swing_detector.py`, `sweep_detector.py`, `session_levels.py`, `periodic_levels.py` are untouched.
- **Trigger Logic:** Triggers A, B, C, D, E, F rules, logic, and evaluation functions are 100% untouched.
- **C3 In-Between Gate:** Strict body close containment within POI bounds is untouched.
- **EQH / EQL Tolerances:** Frozen 4.5-pip tolerance is untouched.
- **Menu Tier Map:** `PRODUCT_MENU_TIERS` and timeframe hierarchies are untouched.
- **Allocation Rules:** §11 one-shot and §12 chronological first-valid completion priority (F completion precedence) are untouched.

---

## 5. Success Metrics (Measurement Plan)

*Note: No tests or backtests are run in this design task.*

### 5.1 Validation Windows for Post-Implementation Measurement
1. **6-Month Product Window:** `2025-06-01` to `2025-11-30` (warm-up `2025-05-01`).
2. **3-Month Product Window:** `2025-09-01` to `2025-11-30` (warm-up `2025-08-01`).

### 5.2 Pre-Registered Quantitative Deliverables
For each tag (A, B, C, F), the future implementation run must tabulate:
1. `session_blocked_initial`: Number of candidates initially blocked by session at 20:00–24:00 UTC.
2. `f7_resubmitted_count`: Number of candidates successfully resubmitted at next session open (00:00 UTC).
3. `f7_placed_delta`: Net increase in placed limit orders resulting from F7 resubmission.
4. `f7_fill_delta`: Net increase in filled trades.
5. **Branch A Benchmark:** In the 6m A-owned scan, exactly **6 session blocks** were recorded; the measurement must prove that all 6 are resubmitted at 00:00 UTC and report their subsequent placement/fill fate.

### 5.3 Determinism Invariant
Dual backtest runs (`run1` vs `run2`) on the frozen windows must produce byte-identical `trades.csv` and `summary.json`.

### 5.4 Anti-Metrics (Explicit)
- **Zero Profitability / Edge Claims:** No profit factor (PF), win rate, or Sharpe metric will be evaluated as a pass/fail criterion. The sole acceptance standard is compositional correctness: valid SMC confirmations are not discarded by off-hours timestamps.

---

## 6. Non-Goals

1. **No §2 Hour Table Rewrite:** The locked session hours (Asia 00–07, London 07–13, NY 13–20 UTC; 20:00–24:00 gap) remain unchanged.
2. **No Deleting the Session Filter:** The session gate remains fully active in live and backtest; no trades will be placed in the 20:00–24:00 UTC window.
3. **No C3 Loosening:** Confirmations closing outside the POI body remain strictly rejected.
4. **No ONE-STORY Removal:** Duplicate plans remain strictly suppressed.
5. **No Volume Hacks for Trigger D:** D remains `OFF (volume)` pending real volume feeds.
6. **No Structural TP or Age Cap Edits:** TP remains governed by the accepted production baseline.
7. **No Production Code in This Task:** Strictly design lock and governance.

---

## 7. Open Questions for the Lead Architect

1. **Cadence Gating:**  
   *Question:* Should `PipelineAdapter._resubmit_menu_pending` check `is_allowed_session(now)` before calling `runner.submit_entry` (clean session-boundary wakeup), or submit every bar and let `RiskEngine` repeatedly return `BLOCK_SESSION` (matching paper runner's literal bar loop)?  
   *Recommendation:* Add the `is_allowed_session(now)` gate in `_resubmit_menu_pending`. It prevents 48 redundant block evaluations per night per pending candidate while delivering identical trade entries on the 00:00 UTC bar.

2. **Hard Block Eviction Policy:**  
   *Question:* If a candidate resubmitted at session open encounters a temporary spread spike (`BLOCK_SPREAD`), should it remain pending for the next bar, or be evicted immediately?  
   *Recommendation:* Allow 1 additional retry for `BLOCK_SPREAD` on the opening bar; evict immediately on structural/risk blocks (`BLOCK_CIRCUIT_BREAKER`, `BLOCK_NEWS`, `BLOCK_MIN_LOTS`).

3. **Rollout Order:**  
   *Question:* Should F7 backtest parity be measured first on the single-branch 6m windows (A, B, C, F individually) before running on a mixed book?  
   *Recommendation:* Yes. Measure Branch A 6m first (direct before/after vs `BRANCH_A_CLOSEOUT_6M_REPORT.md`'s 6 session blocks), then verify F and mixed.

---

## 8. Self-Check & Verdict

- [x] Problem statement covers one-submit behavior and cites exact measured harm (A 6m: 6 session blocks).
- [x] Compositional framing vs edge clearly articulated per S2.
- [x] Scope of soft vs hard blocks derived strictly from code without invention.
- [x] Normative lifecycle rules R1…R6 specified with anti-spray and R9 handoff.
- [x] Blast radius identified for future implementation task.
- [x] Success metrics pre-registered with determinism and non-PF criteria.
- [x] All mandatory non-goals affirmed.
- [x] Open questions numbered and concrete.
- [x] `LOGIC_CHANGED: NO`, `04_SRC` untouched, `locked_constants.py` unchanged.

```text
DESIGN_LOCK_STATUS: PASS
```
