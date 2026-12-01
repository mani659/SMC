# C ISOLATION BASELINE — POST-F7 TAG-OWNED MEASUREMENT

**Date:** 2026-12-01
**Authority:** Lead Architect — *C ISOLATION BASELINE — POST-F7 TAG-OWNED MEASUREMENT*
**Status:** COMPLETE
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** (harness reused verbatim; no `04_SRC` edit; `locked_constants.py` untouched)
**Doctrine:** `06_RESEARCH/SUB_BOT_OPERATING_MODEL.md` (M-RESEARCH, tag-owned book), rollout step **2** (tag C)
**Harness:** `06_RESEARCH/scripts/branch_c_closeout_6m.py` (unchanged; replay command in §10)
**Artifacts (gitignored):** `06_RESEARCH/results/c_isolation_baseline/{run1,run2}/` + `run1.log`, `run2.log`
**Reference control:** `06_RESEARCH/BRANCH_C_CLOSEOUT_6M_REPORT.md` (same window, **pre-F7**)
**Base:** `main` @ `024ce1c` (A policy matrix v0), F7 live since `312af3f`

No expectancy, PF, win-rate or edge statement is made anywhere in this report. This is an
engineering funnel baseline for the **C sub-bot** (C-owned book only), not a mixed-book share.

---

## 1. Question

With F7 (session soft resubmit) live on `main` and with **C as the only tag admitted** to the book,
what is C's own funnel over the frozen 6m product window —

`armed → completions → C3 → routes → ONE-STORY → claims → accepted/expired → placed → fills`

— do any session blocks remain under F7, what does F7 hold/resubmit do on this book, and where does
C actually die?

The doctrine's rollout (§8) names C as step 2 for a specific reason: it is the **smallest funnel**
in the programme, so it is the test that the A template generalises to a near-empty book.

---

## 2. Window and composition (declared before any count was read)

| Field | Value |
|---|---|
| Profile | `6m` (frozen product calendar — identical to the A isolation baseline) |
| M1 load / warm-up | 2025-05-01 00:00 UTC |
| Exec bounds | 2025-06-01 00:00 → 2025-11-30 23:59 UTC (M5; end-exclusive 2025-12-01) |
| Exec TF | M5 |
| Loop start | **2025-06-01 22:00 UTC** (1 June is a Sunday; first bar at/after the bound, no synthetic bar) |
| Detection TFs | D1, H4, H1, M15 (frozen `PRODUCT_MENU_TIERS`) |
| Detection batches | every 48th M15 close — **249** instants |
| Engine bars / batches / errors | **35,725 / 249 / 0** (`BATCH_ERRORS = 0`, `MENU_ERRORS = 0`) |
| Admission filter | `ProductMenuEngine(symbol="XAUUSD", tiers=C_TIERS)` — instance-scoped tier injection, each tier narrowed to the triggers it **already** admits that are C |
| Execution stack | `PipelineAdapter` + `BacktestRunner` (frozen FR-4: sessions ASIA/LONDON/NEW_YORK, `news_events=[]`, `spread_price=0.0`, default `CostConfig`, `equity=10_000`, `risk_fraction=0.01`) |
| F7 state | **ON** — `BacktestRunner.supports_candidate_outcomes = True` (`04_SRC/smc/backtest/runner.py:239`) |
| Harness perf aid | `BRANCH_C_HINTS=1` (`SeriesState` hints through the documented `evaluate_at(..., hints=)` contract), fail-loud |

### 2.1 The exact C admission filter (as measured, asserted at import)

| Tier | Frozen admission | C-scoped tuple in this book | Effect |
|---|---|---|---|
| DAY (D1 → H1) | `_DAY_TRIGGERS = tuple(TriggerType)` — includes C | **`("C",)`** | C evaluated exactly as in production |
| H4 (H4 → M5/M15) | `_TIER_ADF = (A, D, F)` — excludes C | **`()`** | nothing evaluated (as in production) |
| H1 (H1 → M5/M1) | `_TIER_ADF` — excludes C | **`()`** | nothing evaluated |
| M15 (M15 → M1) | `_TIER_ADF` — excludes C | **`()`** | nothing evaluated |

