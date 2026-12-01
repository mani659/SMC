# B ISOLATION BASELINE — POST-F7 TAG-OWNED MEASUREMENT

**Date:** 2026-12-01
**Authority:** Lead Architect — *B ISOLATION BASELINE — POST-F7 TAG-OWNED MEASUREMENT*
**Status:** COMPLETE
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** (harness reused verbatim; no `04_SRC` edit; `locked_constants.py` untouched)
**Doctrine:** `06_RESEARCH/SUB_BOT_OPERATING_MODEL.md` (M-RESEARCH, tag-owned book), rollout step **3** (tag B)
**Harness:** `06_RESEARCH/scripts/branch_b_closeout_6m.py` (unchanged; replay command in §11)
**Artifacts (gitignored):** `06_RESEARCH/results/b_isolation_baseline/{run1,run2}/` + `run1.log`, `run2.log`
**Reference control:** `06_RESEARCH/BRANCH_B_CLOSEOUT_6M_REPORT.md` (same window, **pre-F7**)
**Base:** `main` @ `298cc44` (C isolation baseline), F7 live since `312af3f`

No expectancy, PF, win-rate or edge statement is made anywhere in this report. This is an
engineering funnel baseline for the **B sub-bot** (B-owned book only), not a mixed-book share.

> **B4 disclosure (required).** The B4 wording review ("defer product B; correct the claim") may
> still be **PENDING Architect**. This run measures **current product B** — the frozen DAY-only
> admission and the frozen C3 gate — over the frozen window. It does **not** resolve B4, does not
> adopt or reject B4/B5, and changes no B definition. `B4_CLAIMED_RESOLVED: NO`.

---

## 1. Question

With F7 (session soft resubmit) live on `main` and with **B as the only tag admitted** to the book,
what is B's own funnel over the frozen 6m product window —

`armed → completions → C3 → routes → ONE-STORY → claims → accepted/expired → placed → fills`

— are there any session blocks or F7 hold/resubmit events on this book, and which stage is B's
first zero?

---

## 2. Window and composition (declared before any count was read)

| Field | Value |
|---|---|
| Profile | `6m` (frozen product calendar — identical to the A and C isolation baselines) |
| M1 load / warm-up | 2025-05-01 00:00 UTC |
| Exec bounds | 2025-06-01 00:00 → 2025-11-30 23:59 UTC (M5; end-exclusive 2025-12-01) |
| Exec TF | M5 |
| Loop start | **2025-06-01 22:00 UTC** (1 June is a Sunday; first bar at/after the bound, no synthetic bar) |
| Detection TFs | D1, H4, H1, M15 (frozen `PRODUCT_MENU_TIERS`) |
| Detection batches | every 48th M15 close — **249** instants |
| Engine bars / batches / errors | **35,725 / 249 / 0** (`BATCH_ERRORS = 0`, `MENU_ERRORS = 0`) |
| Admission filter | `ProductMenuEngine(symbol="XAUUSD", tiers=B_TIERS)` — instance-scoped tier injection, each tier narrowed to the triggers it **already** admits that are B |
| Execution stack | `PipelineAdapter` + `BacktestRunner` (frozen FR-4: sessions ASIA/LONDON/NEW_YORK, `news_events=[]`, `spread_price=0.0`, default `CostConfig`, `equity=10_000`, `risk_fraction=0.01`) |
| F7 state | **ON** — `BacktestRunner.supports_candidate_outcomes = True` (`04_SRC/smc/backtest/runner.py:239`) |
| Harness perf aid | `BRANCH_B_HINTS=1` (`SeriesState` hints through the documented `evaluate_at(..., hints=)` contract), fail-loud |

### 2.1 The exact B admission filter (as measured, asserted at import)

| Tier | Frozen admission | B-scoped tuple in this book | Effect |
|---|---|---|---|
| DAY (D1 → H1) | `_DAY_TRIGGERS = tuple(TriggerType)` — includes B | **`("B",)`** | B evaluated exactly as in production |
| H4 (H4 → M5/M15) | `_TIER_ADF = (A, D, F)` — excludes B | **`()`** | nothing evaluated (as in production) |
| H1 (H1 → M5/M1) | `_TIER_ADF` — excludes B | **`()`** | nothing evaluated |
| M15 (M15 → M1) | `_TIER_ADF` — excludes B | **`()`** | nothing evaluated |

