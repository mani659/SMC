# A ISOLATION BASELINE — POST-F7 TAG-OWNED MEASUREMENT

**Date:** 2026-11-30
**Authority:** Lead Architect — *A ISOLATION BASELINE — POST-F7 TAG-OWNED MEASUREMENT*
**Status:** COMPLETE
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** (harness reused verbatim; no `04_SRC` edit; `locked_constants.py` untouched)
**Doctrine:** `06_RESEARCH/SUB_BOT_OPERATING_MODEL.md` (M-RESEARCH, tag-owned book)
**Harness:** `06_RESEARCH/scripts/branch_a_closeout_6m.py` (unchanged; replay command in §9)
**Artifacts (gitignored):** `06_RESEARCH/results/a_isolation_baseline/{run1,run2}/` + `run1.log`, `run2.log`
**Reference control:** `06_RESEARCH/BRANCH_A_CLOSEOUT_6M_REPORT.md` (same window, pre-F7)

No expectancy, PF, win-rate or edge statement is made anywhere in this report. This is an
engineering funnel baseline for the **A sub-bot** (A-owned book only), not a mixed-book share.

---

## 1. Question

With F7 (session soft resubmit) live on `main` (`312af3f`, `7a78690`) and with **A as the only tag
admitted** to the book, what is A's own funnel over the frozen 6m product window —

`armed → completions → C3 → routes → ONE-STORY → claims → accepted/expired → placed → fills`

— how many of the 6 pre-F7 session blocks survive F7, and what is the policy surface for A
sub-bot research?

---

## 2. Window and composition (declared before any count was read)

| Field | Value |
|---|---|
| Profile | `6m` (frozen product calendar) |
| M1 load / warm-up | 2025-05-01 00:00 UTC |
| Exec bounds | 2025-06-01 00:00 → 2025-11-30 23:59 UTC (M5) |
| Exec TF | M5 |
| Detection TFs | D1, H4, H1, M15 (frozen `PRODUCT_MENU_TIERS`) |
| Detection batches | every 48th M15 close — 249 instants |
| Engine bars / batches / errors | **35,725 / 249 / 0** (batch 0, menu 0) |
| Admission filter | `ProductMenuEngine(tiers=PRODUCT_MENU_TIERS with trigger_types narrowed to TriggerType.A_CHOCH)` — instance-scoped tier injection (the documented parallel-book seam), identical detection TFs, confirmation TFs, `MENU_EXPIRY_BARS = 20`, sweep/arm/§5 rules |
| Execution stack | `PipelineAdapter` + `BacktestRunner` (frozen FR-4: sessions ASIA/LONDON/NEW_YORK, `news_events=[]`, `spread_price=0.0`, default `CostConfig`) |
| F7 state | **ON** — `BacktestRunner.supports_candidate_outcomes = True`; menu winners enter `adapter._menu_pending` and are submitted at the first allowed bar, bounded by the menu window end |
| Harness perf aids | `INVERSION_MEMO=True`, `SERIES_HINTS=True` (decision-identity proven in the A close-out §5; hints 9,485 + 568 checks, 0 mismatches) |

**Scope honesty (required by the doctrine, §5.1).** A-only is not a neutral filter: with no other
tag competing for the one-shot episode, A wins windows it loses in the mixed book. These counts are
A's **own capability**, an upper bound on its mixed-book contribution — not a share of it.

---

## 3. Determinism (dual run)

Two independent full passes were executed concurrently on the same tree and data.

| Check | Result |
|---|---|
| Normalised `summary.json` equality (excl. `ELAPSED_SECONDS`, `SECTION_*`, `OUT`) | **identical** |
| `ARTIFACT_SHA256` equality (completions / routes / orders / fills) | **identical** |
| `completions.csv` | `4a43d0c2b7d90786fab85fe1703112d777abd7af3471db2142c662b9597f74bc` |
| `routes.csv` | `b55b8e962a16ec59fb383c750dee2093a97fcb237ae4d2606ad28282afa82a9b` |
| `orders.csv` | `9eb2a90abc87d18747e209c9f0c1405919d7881f26a88e2156b25b35f66048bc` |
| `fills.csv` | `f6bf425e2bbbd1eefcc0b4f532adb325c213f005c0096bded61d4c76cc206a34` |
| Wall clock | 34.4 min / 34.3 min (two concurrent processes, 8 cores) |