Asserted at import: `C_TIERS[0].trigger_types == (C,)` and every other tier empty, so a silent drift
raises before any measurement. **No tier injection** — C is not added to H4/H1/M15 (that is design
option C2 in `BRANCH_C_DESIGN_LOCK.md` §2, not chosen). Detection TFs, confirmation TFs,
`MENU_EXPIRY_BARS = 20`, sweep/arm/§5 rules and C3 are all the frozen ones.

**Scope honesty (doctrine §5.1).** C-only is not a neutral filter: with B and F removed, no other
tag can consume a D1 POI's one-shot episode before C completes. These counts are C's **own
capability** and an upper bound on its mixed-book contribution — never a share of it.

---

## 3. Determinism (dual run)

Two independent full passes were executed concurrently on the same tree and data.

| Check | Result |
|---|---|
| Normalised `summary.json` equality (excl. `ELAPSED_SECONDS`, `SECTION_*`, `OUT`) | **identical** |
| `ARTIFACT_SHA256` (all six artefacts, recomputed independently) | **identical** |
| `completions.csv` | `5cf45e8d1b0cb960e5b0c56f60a201448b32e49731d24d95ec88e5e830fd4253` |
| `c3_rejects.csv` | `665d5d2d5fea3c4b81a62518b81af8725d0523c137d6e9ec38ee2c598fe7dd41` |
| `routes.csv` | `d2070e1e051ebefaebeb402a1062d68389b84c415a0f8a34c18a0476ed5455e1` |
| `episodes.csv` | `e93ce4026cf6585181fdb9c36eb8317b39fa8b96820c0eb7e6cf1a03ccd270be` |
| `orders.csv` | `b7cf364977a0e2c7e7b065d5d19f126068fe817eadfe7e2da51cdd18a9789da7` |
| `fills.csv` | `2f0ea9756d906cf991d208c7550a68a2a2c09f12eb4c3ce5eab691af086e7c6a` |
| Wall clock | 30.1 min / 30.1 min (two concurrent processes, 8 cores) |
| Hint verification | 16,929 router checks + 949 `_swings_for` checks, **0 mismatches** |

Determinism holds at the artefact level, not merely at the counter level. Wall clock rose from the
pre-F7 single run's 18.0 min to 30.1 min because the two passes shared the machine; that is CPU
contention, not a code or composition change.

---

## 4. Funnel (C-owned book, F7 on)

| Stage | Count | Note |
|---|---:|---|
| Armed POIs | **286** | D1 96 · H4 47 · H1 64 · M15 79 |
| Episodes opened | **652** | DAY 41 · H1 146 · H4 71 · M15 394 |
| C completions (non-`None`) | **2** | 2 distinct POIs, both on the **same bar** |
| — C3 `not_in_between` rejects | **1** | `poi-013346`, close 45.456 outside the body |
| **C routes** (menu winners) | **1** | DAY / D1→H1 only |
| — ONE-STORY intake drops | **0** | no duplicate plan in this book |
| Menu claims (submitted to the adapter) | **1** | `menu_submitted` |
| — accepted | **1** | `menu_accepted` (F7 counter path now live) |
| — window closed unplaced | **0** | `menu_expired_unplaced` |
| **Placed** | **1** | ticket 1, 0.10 lots LIMIT |
| **Fills** | **1** | filled on the confirmation bar |
| Session blocks | **0** | the only route confirms in-session (London) |
| F7 resubmits (`menu_resubmitted`) | **0** | no off-session confirmation existed |
| F7 soft-hold retries (`menu_retry_blocked`) | **0** | — |
| Hard-block evictions (`menu_dropped_hard_block`) | **0** | — |
| Other runner blocks | **0** | `other_blocks = {}` |

**Arithmetic closes on every seam:**
`2 completions = 1 C3 + 1 route` · `1 route = 0 ONE-STORY + 1 claim` ·
`1 claim = 1 accepted + 0 expired` · `1 accepted = 1 placed = 1 fill + 0 unfilled`.

**Episode ledger:** 652 opened = 633 expired + 1 won + 18 still ACTIVE. Only the **DAY** tier can
produce a C decision; its 41 episodes are 29 expired / 11 active / **1 won**. The 611 H4/H1/M15
episodes are not C deaths — those tiers admit no C trigger in this book and are reported per tier so
their expiries are never read as C's.