Asserted at import: `B_TIERS[0].trigger_types == (B,)` and every other tier empty, so a silent drift
raises before any measurement. **No tier injection** — B is not added to H4/H1/M15 (that is the R1
counterfactual in `r1_pure_tag_books.py`, not the product path). Detection TFs, confirmation TFs,
`MENU_EXPIRY_BARS = 20`, sweep/arm/§5 rules, the fib band (`FIB_MIN/MAX`) and C3 are the frozen ones.
**No B definition was changed** — the trigger, its §24 clock and its geometry are exactly as shipped.

**Scope honesty (doctrine §5.1).** B-only is not a neutral filter: with F and A removed, no other
tag can consume a D1 POI's one-shot episode before B completes. These counts are B's **own
capability** and an upper bound on its mixed-book contribution — never a share of it.

---

## 3. Determinism (dual run)

Two independent full passes were executed concurrently on the same tree and data.

| Check | Result |
|---|---|
| Normalised `summary.json` equality (excl. `ELAPSED_SECONDS`, `SECTION_*`, `OUT`) | **identical** |
| `ARTIFACT_SHA256` (all six artefacts, recomputed independently) | **identical** |
| `completions.csv` | `064f0fe811133d7e426f03bd2c967610bcb46c333ac051fce8c3d7d4272f79a8` |
| `c3_rejects.csv` | `75440d0dea163174a47caf6a6f46c564add56b62d729eae49f946011b1536296` |
| `routes.csv` | `1cbd781b6c572a21ef333bc1543265f7f94b9e559d97bec2e5551f9b1521fa0d` |
| `episodes.csv` | `669d2a023f3951e48e73279af2d1789f51962c42692db751a1e4cd8584ca9a01` |
| `orders.csv` | `81f92798621780f57b86c2ed9afc05f08a0558f9370eb8601c5a8b10a9e78943` |
| `fills.csv` | `390aa74f2e3438262dd1f2493797663980f6c930f5d67c815ec7a84f5e22e1e9` |
| Wall clock | 30.0 min / 30.1 min (two concurrent processes, 8 cores) |
| Hint verification | 16,902 router checks + 945 `_swings_for` checks, **0 mismatches** |

Determinism holds at the artefact level, not merely at the counter level. The pre-F7 single pass
took 18.6 min; the increase is CPU contention between the two concurrent passes.

---

## 4. Funnel (B-owned book, F7 on)

| Stage | Count | Note |
|---|---:|---|
| Armed POIs | **286** | D1 96 · H4 47 · H1 64 · M15 79 |
| Episodes opened | **652** | DAY 41 · H1 146 · H4 71 · M15 394 |
| B completions (non-`None`) | **16** | 16 distinct POIs; all D1→H1, all NY, all on **one bar** |
| — C3 `not_in_between` rejects | **13** | completion close outside the POI body |
| **B routes** (menu winners) | **3** | DAY / D1→H1; three nested POIs of one zone |
| — ONE-STORY intake drops | **2** | duplicate plan already live (owner `poi-012560`) |
| Menu claims (submitted to the adapter) | **1** | `menu_submitted` |
| — accepted | **1** | `menu_accepted` (F7 counter path now live) |
| — window closed unplaced | **0** | `menu_expired_unplaced` |
| **Placed** | **1** | ticket 1, 0.10 lots LIMIT |
| **Fills** | **1** | filled on the confirmation bar |
| Session blocks | **0** | all three routes confirm in-session (NY 19:00) |
| F7 resubmits (`menu_resubmitted`) | **0** | no off-session confirmation existed |
| F7 soft-hold retries (`menu_retry_blocked`) | **0** | — |
| Hard-block evictions (`menu_dropped_hard_block`) | **0** | — |
| Other runner blocks | **0** | `other_blocks = {}` |

**Arithmetic closes on every seam:**
`16 completions = 13 C3 + 3 routes` · `3 routes = 2 ONE-STORY + 1 claim` ·
`1 claim = 1 accepted + 0 expired` · `1 accepted = 1 placed = 1 fill + 0 unfilled`.

**Episode ledger:** 652 opened = 633 expired + 3 won + 16 still ACTIVE. Only the **DAY** tier can
produce a B decision: **41 episodes = 3 won / 29 expired / 9 active**. All three wins are the same
B signal on three nested POIs. The 611 H4/H1/M15 episodes are not B deaths — those tiers admit no B
trigger in this book.

