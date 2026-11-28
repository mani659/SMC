# BRANCH A — 6-MONTH PRODUCT SCAN + VERDICT

**Status:** COMPLETE 2026-11-28. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Companion:** `06_RESEARCH/BRANCH_A_STORY_CARD.md` (intended story vs as-coded path)
**Upstream:** `06_RESEARCH/PRODUCT_BRANCH_LIVENESS_REPORT.md` (3m mixed-book run),
`06_RESEARCH/BRANCH_A_ROOT_CAUSE.md`, `06_RESEARCH/BRANCH_A_E2E_REPORT.md`
**Harness:** `06_RESEARCH/scripts/branch_a_closeout_6m.py`
**Artifacts (gitignored):** `06_RESEARCH/results/branch_a_closeout_6m/`
(`summary.json`, `completions.csv`, `routes.csv`, `orders.csv`, `fills.csv`, `run.log`)

No expectancy, PF, win-rate or edge statement is made anywhere in this report.

---

## 1. Question

Does Trigger A — HTF POI → R2 sweep → LTF CHOCH — complete, route, place and fill on the
product menu path over the frozen **6-month** window, and when it does not, **which gate
killed it**? Report counts and death reasons only.

---

## 2. Window (declared before any count was read)

| Field | Value |
|---|---|
| M1 load / warm-up | **2025-05-01 00:00 UTC** |
| Exec bounds | **2025-06-01 → 2025-11-30 23:59 UTC** (M5) |
| Exec TF | M5 |
| Detection TFs | D1, H4, H1, M15 |
| Detection batches | every 48th M15 close (12 h) — **249** instants |
| Loop start (first available M5 bar) | **2025-06-01 22:00 UTC** (2025-06-01 is a Sunday; no bar is synthesised) |

This is the **same frozen 6m product calendar** used by
`06_RESEARCH/scripts/frozen_funnel_6m_new_contract.py` (`LOCKED_LOAD 2025-05-01`,
`LOCKED_FROM 2025-06-01`, `LOCKED_TO 2025-11-30`), tilted onto the menu composition of
`product_branch_liveness.py`. Nothing was re-picked after counts were seen.

---

## 3. Composition (imported, not forked)

Identical to the branch-liveness / A Phase-0 product path, with one **measurement-scope**
change:

```
MultiTFProductRuntime.run_batch            detection batches -> armed POIs
  -> ProductMenuEngine.register_armed      F5 arm instant = batch decision instant
  -> ProductMenuEngine.on_execution_bar    R2 sweep -> one-shot window -> confirm
  -> PipelineAdapter.queue_menu_candidate  ONE STORY intake -> risk seam
  -> BacktestRunner                        risk -> pending LIMIT -> M2 touch -> SL/TP/BE
```

* The per-bar driver is **`menu_trade_funnel.MenuCycle`, imported verbatim** (the same
  reuse as `product_branch_liveness.py`), so the batch cadence, feed visibility
  (`as_of` = M5 bar close), one-submit call site and runner wiring are the frozen ones.
* Risk/session configuration is the frozen FR-4 one: `allowed_sessions = (ASIA, LONDON,
  NEW_YORK)`, `news_events = []`, `spread_price = 0.0`, default `CostConfig`.
* **A-only scoping:** `ProductMenuEngine(tiers=A_TIERS)` where `A_TIERS` is the frozen
  `PRODUCT_MENU_TIERS` with `trigger_types` narrowed to `TriggerType.A_CHOCH` — same
  detection TF, same confirmation TFs, same `MENU_EXPIRY_BARS = 20`, same sweep/arm/§5
  rules. This is the instance-scoped tier table the engine documents for parallel books
  (`product_menu_mtf.py:362`), not a module-global patch, and **no `04_SRC` file is
  edited**.

**Honesty about that scoping (material).** A-only is not a neutral filter: with no other
branch competing for a POI's one-shot menu episode, A wins episodes it loses in the mixed
book. So:

* this scan measures **A's own funnel** — "if A's confirmation is what the menu trades,
  what happens?" — and is an **upper bound** on A's product contribution;
* the mixed-book measurement of A's *contribution* is the recorded 3m liveness run
  (§6), where A won only 3 of 82 episodes.

Both numbers are reported; neither is presented as the other.

---

## 4. Instrumentation (read-only, restored in `finally`)

| Tap | What it records |
|---|---|
| `ChochReversalTrigger.evaluate` wrap | every non-`None` A completion: POI, detection TF, confirmation TF, bar index, bar-close UTC, session at completion, signal entry/stop |
| `ProductMenuEngine._candidate` wrap | C3 `not_in_between` rejects (the choke point that turns a completion into "no plan") |
| `ProductMenuEngine.register_armed` wrap | armed POIs by detection TF |
| `ProductMenuEngine.on_execution_bar` wrap | the `as_of` instant (submit clock) |
| `PipelineAdapter.queue_menu_candidate` wrap | submit instant + session at submit + intake verdict |
| `PipelineAdapter._duplicate_story` wrap | ONE-STORY drops counted **directly** per trigger (not by elimination) |
| `CountingOrderBook` / `PositionStore` subclasses | placement and fill rows with the production `trigger` field |