**Arming-book note (accounting precision, unchanged from the close-out).** `ARMED.total` (286) counts
`register_armed → True`; `MENU_COUNTERS.armed_pois` (282) is the armed map at window end. The
difference of 4 is the two writers that pop the map: **1** C win + **3** F6 `prune_terminal`
retirements issued by the adapter.

---

## 5. Pre-F7 vs post-F7 (same window, same C-only book)

| Stage | Pre-F7 close-out | Post-F7 (this run) | Δ |
|---|---:|---:|---:|
| Armed / completions / C3 / routes | 286 / 2 / 1 / 1 | 286 / 2 / 1 / **1** | 0 |
| ONE-STORY drops | 0 | 0 | 0 |
| Menu claims (`menu_submitted`) | 1 | 1 | 0 |
| `menu_accepted` | 0 (counter path absent) | **1** | +1 (instrumentation) |
| Session blocks | 0 | 0 | 0 |
| `menu_resubmitted` / `menu_expired_unplaced` | 0 / 0 | 0 / 0 | 0 |
| Placed | 1 | **1** | 0 |
| Fills | 1 | **1** | 0 |
| Unfilled placements | 0 | 0 | 0 |
| Episode ledger (652; DAY 41) | identical | identical | 0 |

**F7 is inert on this book, and that is a measurement, not an assumption.** C's only route confirms
at **09:00 UTC (London)**, i.e. inside the allowed session, so no soft hold, no resubmission and no
window-bound expiry is possible. The one visible difference is instrumentation: pre-F7 the adapter
had no accepted/expired accounting on this path (`menu_accepted = 0` was a missing counter, not a
rejected candidate); the post-F7 run reports `menu_accepted = 1`, which is the settlement the
`menu_submitted = 1` claim always had.

Consequence for the A erratum (baseline Q1): this run neither confirms nor contradicts the F7
rescue rate. C had **zero** pre-F7 session blocks to rescue, so it adds no evidence either way —
unlike A, whose 6 blocks gave the 3/6 product-path figure.

### 5.1 Instrumentation limitation carried over (harness is pre-F7)

`routes.csv` `t_submit_utc` / `session_at_submit` are written by the harness's
`queue_menu_candidate` tap — the **queue** instant, not the F7 submission instant. It happens to
coincide here (in-session confirmation), and no claim in this report uses those columns as a
submission clock. Adding the F7 submission instant to the tap remains a harness improvement, not
authorised in this task.

---

## 6. Results detail

### 6.1 Both completions are one diagonal on one bar

| Fact | Value |
|---|---|
| Completion bar | **2025-11-25 09:00 UTC** (H1 bar 3,401) |
| POIs | `poi-015013` (C3 **PASS**) · `poi-013346` (C3 **REJECT**) |
| Terminal index / `known_at` | 3,395 / 3,400 |
| Terminal age at completion | **6** (legal 5–8 under C1) |
| Bars after anchor | **1** (second legal bar of the window) |
| Direction | **SHORT** (up-diagonal throw-over into D1 supply) |
| Entry / stop | **4121.839778 / 4155.585** |
| Completion close | **4115.709** |
| ATR at completion | 16.430 |
| Session | **London** |
| `converging` | True (both) |
| Throw past boundary | True (both) |
| Terminal inside zone band | True (both) |

**Rate, honestly:** **2 completions from 41 DAY episodes (4.9 %)** over six months, and both come
from **one** diagonal. Trigger C's reclaim event is rare on XAUUSD D1→H1 — a scarcity fact about the
pattern, unchanged from the pre-F7 close-out.

### 6.2 C3: one inside, one outside (not marginal)

| POI | Zone body | Close | Close vs body | ATR | C3 |
|---|---|---|---:|---:|---|
| `poi-015013` | 4019.405 – 4158.685 | 4115.709 | **−96.304** (inside) | −5.86 | **PASS** |
| `poi-013346` | 4161.165 – 4218.505 | 4115.709 | **+45.456** below (2.77 ATR) | 2.77 | **REJECT** |