**Arming-book note (accounting precision, unchanged from the close-out).** `ARMED.total` (286) counts
`register_armed → True`; `MENU_COUNTERS.armed_pois` (280) is the armed map at window end. The
difference of 6 is **3 `_win` pops + 3 adapter F6 `prune_terminal` retirements** (the F6 sweep
includes the two ONE-STORY losers, which leave the map through the adapter, not through `retire`).
It is not "3 wins + 3 retired at intake".

---

## 5. Pre-F7 vs post-F7 (same window, same B-only book)

| Stage | Pre-F7 close-out | Post-F7 (this run) | Δ |
|---|---:|---:|---:|
| Armed / completions / C3 / routes | 286 / 16 / 13 / 3 | 286 / 16 / 13 / **3** | 0 |
| ONE-STORY drops | 2 | 2 | 0 |
| Menu claims (`menu_submitted`) | 1 | 1 | 0 |
| `menu_accepted` | 0 (counter path absent) | **1** | +1 (instrumentation) |
| Session blocks | 0 | 0 | 0 |
| `menu_resubmitted` / `menu_expired_unplaced` | 0 / 0 | 0 / 0 | 0 |
| Placed | 1 | **1** | 0 |
| Fills | 1 | **1** | 0 |
| Unfilled placements | 0 | 0 | 0 |
| Episode ledger (652; DAY 41 = 3/29/9) | identical | identical | 0 |

**F7 is inert on this book, and that is a measurement.** B's three routes all confirm at
**19:00 UTC (New York)**, inside the allowed session, so no soft hold, no resubmission and no
window-bound expiry is possible. The only visible difference from the pre-F7 close-out is
instrumentation: pre-F7 the adapter had no accepted/expired accounting on this path
(`menu_accepted = 0` was a missing counter, not a rejected candidate); the post-F7 run reports
`menu_accepted = 1`, the settlement the single `menu_submitted` claim always had.

Consequence for the A erratum (baseline Q1): B contributes **no evidence** to the 3/6-vs-6/6 question
— it had no pre-F7 session blocks to rescue.

### 5.1 Instrumentation limitation carried over (harness is pre-F7)

`routes.csv` `t_submit_utc` / `session_at_submit` are written by the harness's
`queue_menu_candidate` tap — the **queue** instant, not the F7 submission instant. It coincides here
(in-session confirmation) and no claim in this report uses those columns as a submission clock.

---

## 6. Results detail

### 6.1 The sixteen completions are one B signal on one bar

| Fact | Value |
|---|---|
| Completion bar | **2025-11-13 19:00 UTC** (H1 bar 3,227 across the 16 POIs) |
| POIs | **16** distinct D1 POIs, all C3-assessed on the same bar |
| Direction | **LONG** (leading diagonal, Wave-5 origin 4096.845) |
| Entry / stop / TP | **4170.885 / 4096.845 / 4179.625** |
| Session | **New York** (all 16) |
| Completion rate | **16 of 41 DAY episodes (39.0 %)** over six months |
| C3 band geometry | band intersects zone **5**, entirely outside **11**; close inside body **3** |
| `close_outside` | min **−60.356** (inside), median **+25.891**, max **+161.864** |

So B's trigger is **not** rare in this window — it fires on 16 D1 POIs at one instant. What it is
not is *in-body*: only three of the sixteen closes land inside their POI body.

### 6.2 C3 — the first zero, and it is a geometry fact

| Outcome | Count | Share of completions |
|---|---:|---:|
| C3 **REJECT** (`not_in_between`) | **13** | **81.3 %** |
| C3 **PASS** | **3** | 18.8 % |

The reject distribution is wide, not marginal: across all 16 completions `close_outside` runs from
**−60.356** (the deepest inside) to **+161.864**, median **+25.891**; among the 13 rejected closes the
smallest outside distance is **+2.564** and the largest **+161.864**. The pass set is the in-body
class — three nested POIs sharing one zone body, close 4157.639 = **4.174 inside** its lower edge,
with a band/zone overlap of 17.42.

**This is where B's funnel first goes to near-zero**, and it is measured at the exact choke point
(`ProductMenuEngine._candidate` returning `None`), not inferred from a downstream absence.

### 6.3 ONE-STORY collapses three identical plans to one

| POI | Zone | Close | Plan | Intake |
|---|---|---:|---|---|
| `poi-012560` | 4153.465–4217.995 | 4157.639 | LONG 4170.885 / 4096.845 / 4179.625 | **submitted** |
| `poi-012607` | 4153.465–4217.995 | 4157.639 | identical | ONE-STORY drop (owner `poi-012560`) |
| `poi-012691` | 4153.465–4217.995 | 4157.639 | identical | ONE-STORY drop (owner `poi-012560`) |

