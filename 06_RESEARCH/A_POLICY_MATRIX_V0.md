# A SUB-BOT POLICY MATRIX v0 — RESEARCH TABLE

**Date:** 2026-12-01
**Authority:** Lead Architect — *A POLICY MATRIX v0 — RESEARCH TABLE ONLY*
**Status:** PROPOSED (schema for A sub-bot policy experiments; nothing implemented)
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** · no `04_SRC` edit · `locked_constants.py` untouched · no run
**Doctrine:** `06_RESEARCH/SUB_BOT_OPERATING_MODEL.md` (§2 scopes, §5 isolation, §6 done criteria D1–D6)
**Baseline it parameterises:** `06_RESEARCH/A_ISOLATION_BASELINE_REPORT.md` (A-P0, measured)
**Frozen sources cited:** `00_LOCKED/LOCKED_DECISIONS.md` (§2, §23, §24, §25, §28, §27), `04_SRC/smc/orchestration/product_menu_mtf.py`, `04_SRC/smc/triggers/trigger_expiry.py`, `04_SRC/smc/execution/session_filter.py`, `04_SRC/smc/risk/risk_engine.py`, `04_SRC/smc/risk/story_guard.py`, `04_SRC/smc/backtest/pipeline_adapter.py`

No expectancy, PF, win-rate or edge statement is made anywhere in this document. This is a **schema**:
it says which levers may be experimented on later, which are frozen, and what each experiment would
have to be called. It authorises no measurement and no edit.

---

## 1. Scope

| Field | Value |
|---|---|
| Tag | **A only** (`TriggerType.A_CHOCH`) |
| Book | **Tag-owned isolation** — `ProductMenuEngine(tiers=...)` with `trigger_types` narrowed to A; every other tag absent, not deprioritised |
| NOT | the mixed menu, a mixed-book share, a portfolio of books, a sub-bot process implementation |
| Claim class | book-scoped engineering status only (`ROUTED_WITH_FILLS` per doctrine §7); never a mixed share, never edge |
| Mode | M-RESEARCH (doctrine §4). M-PORTFOLIO **not authorised**; M-LEGACY stays the frozen control |

**Scope honesty (doctrine §5.1, restated because every experiment here inherits it).** With no
competitor, A wins one-shot windows it loses in the mixed book. Every number produced under this
matrix is A's **own capability** and an **upper bound** on its mixed-book contribution — not a share
of it. Isolation is not neutral, and no result from this matrix may be quoted as a mixed-book
result or as a portfolio result.

**What this matrix is for.** So that A isolation work stops being ad-hoc: a lever is either
**frozen** (touching it needs an Architect design lock), or **lab-open** (a named, pre-registerable
measurement), and every future A measurement names which lever it moves and which experiment ID it
is. A lever is *policy* only when changing it changes what the product **is**; if changing it would
merely make a defect stop showing, it is not a policy lever, it is a bug.

---

## 2. Baseline fingerprint (A-P0, measured — do not re-derive)

| Field | Value | Source |
|---|---|---|
| Window | exec 2025-06-01 00:00 → 2025-11-30 23:59 UTC, M5; warm-up from 2025-05-01 | baseline §2 |
| Harness load | 35,725 M5 bars · 249 detection batches (every 48th M15 close) · 0 batch / 0 menu errors | baseline §2 |
| Book | A-only (`trigger_types` narrowed to `A_CHOCH`), frozen tiers, `MENU_EXPIRY_BARS = 20` | baseline §2 |
| Execution stack | `PipelineAdapter` + `BacktestRunner`, sessions ASIA/LONDON/NEW_YORK, `news_events=[]`, `spread_price=0.0`, `equity=10,000`, `risk_fraction=0.01`, `min_lots=0.01`, `lot_step=0.01`, `pip_value_per_lot=10.0` | `branch_a_closeout_6m.py:667-672` |
| F7 state | **ON** (`supports_candidate_outcomes = True`) | baseline §2 |
| Determinism | **dual run, bit-identical**: normalised `summary.json` equal, `ARTIFACT_SHA256` equal | baseline §3 |
| Funnel | armed **286** → completions **120** → C3 **73** → routes **47** → ONE-STORY **18** → claims **29** → accepted **24** / window-expired **5** → placed **24** → fills **23** | baseline §4 |
| Session blocks | **6 → 0** (pre-F7 → post-F7) | baseline §4.1 |
| **Product-path F7 rescue** | **3 of 6** — `poi-003926`, `poi-006833`, `poi-012314` filled; `poi-011682`, `poi-013832`, `poi-013339` **expired at the menu window bound** | baseline §5.1 |
| In-session regressions | `poi-001020` (placed-unfilled → expired), `poi-002374` (filled → expired) under the one-bar deferral | baseline §5.3 |
| Binding constraint | 393 / 458 episodes (**85.8 %**) expire with no A plan at all (pre-plan) | baseline §6.3 |

