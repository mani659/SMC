# BRANCH E — 6-MONTH CLOSE-OUT REPORT (E-scoped product scan + verdict)

**Status:** COMPLETE 2026-11-29. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Companion:** `06_RESEARCH/BRANCH_E_STORY_CARD.md` (intended story, EQH role,
as-coded gate order, non-goals)
**Upstream:** `06_RESEARCH/BRANCH_E_ROOT_CAUSE.md`,
`06_RESEARCH/BRANCH_E_E2E_REPORT.md`
**Harness:** `06_RESEARCH/scripts/branch_e_closeout_6m.py` (product scan +
superset), `06_RESEARCH/scripts/branch_e_neckline_probe.py` (lag probe)
**Artifacts (gitignored):** `06_RESEARCH/results/branch_e_closeout_6m/`
**No** expectancy, PF, win-rate or edge statement is made anywhere in this
report.

---

## 1. Question

The 3-month audit recorded Trigger E as `DARK_IN_WINDOW` with **0** product
completions and 68 armed D1 POIs, and localised every death to the frozen §2
EQH equality tolerance: the nearest adjacent H1 swing-high pair in that window
was 6.7 pips apart, 0 of 92 pairs inside the 4.5-pip tolerance.

One question is left, and it is the one A, B and C were closed on:

> **On the PRODUCT menu path over the frozen 6-month window, does Trigger E ever
> complete, pass C3, route, submit, survive session / ONE-STORY, place and fill —
> and if it stays dark, is the cause still the EQH tolerance, or something
> downstream of it?**

The 3-month window cannot answer the second half: its narrow window contained no
near-equal H1 high pair at all. Six months contains the rest of the year's
structure — including, as it turns out, exactly one qualifying double top.

---

## 2. Window (declared before any count was read)

| Item | Value |
|---|---|
| Calendar | frozen 6m product calendar of `frozen_funnel_6m_new_contract.py` — the same window as the A, B and C close-outs |
| Warm-up / M1 load | **2025-05-01** |
| Execution window | **2025-06-01 00:00 → 2025-11-30 23:59 UTC** |
| Execution TF | **M5** |
| Execution bars run | **35,725** |
| Detection TFs | D1, H4, H1, M15 (batched every 48 M15 bars = 12 h → **249 batches**) |
| Confirmation TFs | frozen `PRODUCT_MENU_CONFIRMATION_TIMEFRAMES` (unchanged) |
| Loop start | 2025-06-01 22:00 UTC (June 1 is a Sunday; the loop starts on the first bar at/after the bound, no synthetic bar) |

The 3m profile re-uses the LOCKED Phase-4 calendar (warm-up 2025-08-01, exec
2025-09-01 → 2025-11-30, 17,840 M5 bars, 124 batches) and exists only as a
**parity check** against the recorded E evidence.

---

## 3. Composition (imported, not forked)

The frozen product stack is used verbatim: `menu_trade_funnel.MenuCycle` as the
per-bar driver, `MultiTFProductRuntime` → `ProductMenuEngine.register_armed` /
`on_execution_bar` → `PipelineAdapter.queue_menu_candidate` → `BacktestRunner`
(risk → pending LIMIT → M2 touch fill → SL/TP/BE). The only difference from the
production book is the tier `trigger_types` tuple, supplied at the instance level
through the engine's own seam (`ProductMenuEngine(symbol="XAUUSD", tiers=...)`).
**No `04_SRC` edit.**

### 3.1 E-only scoping — admission preserved, competition removed

Each frozen tier is narrowed to the triggers it **already admits** that are
Trigger E:

| Tier | Frozen admission | E-scoped tuple | Effect |
|---|---|---|---|
| DAY (D1 → H1) | `_DAY_TRIGGERS = tuple(TriggerType)` | **`(E,)`** | E evaluated as in production |
| H4 (H4 → M5/M15) | `_TIER_ADF = (A, D, F)` excludes E | **`()`** | nothing evaluated (as in production) |
| H1 (H1 → M5/M1) | `_TIER_ADF` excludes E | **`()`** | nothing evaluated |
| M15 (M15 → M5/M1) | `_TIER_ADF` excludes E | **`()`** | nothing evaluated |

