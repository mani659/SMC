# R7-O1 IMPLEMENTATION — through-stop place refusal

**Status:** IMPLEMENTED, MEASURED, uncommitted. `LOGIC_CHANGED: YES` **only at place
validity** — nothing in `MENU_EXPIRY_BARS`, the session allow-list, C3, the O3 clock,
detection, pillars or triggers moved. `locked_constants.py` diff is empty; no band,
tolerance or new constant was introduced.

Design authority: `R7_STALE_PLAN_DESIGN.md` (commit `2b63b71`), option **O1 + O3**.
O3 (`5d787f8`) stays closed — its rule is untouched and its expiries are unchanged (§6).

**One-line result:** `A_PLACES_FILLS 47 / 29 / 26 → 47 / 28 / 25`; `poi-013832`
**REFUSED**; B `3/1/1` and C `1/1/1` **bit-identical**; suite **1594 passed / 7 skipped**.

---

## 1. The rule

> At placement, if the market reference is already through the plan's **own stop** — LONG
> `market <= sl`, SHORT `market >= sl`, inclusive — the plan is invalid: **REFUSE AND
> RETIRE**. No order, no R9 intent, no retry.

The tested quantity is `sl_price`, a value the candidate already carries. There is no band,
no multiplier, no ATR and no constant: the threshold **is** the plan's invalidation level,
which the risk engine and the fill model already treat as the price at which the thesis is
wrong. That is the property that makes this rule un-tunable, and it is why O2 (a band `X`)
was rejected in the design.

Direction-aware and **inclusive**: a market exactly at the stop has already reached the
invalidation level, matching the fill model's inclusive touch. Fail-closed: an unlocatable
stop or price (`None`, NaN, inf) or an unknown direction refuses the placement rather than
silently allowing an unverifiable one.

## 2. What changed

| File | Change |
|---|---|
| `04_SRC/smc/risk/fill_regime_policy.py` | New pure helper `plan_stop_valid(direction, sl_price, price)` (`:168`); new machine-readable reason `SKIP_PLACE_THROUGH_STOP = "skip_place_through_stop"` (`:75`); `__all__` updated; module docstring gains the **R7-O1** bullet describing it as place *validity*, distinct from R7's place *composition*. |
| `04_SRC/smc/backtest/runner.py` | Immediate seam: the check runs **before** R7 (`:552-565`) — refuse, log `blocked_skip_place_through_stop`, notify the adapter with a **hard** reason, `continue`. Intent seam: `_place_due_intents` re-tests validity every bar before `market_reentered_zone` (`:681-685`) and simply does not place on a failing bar. |
| `04_SRC/smc/paper/runner.py` | Same two seams for the live/paper path: immediate `:1024-1048` (block log + KPI `place_skip` + hard notify), intent `:712-715`. |
| `04_SRC/tests/test_r7_through_stop.py` | New: 13 pins (unit + both seams + adapter retire + O3 regression). |
| `04_SRC/tests/test_fill_regime_r7_r8.py` | +1 contract pin: R7 admits an in-band market that is past the stop, and its `direction` argument stays unused. |
| `06_RESEARCH/scripts/r7_through_stop_compare.py` | New fail-loud comparator (A delta, target refusal, collateral, dual-run, B/C identity). |

No new counter was added: the refusal lands in the existing `other_blocks` histogram and the
existing hard-block bucket. `_menu_stats["menu_dropped_hard_block"]` was already there; it
was simply always 0 in the A book until now.

### 2.1 Why the check runs before R7 at the immediate seam

R7's refusal path **arms an R9 intent** (`runner.py:583-600`). If validity were tested
second, a stale plan would first arm an intent and only then be discarded — and R9's
re-entry test includes a **limit touch** (`bar.high >= limit` for a short), which is
**already true** whenever the market sits beyond the limit. The intent would therefore place
on the very next bar. That is the trap the design note recorded (§4.2), and ordering the
validity test **first** is what closes it: the refusal is reached before any deferral exists,
so there is nothing to place later.