Every experiment below must re-declare this fingerprint as its control. An experiment that cannot
state its delta against A-P0 on the same 6m window is not an A experiment.

---

## 3. Policy lever table

Type vocabulary: **YES research** = lab-open, a named measurement may be pre-registered now (no
code, no constant, no rule edit). **NO frozen** = must not be moved by an A sub-bot task at all.
**DESIGN-LOCK first** = it is a legitimate policy question, but the *rule* would change, so it needs
an Architect design lock before any measurement, and it is not authorised today.

| # | Lever | Current frozen behaviour | In scope for A lab? | Type |
|---|---|---|---|---|
| 1 | **Session clock boundaries / offline gap** | `LOCKED_DECISIONS` §2: ASIA 00:00–07:00, LONDON 07:00–13:00, NY 13:00–20:00 UTC; **20:00–24:00 belongs to no session** (`session_filter.py:19`). The gap is the clock, not a setting. | Only as an observed condition. The hours are the calendar every book shares; moving them is a different instrument, not an A policy. | **NO frozen** |
| 2 | **Session allow-list (which sessions A trades)** | All three sessions passed by every product runner (`ALL_SESSIONS`); `session_filter.py` docstring states the allow-list is a *configuration* choice for the caller, distinct from the frozen hours. | Yes — a subset (e.g. LONDON-only) or an ordered list is a legitimate product variant, measured as its own book on the same window. Never a fix for a gap expiry. | **YES research** |
| 3 | **F7 soft-hold scope (which blocks hold vs evict)** | Soft = `BLOCK_SESSION` **only** (F7 ruling Q2). `news`, `circuit_breaker`, `same_level`, `sweep`, `spread`, `min_lots`, R7 guard all **hard-evict** and release the claim (`pipeline_adapter._settle_menu_candidate`). | No. Widening "soft" changes risk composition and was explicitly ruled out. Measuring a widened scope requires a new design lock. | **NO frozen** |
| 4 | **F7 submission timing (the one-bar deferral)** | A queued winner is not submitted in its own bar: `queue_menu_candidate` parks it in `_menu_pending`, `generate_candidates → _resubmit_menu_pending` submits on a later bar. Measured cost: `poi-001020`, `poi-002374` expired in-session. | Legitimately a rule question — but it is `04_SRC` submission logic. Named **A-P3**; needs a design lock, not a value search. | **DESIGN-LOCK first** |
| 5 | **Menu one-shot window length / anchor** | `MENU_EXPIRY_BARS = 20` **detection-TF bars** (`product_menu_mtf.py:97`), counted from `episode.sweep_index`; eligibility bounded by `window_end_ts` = close of the detection bar at `sweep_index + expiry_bars` (`product_menu_mtf.py:788-800`, `_route_for` bounds under `end_ts`). | No. Length and anchor are the frozen one-shot identity; a different length is a different product and would invalidate comparison with every prior A/B/C/E measurement. | **NO frozen** |
| 6 | **Window-end-in-gap policy (the 3/6 residual)** | A session-held candidate is submitted only at the first allowed bar; if `window_end_ts` has already passed, `_resubmit_menu_pending` expires it (`menu_expired_unplaced`) and releases the story. F7 correctly refuses to place outside the window (baseline §5.2). | Yes, as a **rule** question: may a held candidate place after its window closed at session open? That is an explicit extension of a frozen window — named **A-P2**, design lock first, **no values**. | **DESIGN-LOCK first** |
| 7 | **POI give-up window** | `poi_give_up_bars()` = `TRIGGER_A_EXPIRY` = **20** M5 bars from the arm bar (`trigger_expiry.py:72`, `LOCKED_DECISIONS` §24 A row). Every POI-level "no trigger fired" deadline uses this clock. | No. Same clock for every tag; shortening it for A would silently re-define A's own reachability. | **NO frozen** |
| 8 | **§23 unfilled order expiry** | M5 **12** bars / M1 **30** bars from placement; an expired order never fills and the POI goes `STATE_TESTED` (`LOCKED_DECISIONS` §23). | No. Order lifetime is capital exposure policy, not tag policy. | **NO frozen** |
| 9 | **C3 / in-between relation** | `LOCKED_DECISIONS` §25 + clarification: the **completion bar's CLOSE** must be inside the zone's inclusive high/low; reject token `not_in_between`. A completion outside the body is not a valid entry. | No. 60.8 % of A's completions die here (73 / 120, baseline §6.3) — that is the *measured* shape of A, not a defect to widen away. Widening C3 is explicitly banned in every A artefact so far. | **NO frozen** |
| 10 | **Zone relation / placement geometry** | Stop/limit geometry and the median-of-zone placement preference (a preference only); R7's place-far-from-zone skip hands the plan to the R9 IntentBook under its own design lock. | No. R7/R9 is a locked re-entry contract; placement geometry is trigger-owned and shared by all tags. | **NO frozen** |
| 11 | **Detection/confirmation TF pairs and admitted POI states** | `PRODUCT_MENU_TIERS` (`product_menu_mtf.py:245-250`): DAY D1→H1; H4 H4→(M5, M15); H1 H1→(M5, M1); M15 M15→(M1). Admitted states `{FRESH, TESTED}` (`MENU_ALLOWED_POI_STATES`). | No. Isolation narrows `trigger_types` **only** — the tier table is the shared shape (doctrine §3). | **NO frozen** |
| 12 | **Admission set (what counts as "A")** | DAY tier admits **all** triggers (`_DAY_TRIGGERS`); H4/H1/M15 admit `_TIER_ADF` = (A, D, F). A is therefore **already admitted on all four tiers** — the A-only book is a *narrowing*, never a widening. | Yes — narrowing is the isolation variable itself, and any future A claim must state the tier/trigger set it was measured under. Widening (injecting A onto a tier that excludes it) is **not** available for A and is banned for other tags. | **YES research** |
| 13 | **Risk gate order and §28 thresholds** | `RiskEngine.evaluate_entry` order: **news → session → circuit breaker → same-level → sweep → spread → sizing/min-lots** (`risk_engine.py`, docstring + code). Thresholds §28.2 CB 3 losses / 4 h; §28.3 same-SL 0.15×ATR / 4 bars; §28.5 spread 0.15×ATR graded; §28.6 sweep 0.5×ATR / 4 bars; §28.4 Friday 20:00 UTC. | No. Every threshold and the *order* are frozen; first-block-wins means reordering silently re-attributes every block reason. | **NO frozen** |
| 14 | **Spread / cost scenario (input, not threshold)** | The gate exists and is `SPREAD_MAX_ATR`-graded, but the A backtest feeds `spread_price = 0.0`, so the gate is inert in A-P0. | Yes, as an **input-level scenario**: a realistic spread series is a measurement parameter with its own pre-registration and its own control run. Not a threshold change, and never mixed into an A-P0 comparison. | **YES research** |
| 15 | **Risk budget per book (§28.7 band, equity, `risk_fraction`)** | Band 0.5–1.0 % + `LOT_MAX_SAFETY = 0.10` are frozen (§28.7); the A book runs `equity = 10,000`, `risk_fraction = 0.01` (top of band). How a *portfolio* divides budget across books is doctrine Q1 — unresolved. | The band and cap: no. The **split across books**: yes, but it is a portfolio policy → design lock. Single-book A at a different point *inside* the band is a scenario, not a policy, and must be labelled as such. | **DESIGN-LOCK first** |
| 16 | **Lot sizing path** | One sizing path: single formula, single cap, `sized_lots_detail` is the only reader (§28.7, F3). `min_lots = 0.01`, `lot_step = 0.01` in the A harness. | No. A second sizing path would make A's lots incomparable to every other book. | **NO frozen** |
| 17 | **ONE-STORY / story claim inside the book** | Plan identity, 6 clauses, all exact (`story_guard.py`): same symbol, same direction, overlapping zone (`zones_overlap`, inclusive), same trigger type, same entry, same SL/TP — no pip tolerance invented. A duplicate is dropped, the surviving twin places (measured 18 / 47, no lost trade). | No, inside a book. It is plan identity, not a statistical band, and softening it re-creates duplicate orders. | **NO frozen** |
| 18 | **Cross-book story claim / duplicate policy** | Today record-only — `parallel_books.cross_book_plan_key` / `CrossBookPlanRegistry`, `duplicate_story_cross_book` counter; no suppression. Doctrine §5.3 default proposal: record-only in research, suppression only under M-PORTFOLIO. | Yes in principle, but it is the portfolio question (doctrine Q4) and M-PORTFOLIO is **not authorised**. Design lock first; a single-book A experiment cannot measure it. | **DESIGN-LOCK first** |
| 19 | **Harness instrumentation of the F7 seam** | `routes.csv` `t_submit_utc` / `session_at_submit` still stamp the **queue** instant (pre-F7 semantics, baseline §5.4); `window_end_ts` is not exported per route. | Yes — harness-only research aid: export `window_end_ts` and the true submission instant so A-P2's residual can be shown per route instead of inferred by mechanism. No `04_SRC` edit, no changed trading behaviour. | **YES research** |