`product_menu_mtf.py:238-250`. **No tier injection**: E is not added to
H4/H1/M15. The harness asserts the table at import
(`E_TIERS[0].trigger_types == (E,)`, every other tier empty, DAY detection D1 and
confirmation H1 only), so a silent drift raises before any measurement.

**Honesty about that scoping (material).** E-only is not a neutral filter. With
A, B, C, D and F removed, no other branch can consume a D1 POI's one-shot
episode before E evaluates, and no other trigger can submit first. An E count
here is therefore an **upper bound** on the same E count inside the mixed book.
It cannot manufacture a completion — the trigger's own gate is upstream of the
menu — but it does remove downstream competition, which is exactly what a
close-out must remove to answer "can E complete at all".

---

## 4. Instrumentation (read-only, restored in `finally`)

| Tap | Records |
|---|---|
| `RsiDivergenceTrigger.evaluate` | every call (counted) and every non-`None` completion with its full geometry: peak pair indices/levels/gap, EQH test, zone band, neckline, close, RSI pair, direction, session; returned value passes through unchanged |
| `ProductMenuEngine._candidate` | C3 `not_in_between` rejects (the single choke point where a confirmation fails to become a plan) |
| `ProductMenuEngine.register_armed` | armed POIs by detection TF (objects kept for the superset scan) |
| `ProductMenuEngine.on_execution_bar` | the clock (`as_of`) used by the submit stamp |
| `PipelineAdapter.queue_menu_candidate` | one row per menu winner handed to the adapter, with its submit instant and session |
| `PipelineAdapter._duplicate_story` | ONE-STORY intake drops, with the owner |
| recording order-book / position-store | the production `trigger` field per placement and per fill |

**Session classification** uses the frozen §2 hours through
`utils/timestamps.detect_session` (Asia 00–07, London 07–13, NY 13–20 UTC, all
end-exclusive, so **20:00–24:00 UTC belongs to no session**).

**Fail-loud trigger mix.** The harness aborts (`TRIGGER_MIX_VIOLATION`) if any
route, order or fill is not `E`. With an empty funnel the check is vacuously
satisfied; it is stated rather than claimed as evidence.

**The superset scan** (below) runs after the product pass, with the tap removed,
using the REAL `RsiDivergenceTrigger.evaluate` on every H1 bar of the window ×
every armed D1 POI with `from_bar = 0`. Hints supply the Wilder ATR/RSI prefix
series and the pre-mirrored candles/swings, so the production code path runs
unmodified.

---

## 5. Cost, and the harness-level optimisation

| Run | Bars | Batches | Wall clock | Errors |
|---|---:|---:|---:|---|
| 6m | 35,725 | 249 | **17.9 min** (`1,074.5 s`) | `BATCH_ERRORS = 0`, `MENU_ERRORS = 0` |
| 3m | 17,840 | 124 | **3.2 min** (`191.3 s`) | `BATCH_ERRORS = 0`, `MENU_ERRORS = 0` |

The superset scan costs **5.8 s** (285,984 evaluations) because the staged gates
are cheap and the trigger rejects at the equality gate or the zone band before
any neckline work.

The run uses the A/B/C close-out `SeriesState` hints through the documented
`TriggerRouter.evaluate_at(..., hints=)` contract — a **harness-only** perf aid,
never a production path. It is fail-loud: every 25th router call compares the
incremental swings with the menu's own `detect_swings` output and raises
`HintMismatch` on any difference. Measured: **423,312 router calls / 16,932
checks + 189,885 `_swings_for` calls / 949 checks, 0 mismatches** on 6m
(**93,453 / 3,738 + 230** on 3m). A mismatch would have aborted the run.

*Stated limit:* value identity on the swing series, not byte identity between
hinted and un-hinted runs. A full un-hinted 6m run is super-linear/infeasible at
this scale (the same finding as the A/B/C close-outs).

**Run interruption (recorded for honesty).** The first 6m attempt was stopped by
a runner restart at bar 35,000 of 35,725 and wrote no artifacts; its log is kept
as `run_6m_aborted_runner_restart.log`. The reported run is the complete second
pass with unchanged code.