### 2.2 Why "retire" is real, not a label

`accepted=False` with a reason that is neither `"session"` nor `BLOCK_SESSION` is a **hard
block** in the adapter (`pipeline_adapter._settle_menu_candidate`): the pending confirmation
is evicted, the ONE-STORY claim released, and the route's plan memory freed. So the route is
not resubmitted on the next bar and cannot re-place from the F7 hold. The measured proof is
`menu_dropped_hard_block = 1` with `menu_pending = 0` (§5).

### 2.3 R7 itself is unchanged

`zone_place_allowed` keeps its composition contract: market vs `zone ± 0.5·ATR`
(`ZONE_REFINEMENT_ATR` untouched). It still admits `poi-013832`-shaped plans, and that is now
**pinned by a test** rather than merely documented, so a future reader cannot "fix" R7 for a
job a separate rule owns. `direction` remains unused by the zone test — the new pin asserts
that symmetry explicitly.

## 3. Tests

New module `test_r7_through_stop.py`, 13 tests:

| Group | Pins |
|---|---|
| Unit | LONG valid only strictly above its stop; SHORT only strictly below; **at-stop refused both ways**; `None`/NaN/inf stop and price fail closed; unknown direction fails closed; the predicate's signature carries **no ATR and no zone** (it cannot be widened by a band change). |
| Immediate seam | through-stop refuses with no order **and no intent**; at-stop boundary refuses; SHORT mirrored; favourable side still places; and the ordering pin — a plan that is *both* far-from-zone and through-stop reports `skip_place_through_stop`, never `skip_place_far_from_zone`, i.e. no deferral was created. |
| Intent seam | an armed intent does not place on a bar whose market is through the stop, stays ARMED (the R8 clock still owns its life), and places normally on the next valid touching bar. |
| Adapter | the reason retires the pending (`menu_pending 0`, `menu_dropped_hard_block 1`, claim released). |
| O3 regression | `MENU_EXPIRY_BARS == 20` and `window_state_for` still present — this change did not touch the clock. |

**Suite: 1594 passed / 7 skipped** (was 1580; +14 = 13 new + 1 contract pin).

## 4. Measurement — A, 6m isolation, dual run

`BRANCH_A_PROFILE=6m BRANCH_A_HINTS=1`, twice, into
`06_RESEARCH/results/r7_through_stop/{a_run1,a_run2}`; "before" is the post-O3 book
`results/o3_one_clock/a_run1`.

| Funnel | Before (O3) | After (R7-O1) | Δ |
|---|---:|---:|---:|
| completions | 120 | 120 | 0 |
| C3 rejects | 73 | 73 | 0 |
| routes | 47 | 47 | 0 |
| submitted | 47 | 47 | 0 |
| ONE-STORY drops | 18 | 18 | 0 |
| **placed** | **29** | **28** | **−1** |
| **fills** | **26** | **25** | **−1** |
| placed-unfilled | 3 | 3 | 0 |
| menu accepted | 29 | 28 | −1 |
| **menu hard-block retire** | **0** | **1** | **+1** |
| menu expiries / pending / resubmits | 0 / 0 / 0 | 0 / 0 / 0 | 0 |

`A_PLACES_FILLS: 47 / 29 / 26 → 47 / 28 / 25` — exactly the delta the design predicted, on
exactly one route, with **no route added or removed** and **no collateral fate change**
(asserted: any other route whose fate moved fails the comparator).

`other_blocks` after the run: `{"skip_place_far_from_zone": 1, "skip_place_through_stop": 1}`
— R7's own counter is unchanged, so this rule did not cannibalise R7's work.

### 4.1 The five O3 stamp-class rescues, re-checked