The locked ONE-STORY rule fires exactly as designed: same direction + same trigger + identical
entry/SL/TP + overlapping zone ⇒ the second and third proposals retire, and the surviving twin
places. It removes **duplicate proposals**, not B opportunities — 2 of 3 routes, 0 lost trades.

### 6.4 The one placement and fill

| Field | Value |
|---|---|
| POI | `poi-012560` (ticket 1) |
| Direction | LONG |
| Entry (limit) | 4170.885 |
| SL / TP | 4096.845 / 4179.625 |
| Volume | 0.10 lot |
| Placed | 2025-11-13 **18:55 UTC** (NY; deciding M5 bar stamp) |
| Filled | 2025-11-13 **19:00 UTC** (NY) |
| Rest | 48 M5 bars (`rest_bars`) |

No session block, no R7 deferral, no expiry, no unfilled placement: the plan reached the order book
and was touched on its confirmation bar. `fills` counts opened positions; no outcome claim is made.

---

## 7. Where B dies — the first zero, named

| Death | Count | Share | Class |
|---|---:|---:|---|
| **C3 `not_in_between` reject** | **13 / 16 completions** | **81.3 %** | **geometry — B's first zero** |
| DAY window expired without a B plan | 29 / 41 DAY windows | 70.7 % | 10 after a C3 reject + 19 with no completion |
| DAY window still active at window end | 9 / 41 | 22.0 % | 3 after a C3 reject + 6 with no completion |
| ONE-STORY duplicate | 2 / 3 routes | 66.7 % | plan identity — **no lost trade** (twin places) |
| Session block | 0 / 1 claim | 0 % | — |
| Window closed unplaced | 0 / 1 claim | 0 % | — |
| Resting unfilled | 0 / 1 placement | 0 % | — |

**`FIRST_ZERO: C3 in-between (pre-route geometry)`** — 13 of B's 16 completions close outside their
POI body (81.3 %), and the gate fires exactly as frozen. The pre-plan component is real but
secondary: 25 of 41 DAY windows never produce a B completion at all (19 expire, 6 remain active).

Everything downstream of C3 is **4/4 clean** in this window: 3 routes → 2 ONE-STORY drops → 1 claim →
1 accepted → 1 placed → 1 fill, with no session, expiry or risk block anywhere. There is no
downstream defect to fix, and no gate was widened.

---

## 8. Policy surface for B sub-bot research

### 8.1 Frozen (must not be tuned by a B sub-bot task)

`MENU_EXPIRY_BARS = 20` anchored at `episode.sweep_index` and its `window_end_ts` bound · the frozen
tier table (B admitted on DAY only; H4/H1/M15 exclude it) · one-shot first-valid-wins · **C3
close-inside-body** · B's fib band (`FIB_MIN/MAX`), its §24 clock and its Wave-5 geometry · EQH 4.5
pips · RSI(14)/Wilder · zone band 0.5×ATR · §2 session hours (incl. the 20:00–24:00 UTC gap) ·
`RiskEngine` gate order · ONE-STORY 6-clause plan identity · `locked_constants.py`.

### 8.2 Policy variables (legitimate matrix axes, each needing its own pre-registered measurement)

| Axis | Current value | Why it is policy, not truth |
|---|---|---|
| Book admission set | B only (DAY tier) | The isolation variable itself |
| Tier admission map (B on H4/H1/M15) | **not admitted** | Adding B mid-tier is the R1 counterfactual (`r1_pure_tag_books.py`), a tier-map change with its own design lock — never part of a baseline |
| Session allow-list | ASIA + LONDON + NEW_YORK | Operational overlay (§2 S2); all three B routes are already in-session |
| F7 soft-hold scope | session only | Measured inert for B; widening "soft" changes risk composition |
| Risk budget per book | 1 % of 10,000 equity | Doctrine §10 Q1 — must be divided once several books run |
| Cross-book duplicate policy | record-only (research) | Becomes suppression only under M-PORTFOLIO |

### 8.3 B4 / B5 status (not resolved here)

- **B4** (`BRANCH_B_DESIGN_LOCK.md` §5: defer product B, correct the claim) may still be **PENDING
  Architect**. This baseline neither adopts nor rejects it.
- What this run adds is stability evidence: the B-owned funnel is **bit-identical** to the pre-F7
  close-out (16 / 13 / 3 / 2 / 1 / 1 / 1), so F7 does not move B's numbers. The upper-bound statement
  recorded under B4 — 3 routes / 2 ONE-STORY / 1 placement / 1 fill over 6m — is reproduced exactly.