---

## 6. Results — 6-month window

**Run:** single continuous pass, `EXEC_BARS_RUN = 35,725`, `BATCHES = 249`,
`BATCH_ERRORS = 0`, `MENU_ERRORS = 0`, 17.9 min, **286 POIs registered** across
the four detection TFs (D1 96 / H4 47 / H1 64 / M15 79) — the same arm census as
the A/B/C 6m books, as expected (arming is trigger-independent).

### 6.1 The funnel, exactly

| Stage | Count | Source |
|---|---:|---|
| POIs armed (registered) | **286** | `ARMED.total` |
| E evaluations on the product path | **14,161** | `E_EVALUATIONS.trigger_evaluate_calls` |
| E completions | **0** | `E_FUNNEL.completions` |
| C3 `not_in_between` rejects | **0** | `E_FUNNEL.c3_rejects` |
| E routes | **0** | `E_FUNNEL.routes` |
| ONE-STORY drops | **0** | `E_FUNNEL.one_story_drops` |
| Submitted | **0** | `E_FUNNEL.submitted` |
| Session blocks | **0** | `E_FUNNEL.session_blocks` |
| Placed / filled | **0 / 0** | `E_FUNNEL.placed`, `E_FUNNEL.fills` |

**The funnel dies at its first stage.** E was evaluated **14,161** times by the
menu over six months (every confirmation bar of every swept DAY episode, three
triggers removed from the DAY router) and returned **0** signals. Nothing
downstream — C3, ONE-STORY, risk, session, placement, fill — was ever reached,
so no downstream gate can be blamed or exonerated by this book.

**Episode ledger (the honest denominator):** 652 episodes total; **41 on the
E-admissible DAY tier** (29 expired without a plan, 12 still active at window
end). The 611 mid-tier episodes (H4 71 / H1 146 / M15 394) cannot produce an E
plan — E is not in `_TIER_ADF` — and are excluded from any E-rate statement.

### 6.2 The superset scan — where a completion could have been

Because the product path produced no completion, the harness ran the root-cause
method over a **superset** of the menu's coverage: every H1 bar of the window ×
every armed D1 POI, `from_bar = 0` (no episode window, no one-shot consumption,
no arm-time restriction). 2,979 H1 bars × 96 D1 POIs = **285,984** opportunities.

| Stage | Gate (production order) | Pass count |
|---|---|---:|
| S0 | (bar × POI) opportunities | **285,984** |
| S1 | two H1 swing highs exist before the bar | 285,984 |
| S2 | second high **≥** first high | 111,056 |
| **S3** | **§2 EQH equality: `|h2 − h1| ≤ 4.5 pips` (0.45)** | **352** |
| S4 | second high at the POI zone (± 0.5 ATR) | **66** |
| S5 | second high post-arm (`from_bar = 0` ⇒ same as S4) | 66 |
| S6 | RSI(14) divergence `r2 < r1` | **66** |
| **S7** | **first neckline break at this bar** | **0** |

Real `RsiDivergenceTrigger.evaluate` over the same 285,984 opportunities:
**0 signals**. Staging and production agree exactly
(`STAGED_EQUALS_REAL: true`), so the null is the trigger's, not the harness's.

**This is the 6m correction to the 3m story.** Over three months (Sep–Nov) the
equality gate was empty (S3 = 0). Over six months it is **not**: 352 (bar × POI)
rows pass EQH, 66 of those also have the second peak at the zone **and** the
required RSI divergence. **The binding gate in this window has moved downstream
to S7 — the "first close beyond the neckline".**

### 6.3 The one near-equal double top — and why it still cannot fire

The 352 S3 rows dedupe to **two adjacent H1 swing-high pairs** (the third
qualifying row set is the same pair seen from three armed POIs). One pair is
zone-relevant, EQH-valid and RSI-divergent:

| Fact | Value |
|---|---|
| Bar the second peak becomes knowable | H1 index **1,478** — close **2025-07-30 15:00 UTC** |
| Peak 1 / Peak 2 (H1 index) | **1,464 / 1,473** |
| Peak gap | **3.1 pips** (0.31 price units) — inside the 4.5-pip tolerance |
| RSI at peak 1 / peak 2 | **56.2015 → 56.0208** — bearish divergence present |
| Neckline | **3321.655** (lowest low between the peaks) |
| First body close beyond the neckline | index **1,476** — i.e. **3 bars after peak 2** |
| `N_BAR_HTF` confirmation lag | **5 bars** — a fractal at `i` is knowable at `i + 5` |
| POIs affected | `poi-005306`, `poi-005373`, `poi-006302` (three armed D1 SHORT zones) |

The first break happens at `peak2 + 3`. The second peak does not exist for the
detector until `peak2 + 5`. By the first bar on which E can see the pair
(1,478), the neckline break is already in the past, so the earlier-break guard
(`any(close < neckline for i in range(peak2 + 1, bar))`) rejects it — correctly,
by the frozen rule.

The dedicated probe (`branch_e_neckline_probe.py`) classifies every unique
qualifying pair: **3 of 3 = `BREAK_BEFORE_KNOWABLE`**, break lag **3 bars**
(min = max = 3). **0** are `BREAK_AFTER_KNOWABLE` — i.e. there is no case where
the harness missed a break it should have emitted. `0` are `NO_BREAK`.

**So E's 6m residual has two layers, and the second is new:**

1. **The tolerance is still the primary scarcity.** Only **2 of 180** adjacent
   H1 swing-high pairs (and 3 of 180 low pairs) are within 4.5 pips in six
   months; the median adjacent gap is 132.5 pips. A double top in the §2 sense
   is a genuinely rare structure.
2. **When one occurs, the frozen observation clock makes its first break
   unobservable.** The pattern's confirmation lag (5 bars) exceeds the time
   between the second peak and the neckline break (3 bars) in the only instance
   in the window. This is the same *class* of arithmetic as C1: a frozen
   "first event" plus a frozen confirmation lag can be jointly unsatisfiable.

**No code follows from either layer.** Layer 1 is a frozen tolerance doing its
job; layer 2 is a frozen trigger rule meeting a frozen detector lag. "Accept the
break after knowability" or "expire from knowability" would change what E
trades — a policy amendment in the C1 mould, not a repair — and is explicitly
out of scope here (see §8, option E1).

### 6.4 EQH / regime evidence — the 6m spacing (recomputed, not inherited)

H1 structural swings in the 6m window (`detect_swings`, in-window only):

| Measure | Swing highs | Swing lows |
|---|---:|---:|
| Swings | **181** | **181** |
| Adjacent pairs | **180** | **180** |
| Minimum adjacent gap | **3.1 pips** | **1.37 pips** |
| 10th percentile gap | 22.5 pips | 23.3 pips |
| Median adjacent gap | **132.5 pips** | 159.44 pips |
| Maximum adjacent gap | 2,201.33 pips | 1,427.46 pips |
| **Adjacent pairs ≤ 4.5 pips** | **2** | **3** |
| Any-two pairs | 16,290 | 16,290 |
| Any-two pairs ≤ 4.5 pips | 35 | 34 |

Six months does produce a handful of equal-high candidates — the 3m window
produced **none** — but 2 of 180 adjacent high pairs is 1.1 %, and the one that
also satisfies zone + RSI + first-break is zero. **This is the EQH evidence the
brief asked for, restated for the longer window: the pattern is rare, not
impossible, and rarity alone would still leave E dark at this rate.**

### 6.5 3-month parity — exact against the recorded audit

| Measure | Recorded 3m audit | This harness, 3m |
|---|---:|---:|
| D1 POIs armed | 68 | **68** |
| (bar × POI) opportunities | 101,252 | **101,252** |
| S2 second high ≥ first | 30,180 | **30,180** |
| **S3 within EQH** | **0** | **0** |
| S4–S7 | 0 | 0 |
| Real trigger signals | 0 | **0** |
| Near-miss rows (peak at zone) | 179 | **179** |
| Near-miss rows within EQH | 0 | **0** |
| Closest near-miss gap | 13.93 pips | **13.93 pips** |
| Median near-miss gap | 250.3 pips | **250.3 pips** |
| H1 highs / adjacent pairs | 93 / 92 | **93 / 92** |
| Minimum adjacent high gap | 6.7 pips | **6.7 pips** |
| Median adjacent high gap | 184 pips | **184.1 pips** |
| Adjacent high pairs ≤ 4.5 pips | 0 | **0** |

