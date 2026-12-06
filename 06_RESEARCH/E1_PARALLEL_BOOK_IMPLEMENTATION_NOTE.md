# E1 — E-OWNED PARALLEL BOOK: IMPLEMENTATION NOTE (RESEARCH ONLY)

**Date:** 2026-12-06
**Authority:** Lead Architect — *E1 IMPLEMENT — RESEARCH-ONLY PARALLEL BOOK*
(after `E_HYBRID_DESIGN.md` §5.2 option E1, committed `7be85e0`).
**Baseline:** design `7be85e0`; code `6aced4e` (O3 + R7-O1).
**Status:** IMPLEMENTED + MEASURED on W1 (dual run). Awaiting Architect accept/commit.
**`LOGIC_CHANGED: YES` — only for a tag-owned parallel research book.** The
product path is unchanged: `PRODUCT_MENU_TIERS`, `_DAY_TRIGGERS`, `_TIER_ADF`,
C3, session, O3, R7-O1, `MENU_EXPIRY_BARS` and `locked_constants.py` are
untouched (`PRODUCT_DEFAULT_E: NO`).

No PF, expectancy, win-rate, R-multiple or edge statement is made anywhere in
this note. Success here is **mechanism (M1–M7)**, never performance.

---

## 1. What was built

Three new files, no existing file edited:

| File | Role |
|---|---|
| `04_SRC/smc/orchestration/research_books.py` | Additive, research-only. `tag_owned_tiers` / `e_research_tiers` (instance injection), `HybridBookAudit` + `HybridCompletion` (M3 anchor ledger, fail-loud), `assert_funnel_closes` / `first_zero_stage` (M2 / M5 vocabulary). Not imported by `live/`, `paper/`, the adapters or the frozen tier table. |
| `06_RESEARCH/scripts/e1_parallel_book.py` | The W1 harness: frozen product composition (`MultiTFProductRuntime` → `ProductMenuEngine` → `PipelineAdapter` → `BacktestRunner`), E-only DAY tier built by `ProductMenuEngine(tiers=e_research_tiers())`, read-only taps for the funnel, M3 assertion before any artefact is written. |
| `06_RESEARCH/scripts/e1_compare_runs.py` | The dual-run determinism comparator (M1): funnel, counts, anchor verdicts, M7 block and every artefact SHA-256. |
| `04_SRC/tests/test_e1_parallel_book.py` | 19 tests: tier injection (incl. no-widening and no-leak), anchor audit (incl. fail-closed), funnel arithmetic, two clocks, R7-O1 parity for an E-stamped plan. |

**Why injection and not a tier edit.** `ProductMenuEngine(tiers=...)` is the
sub-bot doctrine's tag-owned book (`SUB_BOT_OPERATING_MODEL.md` §2): it changes
*who competes*, never *what a completion means*. The product default keeps
`_DAY_TRIGGERS = tuple(TriggerType)`; the harness asserts
`product_default_unchanged()` after wiring and fails loud otherwise.

---

## 2. Hybrid preconditions as coded (H1–H10)

| Rule | Where it lives now | Measured/asserted by |
|---|---|---|
| **H1** POI-first, E-second | Episode only opens from `register_armed` + R2 `_is_zone_sweep`; E is evaluated only inside `_route_for` of an armed episode | funnel: `detections` = DAY episodes opened; a completion with no episode is structurally impossible |
| **H2** No pre-anchor attachment | `from_bar` = first H1 close at/after the sweep; trigger rejects `peak2 < from_bar` and `bar < knowable_at` | `HybridBookAudit.assert_no_pre_anchor()` (M3), fail-loud before artefacts |
| **H3** E expiry stays its own | `TRIGGER_E_EXPIRY = 15` from `completion_index` (`window_bars_for`) | test: 15 vs `MENU_EXPIRY_BARS = 20` |
| **H4** C3 unchanged | `candidate_from_route(completion_price=…)` at `_candidate` | C3 rejects exported per completion |
| **H5/H6** pattern + geometry | untouched trigger code (EQH 4.5, RSI 14, 0.5×ATR, neckline LIMIT, `structural_sl`) | `locked_constants` diff empty; no trigger edit |
| **H7** admission unchanged | E still DAY-only; H4/H1/M15 narrowed to **empty** (they never admitted E) | `E_TIER_TABLE` in `summary.json`; tests |
| **H8** stateless | `evaluate()` untouched; the audit is outside the trigger | import diff: no store added to the trigger |
| **H9** one funnel vocabulary | `FUNNEL_STAGES` + `FUNNEL_IDENTITIES` in `research_books` | `assert_funnel_closes` (M2) |
| **H10** claim wording | book-scoped engineering status only | this note |