No return value is altered by any tap; no strategy module, tier, threshold, constant or
risk rule is edited; `locked_constants.py` is untouched.

**Session classification** uses the frozen §2 hours through
`smc.utils.timestamps.detect_session` (Asia 00–07, London 07–13, NY 13–20 UTC;
**20:00–24:00 UTC belongs to no session**).

---

## 5. Cost, and the one harness-level optimisation

The frozen menu path is super-linear: the router re-derives the confirmation series on
every evaluation. A profile of the 3m window named the cost exactly —
`choch_classifier._invert_candles` **20,540,618 calls / 250.7 s** inside only **3,287**
`ChochReversalTrigger.evaluate` calls, plus `_invert_swings` (133.2 s) and
`detect_swings` (310.3 s, 0.24 s/call on a 57k-bar prefix) — because
`trigger_router.evaluate_at` builds a `TriggerContext` **without** the adapter's
incremental `SeriesState` hints, so the classifier mirrors the series from scratch.

For the 6m window that is prohibitive. The harness therefore installs a **pure-function
memo** on `_invert_candles` / `_invert_swings`, keyed on `(id(list), len(list))`
(append-only series, deterministic mirroring), **restored in `finally`**. Production
files are not modified.

**Decision-identity proof (A/B, same window, same code):** 3m profile, first **2,500** M5
bars, memo OFF vs ON →

| | OFF | ON |
|---|---:|---:|
| A completions | 3 | 3 |
| distinct POIs | 2 | 2 |
| C3 rejects | 2 | 2 |
| routes | 1 | 1 |
| submitted | 1 | 1 |
| ONE-STORY drops | 0 | 0 |
| session blocks | 0 | 0 |
| placed / fills | 1 / 1 | 1 / 1 |
| armed POIs | 34 | 34 |
| `MENU_COUNTERS` | — | **identical** |
| elapsed | 318.6 s | 151.0 s (2.1×) |

Every funnel and menu counter is identical, so the memo changes speed only. The reported
6m numbers come from the memo-enabled run; `INVERSION_MEMO` is stamped in
`summary.json`.

---

## 6. Results — 6-month window

**Run:** single continuous pass, `EXEC_BARS_RUN = 35,725`, `BATCHES = 249`,
`BATCH_ERRORS = 0`, `MENU_ERRORS = 0`, elapsed **1,984 s (33.1 min)**;
`SERIES_HINTS_STATS` = 237,127 router calls / 9,485 verification checks and
113,671 swing lookups / 568 checks, **0 mismatches** (a mismatch raises, so the run
would have failed rather than continued).

### 6.1 The funnel, exactly

| Stage | Count | Note |
|---|---:|---|
| Armed POIs | **286** | D1 96 · H1 64 · H4 47 · M15 79 |
| A completions (non-`None`) | **120** | 66 distinct POIs |
| — C3 `not_in_between` rejects | **73** | completion close outside the POI body |
| **A routes** (menu winners) | **47** | all five non-DAY tier/TF pairs |
| — ONE-STORY intake drops | **18** | duplicate plan already live |
| Submitted to the risk seam | **29** | `menu_submitted` |
| — session blocks | **6** | all in the 20:00–24:00 UTC gap |
| **Placed** | **23** | every placement in-session |
| **Fills** | **21** | 2 placements never filled |
| Unfilled placements | **2** | price never reached the limit (see 6.5) |

**Arithmetic closes on every seam:** `120 = 73 C3 + 47 routes`;
`47 = 18 ONE-STORY + 29 submitted`; `29 = 6 session + 23 placed`;
`23 = 21 filled + 2 unfilled`. No route is unaccounted for.

**Episode (one-shot) deaths, separated from ONE-STORY:** `episodes_opened = 458` →
**393 expired without a plan** (the window closed with no A winner — the CHOCH either
never completed inside it or its completion was C3-rejected), **47 won** (one plan per
won window), **18 still ACTIVE at window end** (`393 + 47 + 18 = 458`). So the dominant A
death is **pre-plan**: 86 % of the POI windows a sweep opens produce no A plan at all.
That is a statement about the trigger's frequency and C3 geometry, not about any gate
downstream of the plan.

### 6.2 Death reasons (the only thing that matters for the verdict)