Determinism holds exactly at the artefact level, not merely at the counter level.

---

## 4. Funnel (A-owned book, F7 on)

| Stage | Count | Note |
|---|---:|---|
| Armed POIs | **286** | D1 96 · H1 64 · H4 47 · M15 79 |
| A completions (non-`None`) | **120** | 66 distinct POIs |
| — C3 `not_in_between` rejects | **73** | completion close outside the POI body |
| **A routes** (menu winners) | **47** | H1 23 (M5 11 / M1 12) · H4 14 (M5 13 / M15 1) · M15 10 · DAY 0 |
| — ONE-STORY intake drops | **18** | duplicate plan already live (surviving twin always places) |
| Menu claims (submitted to the adapter) | **29** | `menu_submitted` |
| — accepted (risk accepted the plan) | **24** | `menu_accepted` |
| — window closed unplaced | **5** | `menu_expired_unplaced` |
| **Placed** | **24** | 23 filled + 1 resting unfilled |
| **Fills** | **23** | 1 placement never reached (§6.3) |
| Session blocks | **0** | F7 holds off-session confirmations instead of blocking them |
| F7 resubmits (`menu_resubmitted`) | **0** | see §5.2 — submissions landed on the first allowed bar |
| Hard-block evictions (`menu_dropped_hard_block`) | **0** | no non-session block reached a pending candidate |
| Other runner blocks | **1** | `skip_place_far_from_zone` (R7 → R9 intent handoff), outside the 29 menu claims |

**Arithmetic closes:** `120 = 73 C3 + 47 routes` · `47 = 18 ONE-STORY + 29 claims` ·
`29 = 24 accepted + 5 expired` · `24 accepted = 24 placed = 23 fills + 1 unfilled`.
`episodes_opened = 458` → 393 expired without a plan · 47 won · 18 still ACTIVE
(`393 + 47 + 18 = 458`, unchanged from the close-out).

### 4.1 Pre-F7 vs post-F7 (same window, same A-only book)

| Stage | Pre-F7 (close-out) | Post-F7 (this run) | Δ |
|---|---:|---:|---:|
| Armed / completions / C3 / routes | 286 / 120 / 73 / 47 | 286 / 120 / 73 / **47** | 0 |
| ONE-STORY drops | 18 | 18 | 0 |
| Menu claims | 29 | 29 | 0 |
| Session blocks | **6** | **0** | **−6** |
| Window-closed unplaced | 0 | **5** | +5 |
| Placed | 23 | **24** | +1 |
| Fills | 21 | **23** | +2 |
| Unfilled placements | 2 | 1 | −1 |

Detection, completion, C3 and routing are **bit-identical** to the pre-F7 close-out: F7 changed
only the risk/placement seam, exactly as designed.

---

## 5. What F7 did to the 6 session blocks

### 5.1 Route-level fate (measured, joined per POI)

| POI | Tier | Confirmation (UTC) | Pre-F7 | Post-F7 |
|---|---|---|---|---|
| `poi-003926` | H1 | 2025-07-17 22:05 | blocked_session | **filled** |
| `poi-006833` | M15 | 2025-08-25 20:20 | blocked_session | **filled** |
| `poi-012314` | H4 | 2025-11-26 23:10 | blocked_session | **filled** (via R7 → R9 intent) |
| `poi-011682` | H1 | 2025-10-12 22:15 | blocked_session | **expired unplaced** |
| `poi-013832` | M15 | 2025-11-16 23:05 | blocked_session | **expired unplaced** |
| `poi-013339` | H4 | 2025-11-18 20:15 | blocked_session | **expired unplaced** |

> **Erratum (2026-12-03, O3 implemented) — population label.** The `blocked_session` label above is
> superseded: F7 never *blocks* on session (it skips submission and keeps the hold), and A‑P1 measured
> `session_blocks = 0` with **two of the five expiries confirmed in-session** (asia). The rows are kept
> as recorded. See `A_P1_WINDOW_STAMP_FORENSICS.md` §4 and
> `O3_ONE_CLOCK_IMPLEMENTATION_NOTE.md` §4.1.

**F7 rescue rate on the product path: 3 / 6** (all three filled; two of the three were held only
hours past the gap, one — `poi-012314` — was held to a wider window).

### 5.2 Why the other three did not survive, and why `menu_resubmitted = 0`