---

## 3. Two clocks, never merged (O3 + E expiry)

* **Episode clock (O3):** `MENU_EXPIRY_BARS = 20` **detection bars** from the
  sweep; `window_end_ts` is the CLOSED D1 bar's close, never a projection. The
  harness re-derives every winner's deadline from `window_end_bar_index` and
  the ingested D1 series and fails loud on any mismatch
  (`M7.deadlines_checked`, `M7.estimated_deadlines = 0`).
* **E clock:** 15 bars from `completion_index` (`TRIGGER_E_EXPIRY`, §24).
  It is not re-anchored to the sweep and is not substituted for the window
  index.
* A completion that satisfies one and not the other dies, and the death is
  recorded with the clock that killed it (episode `EXPIRED` vs E expiry).

---

## 4. Funnel vocabulary (book-scoped, never aggregated)

```
detections  = DAY episodes opened by an R2 sweep of an armed D1 POI
eligible    = E trigger evaluations inside those episodes (bar-level)
completions = post-anchor E completions (M3-asserted)
routes      = menu winners bridged to candidate plans
places      = orders placed by the shared risk/R7/R7-O1 seam
fills       = positions opened
```

Arithmetic (all four identities are asserted, not described):

```
completions = c3_rejects + routes + completion_surplus
routes      = one_story_drops + not_submitted + submitted
submitted   = placed + terminal_blocks + submitted_no_verdict
placed      = fills + unfilled
```

`completion_surplus` is the completions that never became a route candidate
because their episode had already been consumed one-shot — a valid, recorded
outcome, named rather than hidden.

---

## 5. What is explicitly NOT changed

* `PRODUCT_MENU_TIERS` / `_DAY_TRIGGERS` / `_TIER_ADF` — no global edit, no
  mixed-book enable, no E on H4/H1/M15.
* No `MENU_EXPIRY_BARS`, session, C3, O3, R7 or R7-O1 change; `plan_stop_valid`
  and `SKIP_PLACE_THROUGH_STOP` are read as the shared place rule (the note's
  test proves an E-stamped plan is refused through its own stop and retired).
* No new `locked_constants` number; `research_books.py` imports no constant it
  does not already exist in the tree (`locked_constants.py` diff: empty).
* No volume invented for D, no B/C rescue, no B5, no C3 re-opening, no
  threshold search, no D7/D8 pre-emption, no F control, no M-PORTFOLIO.

---

## 6. W1 measurement (frozen 6m, dual run)

Window: exec **2025-06-01 → 2025-11-30 UTC**, warm-up 2025-05-01, M5,
12 h detection batches. Pre-registered; unchanged from every E artefact.

### 6.1 Harness posture (both runs identical)

| Field | Value |
|---|---|
| Execution bars | **35,725** M5 |
| Detection batches | **249** (12 h cadence) |
| Batch / menu errors | **0 / 0** |
| Armed POIs (distinct) | **286** |
| Episodes opened | **652** total — **41 DAY** (29 expired, 12 still active at the window edge), plus H4 71 / H1 146 / M15 394 that can never complete because those tiers admit no trigger |
| E trigger evaluations | **14,161** — identical to the recorded `branch_e_closeout_6m` run, which is the parity check |
| `SERIES_HINTS` verification | 423,312 router calls, 16,932 swing checks, 0 mismatches (fail-loud) |
| Window / warm-up | 2025-06-01 → 2025-11-30 UTC / 2025-05-01 |