| Reason | Count | Share of routes | Class |
|---|---:|---:|---|
| Filled | 21 | 44.7 % | completion |
| Placed, never reached (resting window) | 2 | 4.3 % | completion (price never touched) |
| **ONE-STORY duplicate** | **18** | **38.3 %** | plan identity (not a lost trade — see 6.4) |
| **Session (single submission, no retry)** | **6** | **12.8 %** | **composition gap relative to "A confirmed"** |
| C3 reject (pre-route, from the 120 completions) | 73 | — | geometry |
| Episode expired without a plan (pre-plan) | 393 of 458 windows | — | trigger frequency / C3 geometry |

No other blocker fires for A in this window: **zero** news, breaker, same-level, sweep,
spread or R7 `skip_place_far_from_zone` blocks; `menu_retry_blocked = 0`,
`menu_resubmitted = 0`, `menu_pending = 0`, `expired_giveup_unfilled` untouched.

### 6.3 In-session vs out-of-session

| | Count | Share |
|---|---:|---:|
| Routes in-session (UTC at confirmation) | **40 / 47** | **85.1 %** |
| Routes at 20:00–24:00 UTC | 7 | 14.9 % |
| Placements in-session | 23 / 23 | 100 % |

Sessions at route: ASIA 17 · LONDON 14 · NEW_YORK 9 · none 7. The seven out-of-session
routes are exactly the **6 session blocks + 1 ONE-STORY duplicate**
(`poi-013537`, the twin of the 20:15 blocked `poi-013339`). Session blocks by clock:
22:05 (Jul 17), 20:20 (Aug 25), 22:15 (Oct 12), 23:05 (Nov 16), 20:15 (Nov 18),
23:10 (Nov 26) — every one inside the frozen §2 gap, none a misconfigured allow-list.

A completions are similarly mostly in-session (85/120 = 70.8 %; ASIA 37, LONDON 28,
NEW_YORK 20, none 35).

### 6.4 ONE-STORY is the largest suppressor — and it costs no trade

The 18 drops are 12 duplicate plans proposed by *other POIs*, collapsed onto a twin that
did place: `poi-001020` ×5, `poi-004184` ×2, `poi-012605` ×2, and 9 ×1. In every case the
surviving twin's order exists in the book (23 placements for 29 submissions + 18 drops =
47 routes). So ONE-STORY removes **duplicate proposals**, not A opportunities: its
38.3 % share of routes is not a 38.3 % loss of trades.

### 6.5 The two placements that never filled

| POI | Tier | Limit | Best price within the next 6 h | Miss |
|---|---|---|---:|---:|
| `poi-001020` | H1 | LONG 3269.448 (placed 2025-06-30 01:20) | low 3270.808 | **1.360** above the limit |
| `poi-012384` | H4 | LONG 4258.645 (placed 2025-10-20 11:20) | low 4259.098 | **0.453** above the limit |

Both rested and expired unfilled because price never touched them — an honest
"no-fill", not a gate.

### 6.6 Routes by tier and shape

| Tier | Routes | Completions (det/confirm) |
|---|---:|---:|
| H1 | **23** (H1/M5 11 · H1/M1 12) | 48 (H1/M5 21 · H1/M1 27) |
| H4 | **14** (H4/M5 13 · H4/M15 1) | 55 (H4/M5 47 · H4/M15 8) |
| M15 | **10** (M15/M1 10) | 17 (M15/M1) |
| DAY (D1/H1) | **0** | 0 |

Direction: LONG 37 / SHORT 10. CHOCH rule: Rule 1 107 / Rule 2 13 (Rule 3 never
live-eligible). A therefore reaches the menu on H4, H1 and M15, and never on the DAY
tier in this window.

### 6.7 Cross-window consistency with the recorded 3m mixed book

The last three months of this 6m run reproduce the 3m liveness events exactly, under
different deterministic POI ids (ids depend on window start):

| 3m mixed (`product_branch_liveness`) | 6m A-only here | Same plan? |
|---|---|---|
| `poi-004984` H4 SHORT 4073.375 / 4083.6034388930066 — session block 2025-11-18 20:15 | `poi-013339`, identical entry/SL, session block 2025-11-18 20:15 | **yes** |
| `poi-005169` — ONE-STORY duplicate of it | `poi-013537`, same plan, same instant | **yes** |
| `poi-004034` H4 LONG 4167.225 / 4161.0897888156605 — session block 2025-11-26 23:10 | `poi-012314`, identical entry/SL, session block 2025-11-26 23:10 | **yes** |

This is a dated-arithmetic check, not a determinism claim: the three events that the 3m
mixed book attributed to A reappear here unchanged.

### 6.8 Where the 6m cost went (measured)

`SECTION_SECONDS`: `menu_on_execution_bar` **1,524.2 s** (76.8 %),
`detection_batch` 441.6 s (22.3 %), `runner_on_bar` 12.9 s (0.7 %), total 1,984 s.
The menu is the cost centre by construction — it evaluates every closed confirmation bar
of every live episode (the F2 "every bar" rule), which is also why the unoptimised
variant needed multiple hours for this window.