Under F7 a queued winner is **not submitted by `queue_menu_candidate`**: it is placed in
`_menu_pending` and submitted by `generate_candidates → _resubmit_menu_pending` on the next bar,
and while `is_allowed_session` is false no submission is attempted at all. So:

- a confirmation inside the 20:00–24:00 UTC gap is submitted at the first allowed bar (00:00 UTC)
  and accepted there — **no `BLOCK_SESSION` ever occurs** (hence 0 blocks), and because that first
  submission is accepted, `menu_resubmitted` stays 0 (it counts second-and-later attempts);
- a candidate whose **menu window end** (`window_end_ts` — close of the detection bar at
  `sweep_index + MENU_EXPIRY_BARS`) falls before the next allowed bar is **expired unplaced** by
  `_resubmit_menu_pending`'s deadline check (`menu_expired_unplaced`). That is the fate of
  `poi-011682`, `poi-013832`, `poi-013339`: their one-shot window closed inside the off-session gap.

This is the frozen window doing its job, not a session defect: F7 cannot extend a one-shot window,
and it correctly refuses to place outside it.

> **Erratum (2026-12-03, O3 implemented) — mechanism.** The sentence above is **superseded**. All three
> confirmations were **inside** F‑5's bar-counted window when they confirmed (A‑P1 §2: by 1 d 5 h 15 m,
> 1 d 1 h 40 m and 19 h 45 m). They died on the F7 deadline **stamp**, which was a wall-clock
> projection (`sweep_close + 20 × detection-TF minutes`) written while the window's last detection bar
> was still open — already in the past at queue time because it ignores weekend closure. The **3/6**
> figure stands as the historical product-path result for this build and is not rewritten; the
> mechanism is corrected here. O3 deletes the projection (bar index is the only authority): all five
> stamp-class routes now place, three fill. See `O3_ONE_CLOCK_IMPLEMENTATION_NOTE.md`.

**Discrepancy recorded (fail-loud).** `F7_RESUBMIT_IMPLEMENTATION_NOTE.md` reports **6/6 rescued**
from an M1 replay of the six blocked instants. That replay placed each candidate at 00:00 UTC
without re-applying the menu window bound or the one-bar deferral the product path now has. The
product-path result is **3/6**; the design note's upper bound is not wrong as a replay of the
blocked instants, but it must not be quoted as a product-path rescue rate. No code was changed to
reconcile them — this is a documentation-level correction for the Architect to rule on (Q1, §8).

### 5.3 Two in-session routes also changed outcome

| POI | Tier | Confirmation (UTC) | Pre-F7 | Post-F7 |
|---|---|---|---|---|
| `poi-001020` | H1 | 2025-06-30 01:20 | placed, never reached (unfilled) | **expired unplaced** |
| `poi-002374` | H4 | 2025-08-12 06:05 | filled | **expired unplaced** |

Both are in-session, so session holding cannot explain them. The only mechanism visible in the code
is the **one-bar deferral**: a confirmation that lands at/after its window's last eligible bar is
expired on the next bar before any submission, whereas pre-F7 it was submitted synchronously inside
its own bar. Net effect on the window: **−1 fill, −1 placement in exchange for +3 rescued
confirmations** (fills 21 → 23, placed 23 → 24). This is a real composition trade-off and is
flagged as an open question (§8 Q2) rather than patched.

### 5.4 Instrumentation limitation (harness is pre-F7)