| POI | After R7-O1 | Note |
|---|---|---|
| `poi-001020` | placed, unfilled (01:15) | valid side of its stop |
| `poi-002374` | filled (06:00, fill 07:30) | valid side |
| `poi-011682` | placed, unfilled (00:00) | 14.26 favourable |
| `poi-013339` | filled (00:00, 00:05) | 0.02 *inside* its stop |
| **`poi-013832`** | **`blocked_skip_place_through_stop`** — not placed, not filled | **the hazard** |

So O3's rescue is preserved 4/5 at the placement level and 3 fills become 2. The one route
that dies is the one whose invalidation level had already been traded through.

### 4.2 Determinism

`a_run1 == a_run2`: normalised summaries equal, all four CSVs md5-identical
(`A_DUAL_RUN_IDENTICAL: true`).

## 5. Controls — B and C must stay bit-identical (hard gate)

| Branch | Baseline funnel (routes / submitted / placed / fills) | After | CSVs |
|---|---|---|---|
| **B** | 3 / 1 / 1 / 1 | identical | all six **byte-identical** |
| **C** | 1 / 1 / 1 / 1 | identical | all six **byte-identical** |

`B_IDENTICAL: true`, `C_IDENTICAL: true` — zero normalised summary diffs, zero CSV diffs.
Neither book contains a plan whose stop was through at placement, which is why the rule is
inert there; that inertness is **proved by rerun**, not assumed, exactly as the design
required. The rule is not dormant-by-selection: it fires on A.

## 6. O3 is untouched

- `menu_expired_unplaced` stays **0** in A (before 0, after 0) — asserted by
  `o3_expiries_unchanged`.
- No stamp, no `window_state_for`, no deadline, no expiry path was edited.
- `MENU_EXPIRY_BARS` stays 20 and is pinned by a test in the new module.

The one accounting consequence is worth stating: O3's closing identity was
`submitted = accepted + expired` because the A book had no hard blocks. With a retiral the
identity must name that bucket —
`submitted = accepted + expired + hard-block retire + unknown window + poi retired`
(29 = 28 + 0 + 1 + 0 + 0). The comparator asserts this; it is a **bookkeeping** correction in
the measurement script, not a production change.

## 7. Non-goals honoured

- No band, no `X`, no tolerance, no new constant; `locked_constants.py` diff empty.
- No session-hour, `MENU_EXPIRY_BARS`, C3, detector, pillar or trigger change.
- No R7 band change and no R7 behaviour change (contract pinned instead).
- No outcome, PF or expectancy claim: the note reports placements and fills only. The
  refused route is not scored as a win or a loss avoided.
- No threshold fishing: the rule's threshold is the plan's own stop, fixed before the run.

## 8. Residuals and honest limits

- **Paper path is changed but not measured.** The paper runner has the same two seams and the
  same helper, but no paper close-out was run this round; its behaviour is covered by unit
  and seam tests only. A paper parity run is a separate measurement if the Architect wants it.
- **Intent-seam semantics are "skip the bar", not "kill the intent"** — the R8 clock remains
  the only thing that ends an intent's life, so a live intent whose plan becomes stale simply
  stops placing. If a later ruling wants a stale intent retired outright, that is a new
  decision, not a default.
- **One bar's close is the reference**, as for R7. A plan can be valid at the placement bar
  and invalid moments later; this rule cannot and does not predict that.
- **No target-side symmetry.** A market already beyond the plan's *target* is not refused.
  The design note flagged it as an open sub-question; nothing was added here.

---

## RETURN BLOCK

```
R7_IMPL_STATUS: PASS
A_PLACES_FILLS: 47 / 29 / 26 -> 47 / 28 / 25
POI_013832: refused YES (blocked_skip_place_through_stop; no intent; not placed; not filled)
B_IDENTICAL: YES
C_IDENTICAL: YES
SUITE: 1594 passed / 7 skipped
CODE_CHANGED: YES (fill_regime_policy.py, backtest/runner.py, paper/runner.py)
NEXT_READY: Architect accept + commit OR rollback
```