### 6.2 Funnel (book-scoped, run1 == run2)

| Stage | Count |
|---|---|
| detections (DAY episodes opened) | **41** |
| eligible (E evaluations inside them) | **14,161** |
| completions (post-anchor) | **0** |
| routes | **0** |
| places | **0** |
| fills | **0** |

**`E_ROUTES_PLACES_FILLS: 0/0/0`.** First zero = `completions`.

Arithmetic (asserted, `FUNNEL_COUNTS`):
`0 = 0 C3 + 0 routes + 0 surplus`; `0 = 0 ONE-STORY + 0 not-submitted + 0
submitted`; `0 = 0 placed + 0 terminal blocks + 0 no-verdict`; `0 = 0 fills +
0 unfilled`.

### 6.3 First-zero gate — named, with a measurement (M5)

The book's zero is **not** a trigger-geometry zero in the naive sense. The
frozen gate-attribution superset (`branch_e_closeout_6m.py` with
`BRANCH_E_SUPERSET=1`, same W1, same trigger, `from_bar = 0` so the anchor is
released) measured, over **285,984 bar × POI checks / 2,979 H1 bars**:

| Stage | Pass |
|---|---|
| S0/S1 two highs known | 285,984 |
| S2 second high >= first | 111,056 |
| **S3 EQH 4.5-pip equality** | **352** |
| S4 second peak at the POI zone | 66 |
| S5 post-arm (released here) | 66 |
| S6 RSI divergence | 66 |
| **S7 neckline body-close, knowable window** | **3** |

So **geometry and RSI allow 3 completions in W1 when the sweep anchor is
removed, and the anchored product book records 0.** The gate that kills the
book is therefore **episode chronology — the E2-1 anchor** (`peak2 >= from_bar`,
completion inside an opened, one-shot, post-sweep episode), exactly what
`E2_EPISODE_CHRONOLOGY_DESIGN.md` measured as a +192/+192/+238 H1-bar gap.
The dominant *geometric* filter upstream is the §2 EQH 4.5-pip tolerance
(111,056 → 352, i.e. 0.32 % of equal-or-higher second highs are within EQH) —
recorded, not changed.

Honest boundary: the superset is the root-cause method run under the frozen
harness, not a second product book; its 3 completions are not tradable
signals, and none is counted anywhere in the funnel above.

---

## 7. M1–M7 checklist

| # | Criterion | Result | Evidence |
|---|---|---|---|
| **M1** | deterministic dual run | **PASS** | `DUAL_RUN_COMPARISON.json`: identical funnel, counts, episode ledger, M7 block and **all 7 artefact SHA-256**; `DETERMINISTIC: true`, `DIFFERENCES: []` |
| **M2** | funnel arithmetic closes on every seam | **PASS** | `assert_funnel_closes(FUNNEL_COUNTS)` before artefacts; identities printed in §6.2 |
| **M3** | **zero pre-anchor completions** | **PASS (asserted)** | `HybridBookAudit.assert_no_pre_anchor()` runs after the loop, before any artefact; `PRE_ANCHOR_COMPLETIONS: 0` in both runs. With 0 completions the assertion is vacuously true here — the rule is enforced structurally (it would raise on the first breach) and by 6 unit tests |
| **M4** | completions carry `peak1/peak2/knowable_at`, C3 outcome, refusal token | **PASS (schema)** | `completions.csv` columns include `from_bar, peak1_index, peak2_index, knowable_at, completion_index, peak2_minus_from_bar, completion_minus_knowable_at, pre_anchor`; empty because there are 0 completions |
| **M5** | first zero has a named gate with a measurement | **PASS** | §6.3 superset ladder (S3 352 → S7 3 with the anchor released) vs 0 in the anchored book ⇒ gate = episode chronology (E2-1) |
| **M6** | no rule widened | **PASS** | `locked_constants.py` diff empty; no existing `04_SRC` file edited (`git diff` empty); tier table echoed in `summary.json`; `product_default_unchanged()` asserted after wiring |
| **M7** | O3 and R7-O1 behave identically for E | **PASS (guards) / PARTIAL (exercise)** | `estimated_deadlines: 0`; every deadline re-derived from `window_end_bar_index` matches its CLOSED D1 bar close (`deadlines_checked` = winners, 0 here); two clocks 20 vs 15. `through_stop_refusals: 0` because **no plan reached the seam** (0 routes) — the parity itself is pinned by the runner test with an E-stamped plan, not by this window |