Every recorded number reproduces. The 3m and 6m books therefore differ for one
reason only — **the calendar** — and the 6m book adds exactly one qualifying
double top (July 2025) that the 3m window could not contain.

### 6.6 Cross-check against the liveness audit and the earlier E evidence

| Reading | Value | Why |
|---|---|---|
| Liveness (2025-11-25) | 0 completions / 68 D1 arms | product path, 3 months |
| 3m geometry audit | 0 completions; 0 at EQH of 101,252 | superset + staged funnel |
| **6m E-only product path** | **0 / 0 / 0 / 0 / 0** | 14,161 evaluations, 0 signals |
| **6m superset (from_bar = 0)** | **0 signals of 285,984**; S3 352 → S4 66 → S6 66 → **S7 0** | staged == real |

Nothing here contradicts the audit; it sharpens it. The audit's claim "the
equality gate removes every candidate" is true **for its window**. Over six
months the equality gate admits 352 rows, and the trigger still emits zero
because its first-break condition is unobservable under the 5-bar fractal lag.
Both statements are true and must be quoted together.

**A note on the 160 vs 286 armed POIs.** The 3m E-only book registers 160 POIs
(D1 68 / H4 29 / H1 18 / M15 45); the 6m book registers 286 (D1 96 / H4 47 /
H1 64 / M15 79). Both match their own windows' A/B/C census, so the difference
is window composition, not a scoping change.

### 6.7 F-conflict and other-branch note

None. E is evaluated upstream of every allocation decision and produced no
candidate, so no other branch could have "stolen" an E route, and the E-only book
removes them anyway. The one-shot rule, F's wins and §12 chronological
first-valid are untouched and irrelevant to this null.

---

## 7. Determinism and limits

### 7.1 Determinism

The 6m run was executed **once to completion** (the aborted first attempt wrote
nothing); no same-code repeat was performed, so **no determinism/byte-identity
claim is made for the 6m artifacts**. The 3m profile is an independent execution
on a sub-window and reproduces every recorded count and statistic exactly
(§6.5), which is the evidence available that the result is not an artefact of a
single pass.

### 7.2 Limits (stated, not softened)

- **The E-only book is an upper bound, not the product book.** It answers "can E
  complete when nothing else competes", not "how much E contributes to the live
  mixed book". No 6m mixed-book E count exists.
- **The superset scan is more permissive than production** (`from_bar = 0`, no
  episode window, no one-shot). 0 there implies 0 in production; it does not
  model how many opportunities the menu actually offered (14,161 evaluations
  did).
- **One instrument, one tier map, one year.** 2 adjacent high pairs within
  tolerance in six months is a **description**, not a rate estimate; "0
  completions" is `DARK_IN_WINDOW`, not "impossible forever".
- **The lag probe classifies the qualifying pairs only** (3 unique). It is not a
  population statement about all double tops, and it was run with the
  full-prefix swing series rather than the incremental state.
- **No SL/TP outcome, no expectancy, no PF.** Deliberately excluded.
- **The hints optimisation is value-identity checked, not byte-identity.** §5.
- **POI ids are window-dependent**; comparisons across books are by plan/zone
  geometry, not id.

---

## 8. Verdict

**Pre-registered rule (from the task, restated before the counts are read):**

- **0 completions** → `CLOSE E` as **`DARK_IN_WINDOW` / DEFER (pattern + data)**.
- completions > 0 with routes/fills → `ROUTED_*`, documented.
- `CODE_CHANGED: NO` unless a clear (b)/(c) bug is found.
- **Do not implement an EQH change in this task.**

**Measured E-only 6m: 0 completions · 0 C3 rejects · 0 routes · 0 placements ·
0 fills**, from 14,161 product evaluations and 285,984 superset opportunities.
The first branch applies:

**VERDICT: `DARK_IN_WINDOW` / `DEFER` (pattern + data)** ·
**`CODE_CHANGED: NO`** · **`LOGIC_CHANGED: NO`**.