The reject is the same completion close, 45.456 price units (2.77 ATR) outside the body — price had
already gone, not a boundary case. C3 behaves exactly as the frozen contract requires.

### 6.3 The one route, its placement and its fill

| Stage | Instant (UTC) | Detail |
|---|---|---|
| Sweep that opened the episode | 2025-11-14 00:00 | `armed_DAY_sweep@169`; armed stamp 2025-11-14 19:15 |
| Completion / confirm | 2025-11-25 09:00 | H1 completion bar closes; bar 3401 / M5 bar 40804 |
| Submit | 2025-11-25 09:00 | `menu_submitted = 1`, `menu_accepted = 1`, session **london** |
| Placed | 2025-11-25 **08:55** (deciding M5 bar stamp) | LIMIT, ticket 1, **0.10 lots** |
| Filled | 2025-11-25 09:00 | entry 4121.839778, SL 4155.585, TP 4056.119801 |
| Rest | 48 bars | LIMIT rested 48 M5 bars before the touch (same as pre-F7) |

ONE-STORY had nothing to collapse: the C3 pass is a **single** POI, not a nested twin cluster
(`stories_claimed = 1`, `stories_pruned = 1`, `duplicate_story_* = 0`).

---

## 7. Where C dies (the only engineering conclusion)

| Death | Count | Share | Class |
|---|---:|---:|---|
| DAY episodes with **no C completion at all** (29 expired + 10 still open at window end) | **39 / 41** | **95.1 %** | pre-plan: trigger frequency (C's pattern is rare) |
| C3 `not_in_between` reject | **1 / 2** completions | 50.0 % | geometry (close already outside the body) |
| ONE-STORY duplicate | 0 / 1 route | 0 % | — |
| Session block | 0 / 1 claim | 0 % | — |
| Window closed unplaced | 0 / 1 claim | 0 % | — |
| Resting unfilled | 0 / 1 placement | 0 % | — |

**The binding constraint for C is pre-plan and it is structural.** 39 of 41 DAY episodes produce no
C confirmation at all (29 expire unplaced, 10 are still open at the window end); the two that do
confirm arrive on the same diagonal and the same bar, and one of them is already 2.77 ATR outside
its zone body. Everything downstream of the plan (C3 survivor →
route → submit → place → fill) is **4/4 clean** — C places and fills 100 % of what survives C3 in
this window. There is no downstream defect to fix and nothing to widen: the zero-ish funnel is C's
own measured shape.

This is the doctrine's D3 requirement met with a measurement rather than an inference: the first
zero is `completions / armed DAY episodes`, not any later gate.

---

## 8. Policy surface for C sub-bot research

### 8.1 Frozen (must not be tuned by a C sub-bot task)

`MENU_EXPIRY_BARS = 20` anchored at `episode.sweep_index` and its `window_end_ts` bound · the frozen
tier table (C admitted on DAY only; H4/H1/M15 exclude it) · one-shot first-valid-wins · C3
close-inside-body · C1 §24 clock (`terminal_age ∈ 5–8`, `known_at` anchored) · EQH 4.5 pips ·
RSI(14)/Wilder · zone band 0.5×ATR · §2 session hours (incl. the 20:00–24:00 UTC gap) ·
`RiskEngine` gate order · ONE-STORY 6-clause plan identity · `locked_constants.py`.

### 8.2 Policy variables (legitimate matrix axes, each needing its own pre-registered measurement)

| Axis | Current value | Why it is policy, not truth |
|---|---|---|
| Book admission set | C only (DAY tier) | The isolation variable itself |
| Tier admission map (C on H4/H1/M15) | **not admitted** | Making C mid-tier is `BRANCH_C_DESIGN_LOCK.md` option **C2**, a tier-map change and its own design lock — never part of a baseline |
| Session allow-list | ASIA + LONDON + NEW_YORK | Operational overlay (§2 S2); a different list is a different product |
| F7 soft-hold scope | session only | Measured inert for C; widening "soft" changes risk composition |
| Risk budget per book | 1 % of 10,000 equity | Doctrine §10 Q1 — must be divided once several books run |
| Cross-book duplicate policy | record-only (research) | Becomes suppression only under M-PORTFOLIO |

### 8.3 Scorecard (doctrine D6)

`FULL_BOOK_ENGINEERING_SCORECARD.md` is **FROZEN** and its C row already reads
`ROUTED_WITH_FILLS (C-owned 6m); mixed starved` with the pre-F7 close-out as evidence. This
post-F7 run **confirms that row unchanged** (same 2 / 1 / 1 / 1 funnel), so no scorecard edit was
made — the row's label and scope remain correct. Whether the evidence pointer should also cite this
report is left to the Architect rather than changing a frozen document unasked.

---

## 9. Non-goals / bans honoured

- No PF, expectancy, win-rate or edge claim; no "should ship" verdict.
- No threshold, tier, trigger, C3, EQH, RSI, expiry, session or risk edit; `locked_constants.py`
  diff empty; `04_SRC` untouched.
- No mixed book, no A/B/E/F policy change; no cross-tag claim sharing.
- No sub-bot multi-process implementation; this is the C-owned baseline only.
- No harness change: `branch_c_closeout_6m.py` was run **verbatim**, so this run is directly
  comparable with the pre-F7 close-out.

---

## 10. Replay

```bash
cd "D:/Gold Scripts/MQL5/SMC"
# run 1
BRANCH_C_PROFILE=6m BRANCH_C_HINTS=1 \
BRANCH_C_OUT=06_RESEARCH/results/c_isolation_baseline/run1 \
python 06_RESEARCH/scripts/branch_c_closeout_6m.py
# run 2 (determinism check; run concurrently)
BRANCH_C_PROFILE=6m BRANCH_C_HINTS=1 \
BRANCH_C_OUT=06_RESEARCH/results/c_isolation_baseline/run2 \
python 06_RESEARCH/scripts/branch_c_closeout_6m.py
```

Script: `06_RESEARCH/scripts/branch_c_closeout_6m.py` (unchanged). Outputs per run: `summary.json`,
`completions.csv`, `c3_rejects.csv`, `routes.csv`, `episodes.csv`, `orders.csv`, `fills.csv`.
Logs: `06_RESEARCH/results/c_isolation_baseline/run1.log`, `run2.log`.

---

## 11. Open questions for the Architect

| ID | Question |
|---|---|
| **Q1** | **F7 evidence gap for C:** C had no off-session confirmation, so this baseline contributes nothing to the 3/6-vs-6/6 erratum. Confirm the erratum stays adjudicated on A alone. |
| **Q2** | **C2 as a design lock?** The structural constraint is pre-plan scarcity on the DAY tier (39/41 episodes). If the programme wants a mid-tier C measurement, `BRANCH_C_DESIGN_LOCK.md` option C2 must be design-locked first — this baseline does not authorise it, and no value search is proposed. |
| **Q3** | **Scorecard evidence pointer:** leave `FULL_BOOK_ENGINEERING_SCORECARD.md` (FROZEN) untouched, or add this report to the C row's evidence chain in a docs-only governance edit? |
| **Q4** | **C policy matrix next:** with the funnel this small, is a C matrix useful now, or does it wait until a mid-tier question (Q2) is ruled? |

---

## 12. Status block

```
C_ISOLATION_STATUS: PASS       (harness clean, deterministic, funnel closed on every seam)
LOGIC_CHANGED: NO
CODE_CHANGED: NO
WINDOW: 2025-06-01 -> 2025-11-30 (M5), 35,725 bars, 249 batches, 0 errors
BOOK: C only, DAY tier (D1->H1); H4/H1/M15 admit no C (no injection)
ROUTES: 1    PLACES: 1    FILLS: 1
COMPLETIONS: 2 (both one diagonal, 2025-11-25 09:00 UTC)  C3: 1 pass / 1 reject
SESSION_BLOCKS: 0    F7: inert on this book (menu_accepted=1, resubmitted=0, expired=0)
DETERMINISM: dual run identical (normalised summary equal; all six artefact SHA-256 equal)
PRE-F7 COMPARISON: funnel identical (2/1/1/1); only menu_accepted counter path changed
FIRST ZERO: 39 of 41 DAY episodes produce no C completion (95.1%): 29 expired, 10 open at window end
NEXT_READY: C policy matrix v0 OR A-P2 design lock OR B isolation
```