**Reading rule.** Row 3 and row 18 are the two levers most likely to be reached for and must not be:
3 changes risk composition, 18 is a portfolio policy that a single book cannot measure. Rows 6, 4 and
15 are the real A lab; all three are rule-level, so all three start with a design lock.

---

## 4. FROZEN list (do not touch without an Architect design lock)

| ID | Frozen item | Cite |
|---|---|---|
| **F-1** | Session clock hours 00:00–07:00 / 07:00–13:00 / 13:00–20:00 UTC and the 20:00–24:00 gap | `LOCKED_DECISIONS` §2; `session_filter.py:19` |
| **F-2** | Risk gate **order** news → session → CB → same-level → sweep → spread → sizing | `risk_engine.evaluate_entry` |
| **F-3** | §28.1–28.6 thresholds (BE 1.0×ATR/0.10, CB 3 losses/4 h, same-SL 0.15×ATR/4, Friday 20:00, spread 0.15×ATR + grade map, sweep 0.5×ATR/4) | `LOCKED_DECISIONS` §28; `locked_constants.py` |
| **F-4** | §28.7 band 0.5–1.0 %, `LOT_MAX_SAFETY = 0.10`, single sizing path | `LOCKED_DECISIONS` §28.7 |
| **F-5** | `MENU_EXPIRY_BARS = 20` detection bars anchored at `sweep_index`; `window_end_ts` bound | `product_menu_mtf.py:97`, `:788-800` |
| **F-6** | §24 per-trigger windows; `poi_give_up_bars()` = 20 from the arm bar | `LOCKED_DECISIONS` §24; `trigger_expiry.py:72` |
| **F-7** | §23 unfilled order expiry (M5 12 / M1 30 bars); expired ≠ filled | `LOCKED_DECISIONS` §23 |
| **F-8** | One-shot, first valid completion wins; F2 completion ordering (earliest close, then lower TF, then route id) | `product_menu_mtf.py` `confirmation_order_key` |
| **F-9** | C3 in-between: completion **close** inside the inclusive zone body | `LOCKED_DECISIONS` §25 clarification; `in_between.py` |
| **F-10** | ONE-STORY plan identity (6 exact clauses) | `story_guard.py`; `ONE_STORY_ONE_TRADE_DESIGN.md` |
| **F-11** | F7 soft scope = `BLOCK_SESSION` only; hard-evict set unchanged | F7 ruling Q2; `pipeline_adapter._settle_menu_candidate` |
| **F-12** | Detection/confirmation TF pairs per tier; admitted POI states `{FRESH, TESTED}` | `product_menu_mtf.py:245-250`, `MENU_ALLOWED_POI_STATES` |
| **F-13** | EQH 4.5 pips, RSI(14)/Wilder, zone band 0.5×ATR, §27 N-bar swing confirmation | `LOCKED_DECISIONS` §2, §24, §27 |