**Scorecard:** `E → DARK_IN_WINDOW` — wired, admitted on DAY, matrix-eligible,
evaluated on every legal opportunity, and never emitting a signal. E is not
"live" in any sense and must stay outside any "all branches fill" claim.

**Why no code follows from this.**

- Not (b): the RSI series is the production Wilder fold; the qualifying pair
  **does** show `r2 < r1` (56.2015 → 56.0208); the staged funnel reproduces the
  real trigger exactly (0 = 0) on 285,984 opportunities; the product-path tap
  saw 14,161 calls and 0 signals.
- Not (c): E is in `_DAY_TRIGGERS`, the DAY router carries E, the matrix forbids
  no cell, and 96 D1 POIs were armed and swept.
- Not (d): six months of H1 structure does bring adjacent highs within 4.5 pips
  (2 pairs); extending the window further is not a defensible remedy for a
  first-break/lag interaction.
- Not a threshold defect: `EQH_EQL_TOLERANCE = 4.5` is the frozen §2 liquidity
  tolerance reused deliberately by E's own header; moving it is the banned
  action in this task.

**New finding recorded, not fixed (E1 candidate — Architect's call).** E's
"first close beyond the neckline" is measured against every bar after the second
peak, but the second peak is only knowable `N_BAR_HTF = 5` bars later. When the
break falls inside that lag, the earliest evaluation bar already sees an
"earlier break" and the trigger is arithmetically dead — the C1 situation in a
different gate. A dated amendment could (i) start the break search at the bar the
pair becomes knowable, (ii) expire from knowability rather than from the peak, or
(iii) accept a break within a window after knowability. **Each changes what E
trades**, needs its own pre-registered window and measurement, and **none is
implemented here**. `EQH` was not touched, per the ban.

**What would change this verdict:** a window with an adjacent high pair inside
4.5 pips whose neckline break lands at/after `peak2 + 5` (E would then complete,
and the funnel's downstream gates would finally be tested), or an Architect
ruling on E1. Neither exists in this window.

**Frozen in this task:** `EQH_EQL_TOLERANCE`, RSI(14)/Wilder, the 0.5 × ATR
zone band, `TRIGGER_E_EXPIRY`, `N_BAR_HTF/LTF`, `MENU_EXPIRY_BARS`, C3
`in_between`, sessions, the tier table (E stays DAY-only), ONE-STORY, R7, the
TP/SL/age/rank path, and every A/B/C/D/F behaviour.

---

## 9. Governance

- **Deliverables:** this report + `06_RESEARCH/BRANCH_E_STORY_CARD.md` +
  harnesses `06_RESEARCH/scripts/branch_e_closeout_6m.py` and
  `06_RESEARCH/scripts/branch_e_neckline_probe.py`.
- **Artifacts (gitignored):** `06_RESEARCH/results/branch_e_closeout_6m/` —
  `summary.json`, `completions.csv`, `c3_rejects.csv`, `routes.csv`,
  `episodes.csv`, `orders.csv`, `fills.csv` (the five funnel CSVs are empty by
  construction), `e_gate_funnel.csv`, `e_near_miss.csv`, `high_pair_gaps.csv`,
  `neckline_probe.json`, `run.log`, the aborted-attempt log, and the `3m/`
  parity subdirectory.
- **Artifact SHA-256 (6m):** episodes `00306053…`, e_gate_funnel `8e829e23…`,
  e_near_miss `0f143f6a…`, high_pair_gaps `1a12ede1…`; the five empty funnel
  CSVs are the empty-file digest `e3b0c442…`.
- **No `04_SRC` change.** `git diff -- 04_SRC` is empty; `locked_constants.py`,
  the tier table, the E trigger and the RSI/ATR utilities are untouched.
- **Suite:** unchanged — 1,564 passed / 7 skipped
  (`cd 04_SRC && PYTHONPATH=. python -m pytest -q`); not re-run here because no
  production file changed.
- `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` carry a
  2026-11-29 E close-out entry.
- **NEXT = Architect accept → close E → D OFF formal note + full-book scorecard
  freeze.** No E implementation is authorised by this report; E1 is a policy
  question the Architect owns.