- **B5** (a zone-owned B plan) would be a **new trade definition**, not a fix; nothing here
  authorises it, and no gate was loosened to make B look alive.

---

## 9. Non-goals / bans honoured

- No PF, expectancy, win-rate or edge claim; no "should ship" verdict.
- No threshold, tier, trigger, fib, C3, EQH, RSI, expiry, session or risk edit; `locked_constants.py`
  diff empty; `04_SRC` untouched.
- No mixed book, no A/C/E/F policy change; no cross-tag claim sharing.
- **No silent B definition change**: the trigger, its clock and its geometry are as shipped; the only
  variable is *who competes* (B alone) and *who is counted*.
- No B4 resolution claimed (`B4_CLAIMED_RESOLVED: NO`); no B5 proposal.
- No harness change: `branch_b_closeout_6m.py` was run **verbatim**, so the result is directly
  comparable with the pre-F7 close-out.

---

## 10. Open questions for the Architect

| ID | Question |
|---|---|
| **Q1** | **B4 wording ruling:** does B4 still stand with its corrected claim ("signal-only in the mixed product book by F/one-shot allocation"), so that no code follows — or does the programme want the B/F allocation question (who owns a POI both can trade) ruled separately? |
| **Q2** | **C3 as B's first zero:** 81.3 % of B completions are out-of-body. Is that accepted as B's measured shape (like A's 60.8 % and C's 50 %), or does it motivate a design-locked geometry question? No value search is proposed. |
| **Q3** | **Scorecard:** `FULL_BOOK_ENGINEERING_SCORECARD.md` is FROZEN and its B row already reads `ROUTED_WITH_FILLS (B-owned 6m) / ARCHITECT_REOPEN`. This run confirms it unchanged — leave untouched, or add this report to the evidence chain? |
| **Q4** | **B policy matrix next?** With B4 unresolved, a B matrix may be premature; the alternative is A-P2 design lock or E Hybrid design once E2-1 is ruled. |

---

## 11. Replay

```bash
cd "D:/Gold Scripts/MQL5/SMC"
# run 1
BRANCH_B_PROFILE=6m BRANCH_B_HINTS=1 \
BRANCH_B_OUT=06_RESEARCH/results/b_isolation_baseline/run1 \
python 06_RESEARCH/scripts/branch_b_closeout_6m.py
# run 2 (determinism check; run concurrently)
BRANCH_B_PROFILE=6m BRANCH_B_HINTS=1 \
BRANCH_B_OUT=06_RESEARCH/results/b_isolation_baseline/run2 \
python 06_RESEARCH/scripts/branch_b_closeout_6m.py
```

Script: `06_RESEARCH/scripts/branch_b_closeout_6m.py` (unchanged). Outputs per run: `summary.json`,
`completions.csv`, `c3_rejects.csv`, `routes.csv`, `episodes.csv`, `orders.csv`, `fills.csv`.
Logs: `06_RESEARCH/results/b_isolation_baseline/run1.log`, `run2.log`.
The 3-month B-only parity figures cited in the pre-F7 close-out (§6.6 there) were **not** re-run
here; this baseline is the 6m window only.

---

## 12. Status block

```
B_ISOLATION_STATUS: PASS       (harness clean, deterministic, funnel closed on every seam)
LOGIC_CHANGED: NO
CODE_CHANGED: NO
B4_CLAIMED_RESOLVED: NO        (B4 wording review not adjudicated by this run)
WINDOW: 2025-06-01 -> 2025-11-30 (M5), 35,725 bars, 249 batches, 0 errors
BOOK: B only, DAY tier (D1->H1); H4/H1/M15 admit no B (no injection, no definition change)
ROUTES: 3    PLACES: 1    FILLS: 1
COMPLETIONS: 16 (one B signal, 2025-11-13 19:00 UTC, NY)  C3: 3 pass / 13 reject
SESSION_BLOCKS: 0    F7: inert on this book (menu_accepted=1, resubmitted=0, expired=0)
DETERMINISM: dual run identical (normalised summary equal; all six artefact SHA-256 equal)
PRE-F7 COMPARISON: funnel identical (16/13/3/2/1/1/1); only menu_accepted counter path changed
FIRST_ZERO: C3 in-between - 13 of 16 completions (81.3%) close outside the POI body
NEXT_READY: B policy matrix v0 OR A-P2 design lock OR E Hybrid design
```