### 6.9 What the 6m scan says about the three failure stories

* **"A is calendar-dead" (V1):** rejected as a general statement and accepted as a
  window effect — 85.1 % of A routes and 100 % of placements are in-session over 6m.
* **"Session one-submit zeros validation" (V2):** real but small — 6 of 47 routes
  (12.8 %), all in the §2 gap, each submitted once and never retried
  (`supports_candidate_outcomes` absent on `BacktestRunner`).
* **"ONE-STORY / F one-shot dominates" (V3):** true by count (38.3 % of routes) but it
  removes duplicate plans whose twin placed, not opportunities.

---

## 7. Determinism and limits

### 7.1 Determinism

**Single run — no dual-run determinism claim.** What is recorded instead:

* artifact SHA-256 in `summary.json` (`completions.csv` `4a43d0c2…`, `routes.csv`
  `dfc50e6c…`, `orders.csv` `2d11d0b0…`, `fills.csv` `faf31d95…`);
* **independent count agreement with the unoptimised path:** the abortive slow run (memo
  only, no series hints) recorded at bar 8,000 the same `winners=10 / placed=4 / fills=3`
  as this run at the same bar;
* the memo A/B (§5) and the hints A/B (identical `A_FUNNEL` **and** `MENU_COUNTERS`),
  plus 9,485 + 568 fail-loud value checks against the frozen detector.

### 7.2 Limits (stated, not softened)

1. **A-only scoping is an upper bound on A's product contribution.** With no other
   branch competing for a POI's one-shot episode, A wins episodes the mixed book gives
   to F. The 6m funnel is therefore "A's own funnel", not "what the 6m mixed product
   book would have traded".
2. **No 6m mixed-book run exists** (the frozen menu composition needs hours per 6
   months; the recorded mixed measurement is the 3m liveness run: A = 3 routes, 0
   placements, 2 session blocks, 1 ONE-STORY drop).
3. **Zero spread / zero cost, `news_events=[]`** — the frozen FR-4 diagnostic
   convention, not execution realism. No PnL, PF, expectancy or edge is computed or
   implied.
4. **No fills beyond the window**: positions still open at 2025-11-30 are not counted as
   fills-with-outcome; `fills` counts opened positions.
5. **The two harness perf aids are measurement-only** and were validated by A/B; a value
   mismatch would have failed the run (`HintMismatch`), not been silently tolerated.
6. **POI ids are window-dependent** (deterministic counter from the window start), which
   is why §6.7 maps events by plan, not by id.

---

## 8. Verdict

> **V1 — A is functionally OK on the product path.** Over the frozen 6-month window A
> completes, routes, places and fills: **47 routes, 23 placements, 21 fills**, with
> **85.1 %** of routes and **100 %** of placements in-session. The 3-month window's
> "A never fills" was a **window/competition effect**, not an A defect.

**Scorecard:** `A → ROUTED_WITH_FILLS` **for A-owned menu episodes** (this scan).
`LIVE_VALIDATION` is **not** claimed: that needs the mixed product book plus live-path
behaviour, and the only mixed measurement on record (3m) is `ROUTED_ONLY`.

**Composition gap to rule on (not implemented):** the 6 session-blocked routes are a
*single* submission each, blocked in the §2 gap and never retried because
`BacktestRunner` does not advertise `supports_candidate_outcomes`. Under S2 that is a
composition gap relative to "A confirmed", exactly as `BRANCH_A_STORY_CARD.md` §4 states.
It is **12.8 % of A routes** — enough to matter for validation honesty, far too small to
explain the 3m zero. The fix is the already-documented **F7 backtest parity**, which is
**global** (all triggers, F's frozen reference numbers would move) and therefore needs a
dated Architect ruling; nothing was changed here.

**What would change this verdict:** a 6m *mixed-book* run showing A still at 0
placements. That is a compute question (the frozen menu needs hours per 6 months), not a
logic question, and it is the one measurement this close-out could not afford.

**Frozen in this task:** §2 hours, CHOCH/EQH/C3/zone thresholds, ONE-STORY, tier table,
F path, risk sizing, `locked_constants` values. `LOGIC_CHANGED: NO`, `CODE_CHANGED: NO`
(no `04_SRC` edit; the only new files are the harness and two research documents).

---

## 9. Governance

- Deliverables: this report + `06_RESEARCH/BRANCH_A_STORY_CARD.md`; harness
  `06_RESEARCH/scripts/branch_a_closeout_6m.py`; artifacts gitignored.
- `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` updated.
- **NEXT = Architect accept V1 → implement F7 parity (dated ruling) / close A / next
  tag.** No implementation is authorised by this report.