**Kill conditions:** none triggered — no pre-anchor completion, no edited
constant, no through-stop placement, deterministic dual run.

---

## 8. Honesty statement (empty book)

**W1 produced 0 post-sweep completions.** Per the design lock (§6.2) this is
**"no material in window"**, not "E fails" and not a licence to widen
anything: the 6m contains no E pattern that is both geometrically valid and
post-anchor. The measurement is nonetheless complete and useful:

* the mechanism (armed POI → sweep → anchored H1 consultation → C3 → route →
  place) is wired, deterministic and asserted end to end;
* the book is *not* starved by competition — it is the only competitor, and it
  still records 0, so the zero is E's own chronology, not F's one-shot win;
* the gate is named and measured (§6.3), so a future W2 (pre-registered
  reachability span) or a live window tests a known hypothesis rather than
  re-discovering the same zero.

No fill target was ever part of success. `0/0/0` with a named gate is a
recorded outcome; `0/0/0` with no gate would have been a defect.

---

## 9. Non-goals honoured + next step

* No product enable: `PRODUCT_DEFAULT_E: NO`, asserted in every run.
* No threshold, tier, C3, session, O3 or R7 edit; no new constant.
* No edge/PF/expectancy claim; no book summation; no mixed-book share.
* A/B/C control books were **not touched** — no existing `04_SRC` file was
  modified (`git diff` empty), so their funnels are bit-identical by
  construction and no control run was needed (`A_B_C_CONTROLS: N/A`).
* **NEXT:** Architect accept E1 + commit, or rollback. Nothing here promotes E
  to the product book; E2 (gated enable) still needs E1 PASS + D7 + D8 +
  explicit authorisation.

---

## 10. Status block

```
E1_IMPL_STATUS: PASS
DATE: 2026-12-06
LOGIC_CHANGED: YES (research-only parallel book; product path unchanged)
CODE_CHANGED:
  04_SRC/smc/orchestration/research_books.py        (new, not imported by product)
  06_RESEARCH/scripts/e1_parallel_book.py          (new harness)
  06_RESEARCH/scripts/e1_compare_runs.py           (new comparator)
  04_SRC/tests/test_e1_parallel_book.py            (new, 19 tests)
EXISTING_SRC_EDITED: NONE (git diff empty; locked_constants.py diff empty)
E_ROUTES_PLACES_FILLS: 0/0/0
FIRST_ZERO_GATE: completions — episode chronology (E2-1 anchor), measured via
                 the anchor-released superset (S7: 3 vs book: 0)
PRE_ANCHOR_COMPLETIONS: 0 (asserted, fail-loud)
A_B_C_CONTROLS: N/A (no shared code changed -> funnels bit-identical by construction)
SUITE: 1613 passed / 7 skipped
PRODUCT_DEFAULT_E: NO (asserted at runtime in both runs)
DUAL_RUN: deterministic (funnel + 7 artifact sha256 identical)
WINDOWS_RUN: W1 only (2025-06-01 -> 2025-11-30 UTC)
W2: NOT RUN (would need pre-registration)
NEXT_READY: Architect accept + commit OR rollback
```

Artefacts (gitignored): `06_RESEARCH/results/e1_parallel_book/{run1,run2}/`
(`summary.json`, `completions.csv`, `c3_rejects.csv`, `routes.csv`,
`episodes.csv`, `orders.csv`, `fills.csv`, `funnel.csv`),
`DUAL_RUN_COMPARISON.json`, and `gate_superset/` (M5 attribution).