`routes.csv` columns `t_submit_utc` and `session_at_submit` are written by the harness's
`queue_menu_candidate` tap, i.e. the **queue** instant. Under F7 the actual submission occurs at the
next in-session bar, so those two columns no longer describe the submission clock. The funnel is
unaffected (stage attribution comes from the runner's blocked list and the order/fill books), but
no claim in this report uses `t_submit_utc` as a submission time. Adding the F7 submission instant
to the tap is a harness improvement, not authorised here.

---

## 6. Policy surface for A sub-bot research

### 6.1 Frozen (must not be tuned by an A sub-bot task)

`MENU_EXPIRY_BARS = 20` · detection/confirmation TF pairs per tier · one-shot first-valid-wins ·
C3 in-between · EQH 4.5 pips · RSI(14)/Wilder · zone band 0.5×ATR · §2 session hours ·
`RiskEngine` gates · ONE-STORY · `locked_constants.py`.

### 6.2 Policy variables (legitimate matrix axes, each needs its own pre-registered measurement)

| Axis | Current value | Why it is policy, not truth |
|---|---|---|
| Session allow-list | ASIA + LONDON + NEW_YORK | An operational overlay (§2 S2); a different list is a different product, not a bug fix |
| F7 soft-hold scope | session only | Hard blocks evict; widening "soft" changes risk composition |
| Risk budget per book | 1 % of 10,000 equity | §10 Q1 of the doctrine — must be divided across sub-bots once several run |
| Book admission set | A only | The isolation variable itself |
| Cross-book duplicate policy | record-only (research) | Becomes suppression only under M-PORTFOLIO |

### 6.3 Where A dies (the only engineering conclusion)

| Death | Count | Class |
|---|---:|---|
| Episode expired with no A winner | 393 / 458 windows (**85.8 %**) | pre-plan: trigger frequency + C3 geometry |
| C3 reject | 73 of 120 completions (**60.8 %**) | geometry |
| ONE-STORY duplicate | 18 of 47 routes (38.3 %) | plan identity — **no lost trade** (twin places) |
| Window closed unplaced | 5 of 29 claims (17.2 %) | F7 window bound / deferral (§5.2, §5.3) |
| Resting unfilled | 1 of 24 placements | price never touched |

The binding constraint for A is **pre-plan**: 86 % of the one-shot windows a sweep opens never
produce an A plan at all. Everything downstream (ONE-STORY, session, unfilled) is arithmetic on the
surviving 14 %.

---

## 7. Non-goals / bans honoured

- No PF, expectancy, win-rate or edge claim; no "should ship" verdict.
- No threshold, tier, trigger, C3, EQH, RSI, expiry, session or risk edit; no `locked_constants`
  change; `04_SRC` untouched.
- No mixed book, no B/C/E/F policy change; no cross-tag claim sharing.
- No sub-bot multi-process implementation; this is the A-owned baseline only.
- No suppression of the two surprising results (§5.2, §5.3) — both are reported with their
  evidence and left for a ruling.

---

## 8. Open questions for the Architect

| ID | Question |
|---|---|
| **Q1** | **Erratum on F7's rescue rate:** accept **3/6** (product path, menu-window bounded) as the operative figure and annotate `F7_RESUBMIT_IMPLEMENTATION_NOTE.md` §1, or commission a harness change that re-applies the window bound in the replay so both agree? |
| **Q2** | **Deferral trade-off:** is the one-bar deferral acceptable as designed (A: −1 fill, −1 unfilled placement, +3 rescued confirmations), or should the submission of a candidate queued *before* its window end be attempted within the same bar? Any change here is `04_SRC` logic and needs its own design lock. |
| **Q3** | **Window-bound semantics for held candidates:** should a session-held candidate be allowed to place at session open even when `window_end_ts` has passed (an explicit extension), or is the current "hold only inside the window" the normative rule? (Current behaviour: hold inside the window, expire outside it.) |
| **Q4** | **Policy matrix v0 axes:** confirm the §6.2 axes (session list, F7 hold scope, risk split, admission set) as the A matrix, or add/remove before the matrix is run. |

---

## 9. Replay

```bash
cd "D:/Gold Scripts/MQL5/SMC"
BRANCH_A_PROFILE=6m BRANCH_A_MEMO=1 BRANCH_A_HINTS=1 \
BRANCH_A_OUT=06_RESEARCH/results/a_isolation_baseline/run1 \
python 06_RESEARCH/scripts/branch_a_closeout_6m.py
```

Script: `06_RESEARCH/scripts/branch_a_closeout_6m.py` (unchanged from the A close-out; its
`queue_menu_candidate` tap and stage classifier predate F7 — see §5.4). Outputs: `summary.json`,
`completions.csv`, `routes.csv`, `orders.csv`, `fills.csv`, `run.log`.

---

## 10. Status block

```
A_ISOLATION_STATUS: PASS        (harness clean, deterministic, funnel closed on every seam)
LOGIC_CHANGED: NO
CODE_CHANGED: NO
WINDOW: 2025-06-01 -> 2025-11-30 (M5), 35,725 bars, 249 batches, 0 errors
ROUTES: 47    PLACES: 24    FILLS: 23
SESSION_BLOCKS: 0    F7_RESCUES: 3 of 6 (3 expired at the menu window bound)
DETERMINISM: dual run identical (artefact SHA-256 equal)
NEXT_READY: A policy matrix v0 OR C isolation baseline OR E Hybrid design
```