`locked_constants.py` is the physical form of F-3/F-4/F-13. An A task that shows a non-empty diff
there has left the matrix.

---

## 5. LAB-OPEN list (future measurement only — nothing implemented now)

| ID | Lab-open lever | Experiment | Gate before it may run |
|---|---|---|---|
| **L-1** | Route-level forensics of the F7 seam (lever 19) | **A-P1** | None — harness-only, no `04_SRC`, no rule touched |
| **L-2** | Window-end-in-gap policy (lever 6) | **A-P2** | Architect design lock |
| **L-3** | Same-bar submission of a candidate queued before its window end (lever 4) | **A-P3** | Architect design lock |
| **L-4** | Session allow-list variants (lever 2) | **A-P4** | Pre-registration on the same 6m window + A-P0 control |
| **L-5** | Per-book risk budget split (lever 15) | **A-P5** | Design lock (doctrine Q1) |
| **L-6** | Admission-set narrowing (lever 12) | **A-P6** | Pre-registration; narrowing only |
| **L-7** | Cross-book duplicate policy (lever 18) | **A-P7** | Design lock **and** M-PORTFOLIO authorisation |
| **L-8** | Spread / cost scenario (lever 14) | **A-P8** | Pre-registration; input-level only, separate control run |

Every lab-open item is a **measurement**, never an implementation. None of them is authorised by this
document; the list exists so the next A task starts from a name, not from a wish.

