# BRANCH C — 6-MONTH CLOSE-OUT REPORT (C-scoped product scan + verdict)

**Status:** COMPLETE 2026-11-29. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Companion:** `06_RESEARCH/BRANCH_C_STORY_CARD.md` (intended story, C1 clock,
residual deaths, reachable-vs-live claim)
**Upstream:** `06_RESEARCH/BRANCH_C_DESIGN_LOCK.md`,
`06_RESEARCH/BRANCH_C_ROOT_CAUSE.md`, `06_RESEARCH/BRANCH_C_E2E_REPORT.md`,
`06_RESEARCH/BRANCH_C_C1_IMPLEMENT_NOTE.md`
**Harness:** `06_RESEARCH/scripts/branch_c_closeout_6m.py`
**Artifacts (gitignored):** `06_RESEARCH/results/branch_c_closeout_6m/`
**No** expectancy, PF, win-rate or edge statement is made anywhere in this report.

---

## 1. Question

C1 (2026-11-28) made Trigger C **reachable**: its §24 clock now starts when the
diagonal's terminal swing becomes *observable*, so the frozen three bars are
finally inside the realm of possible bars. The 3-month re-measure then recorded
**3 completions / 0 routes / 0 fills** in the mixed book, with each completion
dying at a frozen downstream gate.

One question is left, and it is the one A and B were closed on:

> **With C1 shipped, on the PRODUCT menu path over the frozen 6-month window,
> does Trigger C ever complete, pass C3, route, submit, survive ONE-STORY and
> session, place and fill — and if not, at which gate does every C confirmation
> die?**

The 3-month mixed book cannot answer it, because F is in that book and C's only
C3-valid POI was an episode F had already won. The scan below removes that
competition **without changing the admission map** and reports what C does when
it owns its own episodes.

---

## 2. Window (declared before any count was read)

| Item | Value |
|---|---|
| Calendar | frozen 6m product calendar of `frozen_funnel_6m_new_contract.py` — the same window as the A and B close-outs |
| Warm-up / M1 load | **2025-05-01** |
| Execution window | **2025-06-01 00:00 → 2025-11-30 23:59 UTC** |
| Execution TF | **M5** |
| Execution bars run | **35,725** |
| Detection TFs | D1, H4, H1, M15 (batched every 48 M15 bars = 12 h → **249 batches**) |
| Confirmation TFs | frozen `PRODUCT_MENU_CONFIRMATION_TIMEFRAMES` (unchanged) |
| Loop start | 2025-06-01 22:00 UTC (June 1 is a Sunday; the loop starts on the first bar at/after the bound, no synthetic bar) |

The 3m profile re-uses the LOCKED Phase-4 calendar (warm-up 2025-08-01, exec
2025-09-01 → 2025-11-30, 17,840 M5 bars, 124 batches) and exists only as a
**parity check** against the recorded mixed-book C evidence.

---

## 3. Composition (imported, not forked)

The frozen product stack is used verbatim: `menu_trade_funnel.MenuCycle` as the
per-bar driver, `MultiTFProductRuntime` → `ProductMenuEngine.register_armed` /
`on_execution_bar` → `PipelineAdapter.queue_menu_candidate` → `BacktestRunner`
(risk → pending LIMIT → M2 touch fill → SL/TP/BE). The only difference from the
production book is the tier `trigger_types` tuple, supplied at the instance level
through the engine's own seam (`ProductMenuEngine(symbol="XAUUSD", tiers=...)`).
**No `04_SRC` edit.**

### 3.1 C-only scoping — admission preserved, competition removed

Each frozen tier is narrowed to the triggers it **already admits** that are
Trigger C:

| Tier | Frozen admission | C-scoped tuple | Effect |
|---|---|---|---|
| DAY (D1 → H1) | `_DAY_TRIGGERS = tuple(TriggerType)` | **`(C,)`** | C evaluated as in production |
| H4 (H4 → M5/M15) | `_TIER_ADF = (A, D, F)` excludes C | **`()`** | nothing evaluated (as in production) |
| H1 (H1 → M5/M1) | `_TIER_ADF` excludes C | **`()`** | nothing evaluated |
| M15 (M15 → M5/M1) | `_TIER_ADF` excludes C | **()`** | nothing evaluated |

`product_menu_mtf.py:238-254`. **No tier injection**: C is not added to
H4/H1/M15 (that is design-lock option **C2**, not chosen). The harness asserts
the table at import: `C_TIERS[0].trigger_types == (C,)` and every other tier
empty, so a silent drift raises before any measurement.

**Honesty about that scoping (material).** C-only is not a neutral filter. With
B and F removed, no other branch can consume a D1 POI's one-shot episode before
C completes. A C count here is therefore an **upper bound** on the same C count
inside the mixed book, and the difference between the two books is a statement
about **POI allocation**, not about C's detector. This is exactly why the scan
is reported next to the mixed-book evidence (§6.6) rather than instead of it.

---

## 4. Instrumentation (read-only, restored in `finally`)

| Tap | Records |
|---|---|
| `EndingDiagonalTrigger.evaluate` | every non-`None` C completion with full gate geometry: terminal index / level, `known_at`, terminal age, bars after anchor, boundary, completion close, zone band, ATR |
| `ProductMenuEngine._candidate` | C3 `not_in_between` rejects (the single choke point where a confirmation fails to become a plan) |
| `ProductMenuEngine.register_armed` | armed POIs by detection TF |
| `ProductMenuEngine.on_execution_bar` | the clock (`as_of`) used by the submit stamp |
| `PipelineAdapter.queue_menu_candidate` | one row per menu winner handed to the adapter, with its submit instant and session |
| `PipelineAdapter._duplicate_story` | ONE-STORY intake drops, with the owner |
| recording order-book / position-store | the production `trigger` field per placement and per fill |

`EndingDiagonalTrigger.evaluate` is wrapped and its return value is passed
through unchanged; `_candidate` is wrapped and its `None`/candidate return value
is passed through unchanged. Nothing in the measured path can read a tap.

**Session classification** uses the frozen §2 hours through
`utils/timestamps.detect_session` (Asia 00–07, London 07–13, NY 13–20 UTC, all
end-exclusive, so **20:00–24:00 UTC belongs to no session**).

**Fail-loud trigger mix.** The harness aborts (`TRIGGER_MIX_VIOLATION`) if any
route, order or fill is not `C`. Result: **`{"routes": "C", "orders": "C",
"fills": "C", "violations": 0}`** — the book is 100 % C, so no count here can be
another branch wearing a C label.

**C1 specific check.** Each completion row carries `terminal_index`, `known_at`
and both ages, so the C1 window can be re-derived from the artifact without
re-running the engine (terminal age = `completion_index − terminal_index`;
`bars_after_anchor = completion_index − known_at`).

---

## 5. Cost, and the harness-level optimisation

The C-only book is cheaper than the mixed book because the DAY router carries
one trigger instead of six, but detection, arming, sweeping, episode lifecycle
and the confirmation scan over four tiers are unchanged.

| Run | Bars | Batches | Wall clock | Errors |
|---|---:|---:|---:|---|
| 6m | 35,725 | 249 | **18.0 min** (`1,082.8 s`) | `BATCH_ERRORS = 0`, `MENU_ERRORS = 0` |
| 3m | 17,840 | 124 | **3.1 min** (`186.3 s`) | `BATCH_ERRORS = 0`, `MENU_ERRORS = 0` |

The run uses the A/B close-out `SeriesState` hints through the documented
`TriggerRouter.evaluate_at(..., hints=)` contract — a **harness-only** perf aid,
never a production path. It is fail-loud: every 25th router call compares the
incremental swings with the menu's own `detect_swings` output and raises
`HintMismatch` on any difference. Measured: **16,929 router checks + 949
`_swings_for` checks, 0 mismatches** on 6m (**3,734 + 230** on 3m). A mismatch
would have aborted the run, so the optimisation cannot silently change a
decision.

*Stated limit:* this is a value-identity check on the swing series, not a
byte-identity claim between hinted and un-hinted runs. A full un-hinted 6m run
is super-linear/infeasible at this scale (the same finding as the A and B
close-outs), so no second full run was attempted.

---

## 6. Results — 6-month window

**Run:** single continuous pass, `EXEC_BARS_RUN = 35,725`, `BATCHES = 249`,
`BATCH_ERRORS = 0`, `MENU_ERRORS = 0`, 18.0 min, 286 POIs registered across the
four detection TFs (D1 96 / H4 47 / H1 64 / M15 79).

### 6.1 The funnel, exactly

| Stage | Count | Source |
|---|---:|---|
| POIs armed (registered) | **286** | `ARMED.total` |
| C completions (product path) | **2** on **2** POIs | `C_FUNNEL.completions` |
| C3 `not_in_between` rejects | **1** | `C_FUNNEL.c3_rejects` |
| C routes (menu winners) | **1** | `C_FUNNEL.routes` |
| ONE-STORY intake drops | **0** | `C_FUNNEL.one_story_drops` |
| Submitted (reached the risk seam) | **1** | `MENU_RETRY.menu_submitted` |
| Session blocks | **0** | `C_FUNNEL.session_blocks` |
| Placed | **1** | `C_FUNNEL.placed` |
| Filled | **1** | `C_FUNNEL.fills` |
| Unfilled placements | **0** | `C_FUNNEL.unfilled_placements` |

**Arithmetic closes on every seam:** `2 = 1 C3 + 1 route`; `1 route = 0
ONE-STORY + 1 submitted`; `1 submitted = 0 session + 1 placed`; `1 placed = 1
filled + 0 unfilled`.

**Arming-book note (accounting precision).** `ARMED.total` (286) counts POIs
whose `register_armed` returned `True`; `MENU_COUNTERS.armed_pois` (282) is the
armed map's size at window end. The difference of 4 is exactly the two writers
that pop the map: **1** is the C win (`_win` pops the armed entry) and **3** are
F6 `prune_terminal` retirements issued by the adapter. No episode decision
records a retire (`decisions` contains no `retire`), which is why the map, not
the ledger, is the place to read this.

### 6.2 Completions — one diagonal, two POIs, one bar

Both completions are the **same signal on the same bar**:

| Fact | Value |
|---|---|
| Completion bar | **2025-11-25 09:00 UTC** (H1 bar 3,401 in the 6m series) |
| Terminal index / `known_at` | 3,395 / 3,400 |
| Terminal age at completion | **6** (legal 5–8 under C1) |
| Bars after anchor | **1** (the window's second legal bar) |
| Direction | **SHORT** (up-diagonal throw-over into D1 supply) |
| Entry / stop | **4121.840 / 4155.585** |
| Completion close | **4115.709** |
| ATR at completion | 16.430 |
| Session | **London** |
| `converging` | True |
| Throw past boundary | True (both) |
| Terminal inside the zone band | True (both) |

**Terminal-age distribution:** min 6, median 6, max 6 — a single event, not a
population. **Bars after anchor:** min 1, median 1, max 1 — the completion sits **one bar
after the anchor**, at the start of the legal window with two of its three bars
remaining. It is therefore not a boundary artefact of C1 in either direction:
neither the first bar the swing is knowable nor the last legal bar.

**Completion rate, honestly:** **2 completions from 41 DAY-tier episodes**
(4.9 %) over six months, and both come from **one** diagonal. Trigger C's
reclaim event is genuinely rare on XAUUSD D1→H1 — that is a scarcity fact about
the pattern, and it is exactly why the earlier "0 completions" reading was so
easy to misattribute to scarcity when the real cause was arithmetic.

### 6.3 C3 geometry — one inside, one outside

| POI | Zone | Close | Close vs body | C3 |
|---|---|---|---|---|
| `poi-015013` | 4019.405 – 4158.685 | 4115.709 | **−96.304** (i.e. 96.30 *inside* from the far edge; 43.0 below the top) | **PASS** |
| `poi-013346` | 4161.165 – 4218.505 | 4115.709 | **+45.456 below the body** (2.77 ATR) | **REJECT** |

The reject is the same completion close, 45.456 price units (2.77 ATR) outside
the body — not a marginal miss. A SHORT completion closing *below* a supply zone
that sits above the market is not "the zone confirmed the reversal"; it is price
already gone. C3 behaving exactly as the frozen contract requires: the gate is
not close to a boundary case anywhere in this window, so no tolerance question
arises.

### 6.4 The one route, the placement and the fill

ONE-STORY has nothing to collapse here: the C3 pass is a **single** POI, not a
cluster of nested twins (contrast B's three nested POIs of one zone). The route
passes intake, the risk seam and the session gate untouched:

| Stage | Instant (UTC) | Detail |
|---|---|---|
| Sweep that opened the episode | 2025-11-14 00:00 | DAY `armed_DAY_sweep@169` |
| Completion / confirm | 2025-11-25 09:00 | H1 completion bar closes |
| Submit | 2025-11-25 09:00 | `menu_submitted = 1`, session **london** |
| Placed | 2025-11-25 08:55 (deciding M5 bar stamp) | LIMIT, ticket 1, 0.10 lots |
| Filled | 2025-11-25 09:00 | M2 touch at the limit |

Plan: **SHORT 4121.840, SL 4155.585, TP 4056.120**. Session at route, submit and
place is **London** (09:00 UTC) — inside the frozen §2 hours, so no session
block was involved and no §2 question arises. `C_FUNNEL.session_blocks = 0`,
`other_blocks = {}`: **no route in this book died at risk**.

**No outcome is scored here.** The fill's SL/TP result is deliberately not
reported: this task is a liveness/close-out measurement, and any PnL-adjacent
statement would be an unregistered edge claim.

### 6.5 Why the 3-month mixed book showed 0 routes

The same event, the same two completions. In the **mixed** book the C3-valid POI
was an episode **F had already won** (H1 bar 1,746 — 145 bars before C's pattern
existed), so C never evaluated there at all; its only surviving product completion was the C3-rejected one. In the **C-only** book that episode is free,
C wins it (`won_H1_C`), and the completion routes.

*Basis of the mixed figure:* the mixed product-path count of **1 completion** is
**derived** from the mixed book's own episode ledger in the C1 note (F won
`poi-005144` at H1 bar 1,746; `poi-007302` never had a sweep episode), not
re-measured here — this task measures the C-only book.

So the mixed-book zero is a **one-shot allocation** result, not a C defect and
not scarcity. The precise reading is:

> In the mixed product book C is **signal-only** because F consumes the one
> C3-valid POI before C completes, and the only completion C still receives is
> geometrically outside the body. When C owns the episode, its completion sits
> inside the body and the plan routes, places and fills.

### 6.6 3-month parity vs the recorded mixed-book evidence

| Book | Completions | C3 rejects | Routes | ONE-STORY | Placed | Fills |
|---|---:|---:|---:|---:|---:|---:|
| 3m **mixed**, superset scan (C1 note) | 3 | 1 tested (2 POIs unreachable) | **0** | 0 | 0 | 0 |
| 3m **mixed**, product path (derived, §6.5) | 1 | 1 | **0** | 0 | 0 | 0 |
| 3m **C-only** (this harness, measured) | **2** | **1** | **1** | 0 | **1** | **1** |
| 6m **C-only** (this harness, measured) | **2** | **1** | **1** | 0 | **1** | **1** |

The 3m C-only book and the 6m C-only book agree **exactly** — same counts, same
bar, same plan, same instants. The 6m window contains the 3m window, and there
is **no additional C completion anywhere in June–October**: the extra three
months add episodes but not one C event. That is the strongest form of the
scarcity statement available here.

The single difference between the 3m C-only and 6m C-only rows is the POI
identity of the C3-valid zone (`poi-005144` at 4043.618–4154.435 in the 3m book,
`poi-015013` at 4019.405–4158.685 in the 6m book) — the deterministic POI set is
window-dependent and the surviving zone geometry differs slightly. The **event**
is identical: same completion bar, same close, same entry, stop and instants. The
C3-rejected POI is the same physical zone in both books (4161.165–4218.505), so
the two books agree on which zone is too far and disagree only on which nearby
zone survived detection.

**Cross-window mapping** (plan, not id): entry 4121.840 / SL 4155.585 / TP
4056.120 / completion 2025-11-25 09:00 — identical in every run, including the
mixed-book C1 re-measure. This is the same event the C1 note documented as "3
counterfactual signals", now carried through the full product funnel.

### 6.7 The F-conflict note (explicit, and its limits)

The user's brief asked for an F-conflict note "if any". There is exactly one, and
it points the **opposite way** from a suppression story:

- In the mixed book, the episode F won is the episode whose zone would have
  passed C3. F did not merely pre-empt C; it pre-empted C **on the one POI where
  C was viable**, while leaving C the POI where C fails.
- This is **one event**, N = 1. It is not evidence that F and C3-validity are
  systematically anti-correlated, and nothing here supports a rule that C should
  be given priority over F, or that F's wins should be re-tested against C.
- Changing that allocation would be a **policy act** on the one-shot rule (§12
  chronological first-valid) and is explicitly out of scope. C was not moved
  ahead of F, F was not removed from the mixed book to make C look alive, and the
  C-only book is labelled an upper bound, not a product claim.

### 6.8 Cross-check against the mixed-book liveness audit

The pre-C1 liveness audit recorded C as **DARK** (0 completions, 68 D1 arms) and
the C1 re-measure recorded **3 superset completions / 0 routes**. This scan does
not contradict either: it reports the **product-path** view of the same event
(2 of the 3 superset completions ever evaluate, because the third POI never had
a sweep episode), and it adds the C-only book in which one of the two routes.

| Reading | Value | Why |
|---|---|---|
| Liveness (pre-C1) | 0 / 0 / 0 | arithmetic: expiry 3 < swing lag 5 |
| C1 re-measure, mixed (superset scan) | 3 completions / 0 routes | `from_bar = 0` scan; C3 on one, F-owned on one, no episode on one |
| C1 re-measure, mixed (product path, derived §6.5) | 1 completion / 0 routes | the F-owned POI never evaluates; only the C3-rejected POI survives |
| **This scan, C-only (product path)** | **2 / 1 / 1** | the F-owned episode is free; C3 still rejects the other |

Every row is consistent; none of them is a re-measurement of another.

---

## 7. Determinism and limits

### 7.1 Determinism

The 3m and 6m runs share the same code and the same event, and their route/order/
fill rows are identical except for the window-dependent POI id and the surviving
zone geometry (§6.6). The 6m run was executed **once**; no same-code repeat was
performed in this task, so **no determinism/byte-identity claim is made for the
6m artifacts**. The 3m run is an independent execution of the same harness on a
sub-window and reproduced the same counts and the same plan, which is the
evidence available that the result is not an artefact of a single pass.

### 7.2 Limits (stated, not softened)

- **The C-only book is an upper bound, not the product book.** It answers "what
  does C do when it owns the episode", not "how much C contributes to the live
  mixed book". The 6m **mixed-book** C count remains unmeasured (the frozen menu
  needs hours per six months); the 3m mixed evidence is the only mixed reading.
- **One event, one instrument, one tier map.** 2 completions from one diagonal
  on XAUUSD D1→H1. Nothing here estimates a rate with any precision — a 4.9 %
  episode→completion figure on n = 41 is a description, not an estimate.
- **No SL/TP outcome, no expectancy, no PF.** Deliberately excluded.
- **The hints optimisation is value-identity checked, not byte-identity.** See §5.
- **POI ids are window-dependent.** Comparing across books must be done by plan
  and zone geometry, not by id (§6.6).
- **Arming is not a constant across books.** 286 registered here vs 286 in the B
  book with a different composition; the armed *set* differs because composition
  changes which POIs remain in the map. Only the DAY-tier episode count (41) is
  directly comparable to B's 6m scan, and it matches.

---

## 8. Verdict

**Pre-registered rule (from the task, restated before the counts are read):**

- **0 routes** → `CLOSE C` as `REACHABLE_NOT_LIVE` (confirm the residual).
- **routes/fills > 0 on C-owned** → `ROUTED_WITH_FILLS` (C-owned); the mixed book
  may differ.
- `CODE_CHANGED: NO` unless a (b)/(c) bug is found.

**Measured C-only 6m: 2 completions → 1 C3 reject → 1 route → 1 placement → 1
fill**, in-session (London), with a single POI and no ONE-STORY or risk block.
Routes and fills are **not** zero, so the second branch applies:

**VERDICT: `ROUTED_WITH_FILLS` (C-owned)** · **`CODE_CHANGED: NO`** ·
**`LOGIC_CHANGED: NO`**.

**Why no code follows from this.** The result is not a (b) bug: C1 already
shipped and the completion lands inside the C1 window at age 6 with one bar of
life left. It is not a (c) config defect: C is admitted on DAY, the matrix
forbids no cell, the route passes the risk seam and the session gate, and the
only reject is C3 doing its job on a completion 2.77 ATR outside the body.
Nothing needs repairing; a code change here would be threshold fishing.

**Scorecard:**

- `C → ROUTED_WITH_FILLS` **for C-owned menu episodes** (1 route, 1 placement,
  1 fill over six months, all one event).
- `C → SIGNAL_ONLY` **in the mixed product book** (3m: the C3-valid POI is
  F-owned; the surviving completion is C3-rejected). `LIVE_VALIDATION` is not
  claimed — no 6m mixed run exists.
- `REACHABLE_NOT_LIVE` is **superseded** as the headline status. It remains
  correct *for the mixed book*, which is now stated as `SIGNAL_ONLY` for the
  allocation reason above, not as a reachability failure.

**What would change this verdict:** a 6m mixed-book run showing C still at 0
routes (expected, by the allocation argument — and it would confirm rather than
overturn this reading); or a C completion in a *new* window that C3-rejects
marginally (which would make the C3 boundary question live). Neither is
authorised here.

**Frozen in this task:** C1's anchor, `TRIGGER_C_EXPIRY_EXTRA`,
`N_BAR_HTF/LTF`, `MENU_EXPIRY_BARS`, C3 `in_between`, the 0.5 × ATR zone band,
the §2 EQH tolerance and sessions, the tier table (C stays DAY-only), ONE-STORY,
R7, the TP/SL/age/rank path, F, and every A/B/D/E behaviour. No expectancy, PF,
win-rate or edge statement.

---

## 9. Governance

- **Deliverables:** this report + `06_RESEARCH/BRANCH_C_STORY_CARD.md` + harness
  `06_RESEARCH/scripts/branch_c_closeout_6m.py`.
- **Artifacts (gitignored):** `06_RESEARCH/results/branch_c_closeout_6m/` —
  `summary.json`, `completions.csv`, `c3_rejects.csv`, `routes.csv`,
  `episodes.csv`, `orders.csv`, `fills.csv`, `run.log`, and the `3m/` parity
  subdirectory.
- **Artifact SHA-256 (6m):** completions `5cf45e8d…`, c3_rejects `665d5d2d…`,
  routes `d2070e1e…`, episodes `e93ce402…`, orders `b7cf3649…`, fills
  `2f0ea975…`.
- **No `04_SRC` change.** `git diff -- 04_SRC` is empty; `locked_constants.py`,
  the tier table, C3, the C trigger and the C1 anchor are untouched.
- **Suite:** unchanged — 1,564 passed / 7 skipped
  (`cd 04_SRC && PYTHONPATH=. python -m pytest -q`); not re-run here because no
  production file changed.
- `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` carry a
  2026-11-29 C close-out entry.
- **NEXT = Architect accept → close C → E close-out.** No C implementation is
  authorised by this report; the allocation question between F and C is a policy
  decision the Architect owns, not a repair.