---

## 6. Candidate experiment IDs

| ID | Name | Status | Type |
|---|---|---|---|
| **A-P0** | A isolation baseline, post-F7, frozen 6m, dual run | **DONE** (`A_ISOLATION_STATUS: PASS`) | measurement |
| **A-P1** | Route-level F7 seam forensics (export per-route `window_end_ts` + true submission instant) | named, not run | harness-only |
| **A-P2** | **Window-end-in-gap policy** — may a session-held candidate place after `window_end_ts` at session open? | named, blocked | **DESIGN-LOCK first** (rule change; no values) |
| **A-P3** | Same-bar submission for candidates queued before their window end (the one-bar deferral) | named, blocked | DESIGN-LOCK first |
| **A-P4** | Session allow-list variants (subset / ordered) on the same window | named, not run | measurement |
| **A-P5** | Per-book risk budget split (doctrine Q1) | named, blocked | DESIGN-LOCK first |
| **A-P6** | Admission-set narrowing within A's existing admission | named, not run | measurement |
| **A-P7** | Cross-book duplicate policy | named, blocked | DESIGN-LOCK first + M-PORTFOLIO |
| **A-P8** | Spread / cost scenario (non-zero spread input) | named, not run | measurement (scenario) |

**A-P2 is a rule question, not a value search.** "Window-end-in-gap policy" asks *whether* the frozen
window bound may be extended for a held candidate. It does **not** ask for a new `MENU_EXPIRY_BARS`,
a new gap, a new session hour or a threshold. Any A-P2 prompt that arrives carrying numbers has
already left this matrix.

---

## 7. Erratum note — F7 rescue rate: status PENDING

| Statement | Figure | What it measured |
|---|---|---|
| `F7_RESUBMIT_IMPLEMENTATION_NOTE.md` §1 / §5 | **6 / 6 rescued**, 3 fills, 3 resting limits | Replay of the six blocked instants through the execution spine, each placed at 00:00 UTC, **without re-applying the menu window bound** |
| `A_ISOLATION_BASELINE_REPORT.md` §5.1 | **3 / 6 rescued** (3 filled), 3 expired unplaced | Full product path, F7 on, window bound enforced — `poi-011682`, `poi-013832`, `poi-013339` window closed inside the gap |

Both are arithmetically correct for what they measured. They are not the same quantity: the note is
an **upper bound on the blocked instants**, the baseline is the **product-path rescue rate**. The
note's 6/6 must not be quoted as a product-path figure.

**Status: PENDING Architect** (baseline Q1). Options on the table: (a) accept 3/6 as the operative
figure and annotate the F7 note §1 with the window-bound caveat; (b) commission a harness change so
the replay re-applies the window bound and both agree; (c) rule that A-P2 subsumes it. Until a
ruling exists, every artefact quotes **3/6** with the "product path" qualifier. No code was changed
to reconcile the two, and none is changed here.

---

## 8. Non-goals

1. **No code.** No `04_SRC` edit, no harness edit, no new script, no run in this task.
2. **No constant edits.** `locked_constants.py` diff must stay empty; F-3/F-4/F-13 are physical.
3. **No mixed funnel.** No mixed book, no mixed-book share derived from isolated books, no summing
   isolated books into a portfolio.
4. **No edge / PF / expectancy / win-rate claim**, and no ship verdict for A.
5. **No rule widening** to make A look alive: not C3, not expiry, not session, not tiers, not
   ONE-STORY, not risk.
6. **No sub-bot implementation** — no multi-process books, no live/paper wiring.
7. **No B / C / D / E / F policy change**; E stays open at E2-1; D stays `OFF (volume)`.
8. **No threshold fishing.** A design lock authorises a *rule*, never a search for the value that
   looks best.

---

## 9. NEXT_READY options for the Architect

| Option | What it is | Blocked on |
|---|---|---|
| **(1) A-P2 design lock** | Rule question behind the 3/6 residual: may a session-held candidate place after its window closed? | Architect design lock; nothing else |
| **(2) C isolation baseline** | Next tag in the doctrine rollout (C-owned 6m, smallest funnel, template-generalisation test) | Nothing — harness template exists from A-P0 |
| **(3) E Hybrid design** | The E track's design decision | E2-1 ruling (E chapter still open) |
| (4) A-P1 harness forensics | Cheap, unblocked: per-route `window_end_ts` + true submission instant | Nothing — but yields evidence, not policy |

Recommended order if the goal is "stop isolation from being ad-hoc": **(4) then (1)**, or **(2)** if
the goal is coverage across tags. Nothing moves until the Architect rules.

---

## 10. Status block

```
A_MATRIX_STATUS: PASS        (research table only; schema for A policy experiments)
LOGIC_CHANGED: NO
CODE_CHANGED: NO
04_SRC: untouched
locked_constants: untouched
RUNS: none
BASELINE: A-P0 (47 routes / 24 places / 23 fills; F7 product-path rescue 3 of 6)
LEVERS: 19 rows -> 4 YES research / 4 DESIGN-LOCK first / 11 NO frozen
FROZEN: 13 items (F-1..F-13) | LAB-OPEN: 8 items (L-1..L-8 / A-P1..A-P8)
ERRATUM: 6/6 vs 3/6 -> PENDING Architect (baseline Q1)
NEXT_READY: A-P2 design-lock OR C isolation OR E Hybrid design
```
