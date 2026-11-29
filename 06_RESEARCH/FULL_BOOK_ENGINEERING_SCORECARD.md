# FULL-BOOK ENGINEERING SCORECARD (TAG PROGRAM — FROZEN)

**Date:** 2026-11-29
**Status:** **FROZEN** — tag program CLOSED for measurement. This table is the authoritative
engineering-status record for every branch until an Architect program pick reopens one.
**Code changed:** NO (`04_SRC` untouched; `locked_constants.py` unchanged)
**Logic changed:** NO

This is an **engineering** scorecard: it records which branches are wired, admitted, exercised and
reached by the product path, and what each branch does **when it owns an episode**. It is **not**
a performance, expectancy or edge document (see §6).

---

## 1. Authoritative table

| Tag | Status | What the status means (scope) | Evidence pointer |
|---|---|---|---|
| **F** | **LIVE** | The only branch that fills **in the mixed product book**; in every tier it is admitted to; no gate kept it from completing, routing and filling. | `06_RESEARCH/PRODUCT_BRANCH_LIVENESS_REPORT.md` (F: 67 completions / 36 routes / 21 fills over 3m; `MULTI_BRANCH_FILLS: NO` — F 100 %); `00_LOCKED/CHANGELOG.md` (2026-11-25 liveness entry) |
| **A** | **ROUTED_WITH_FILLS** (A-owned 6m) / `ROUTED_ONLY` in the 3m mixed book | When A owns the menu episodes, it completes, routes, places and fills. Book-scoped, **not** a mixed-book share claim. | `06_RESEARCH/BRANCH_A_CLOSEOUT_6M_REPORT.md`; `06_RESEARCH/BRANCH_A_STORY_CARD.md`; commit `9e9537b` |
| **B** | **ROUTED_WITH_FILLS** (B-owned 6m) / `ARCHITECT_REOPEN`; `SIGNAL_ONLY` mixed | B-owned: 3 routes → 1 placed → 1 fill. Routable; the mixed-book zero is allocation, and B4 wording is under Architect review. | `06_RESEARCH/BRANCH_B_CLOSEOUT_6M_REPORT.md`; `06_RESEARCH/BRANCH_B_STORY_CARD.md`; `06_RESEARCH/BRANCH_B_DESIGN_LOCK.md`; commit `5a276bc` |
| **C** | **ROUTED_WITH_FILLS** (C-owned 6m); **mixed starved** | C-owned: 2 completions → 1 route → 1 fill. In the mixed book it is `SIGNAL_ONLY`: F won the C3-valid POI 145 bars early (one-shot allocation). | `06_RESEARCH/BRANCH_C_CLOSEOUT_6M_REPORT.md`; `06_RESEARCH/BRANCH_C_STORY_CARD.md`; commits `4bfa31a`, `f686e74` |
| **E** | **DARK_IN_WINDOW** | Wired, admitted on DAY, matrix-eligible, evaluated on every legal opportunity (14,161 product evaluations; 285,984 superset opportunities) — **never emits**. 0 completions → 0 routes → 0 fills. | `06_RESEARCH/BRANCH_E_CLOSEOUT_6M_REPORT.md`; `06_RESEARCH/BRANCH_E_STORY_CARD.md`; commit `2e908c7` |
| **D** | **OFF (volume)** | Structurally unfireable on the accepted dataset: frozen gate `engulfer.volume < engulfed.volume` vs an all-zero volume column (0 / 1,768,123 bars). Admitted on all four tiers; the zero is inside the trigger. | `06_RESEARCH/BRANCH_D_OFF_FORMAL_NOTE.md`; A5 ruling in `06_RESEARCH/DATA_ACCEPTANCE_REPORT.md` |

**Window note.** All four 6m close-outs share one frozen product calendar: warm-up 2025-05-01, exec
**2025-06-01 → 2025-11-30** (M5), 35,725 bars, 249 detection batches, 0 batch/menu errors. F's
figures above are from the 3m product-path liveness audit (exec 2025-09-01 → 2025-11-30) — the only
window in which a **mixed** book was ever measured.

---

## 2. Status vocabulary (fixed meanings)

| Status | Meaning | Not to be read as |
|---|---|---|
| `LIVE` | Completes, routes, places and fills in the mixed product book | "profitable", "validated edge" |
| `ROUTED_WITH_FILLS` | In a book where **this branch owns the episodes**, routes and fills are non-zero | a share of the mixed book |
| `ROUTED_ONLY` | Routes occur, no placement/fill observed in that window | a placement defect (session/ONE-STORY explain it) |
| `SIGNAL_ONLY` | Completions exist, no route survives **in that book** | "cannot route" (allocation explains it) |
| `DARK_IN_WINDOW` | Fully admitted and evaluated, zero completions in the window | "impossible forever" |
| `OFF (volume)` | Rule cannot evaluate on the accepted dataset | "measured and failed" |

Every status above is **book-scoped and window-scoped**. None is a product claim, and none is
transferable to another window without a re-measurement.

---

## 3. Required reading: a full functional bot ≠ equal mixed-book fill share

This is the single most misreadable fact in the programme, so it is stated flatly:

1. **A, B, C and E are functionally wired and admitted.** Each has an as-coded path, a frozen gate
   order, and (for A/B/C) measured routes and fills **when it owns the episodes**. E is evaluated on
   every legal opportunity and fails at a named geometric gate, not at a wiring or admission gate.
2. **The mixed book is F-heavy by one-shot design, not by branch quality.** The frozen §11/§12
   one-shot, chronological-first-valid rule gives each POI's episode to the **first valid
   completion**. F completes earliest and most often, so it wins the overwhelming majority of
   episodes. Measured: `MULTI_BRANCH_FILLS: NO` — F accounts for **100 %** of mixed-book fills
   (36 routes / 21 fills), A 3 routes / 0 fills, B/C/E 0.
3. **Therefore "only F fills" is not evidence that A/B/C/E are dead code.** It is the expected
   arithmetic of one-shot allocation under an F-dominant completion rate. Removing F would hand
   those episodes to whichever branch completes next (B: 16 completions, C: 2, E: 0) — a different
   book, and not one that has been measured.
4. **The honest formulation:** the bot is functionally complete across the tag set; the **mixed
   book's fill distribution is not uniform**, and no branch's book-scoped result may be quoted as
   its mixed-book share.

---

## 4. What the scorecard deliberately does not claim

| Non-claim | Why |
|---|---|
| Equal mixed-book fill share across A–F | §3: one-shot allocation makes this false by design |
| Any branch's 6m **mixed-book** count | **Unmeasured** — no 6m mixed run exists (frozen menu needs hours per six months) |
| E contributes to an "all branches fill" statement | E is `DARK_IN_WINDOW`; it is outside any such claim |
| D contributes anything | D is `OFF (volume)`; no completion exists |
| `LIVE_VALIDATION` for A/B/C/E | Book-scoped results are upper bounds for their own branch, not live-product validation |
| Any PF, expectancy, win-rate or edge figure | Out of scope by standing rule (see §6) |

**Known measurement gap (recorded, not hidden):** the 6m **mixed-book** per-branch counts for
A/B/C/E remain unmeasured. Each close-out is a **single-branch book** (the frozen product menu with
the tier trigger subset narrowed), so each is an **upper bound** on that branch's contribution.
The 3m mixed book is the only mixed measurement, and it predates the C1 and E close-outs.

---

## 5. Tag-program state

| Branch | Measurement | Ruling state |
|---|---|---|
| A | 6m A-only scan complete | close-out accepted as V1 (F7 parity is the recorded global gap) |
| B | 6m B-only scan complete | `ARCHITECT_REOPEN` (B4 wording; B5 as a new definition) |
| C | 6m C-only scan complete | close-out complete (`ROUTED_WITH_FILLS` C-owned) |
| E | 6m E-only scan + superset + EQH regime complete | `DARK_IN_WINDOW` / DEFER; E1 recorded, **not** implemented |
| D | none (inert by data) | `OFF (volume)`, formal note filed |
| F | product path, all windows | `LIVE` |

**The tag program is CLOSED for measurement.** No branch is pending a scan, a probe or a document.
Every remaining item is a **policy choice** for the Architect, not a piece of unfinished
measurement.

---

## 6. Non-goals (binding)

- **No threshold fishing.** No parameter, tolerance, expiry, session window, tier table or gate is
  to be re-tuned and re-run to convert a 0 into a non-zero. A 0 is a result.
- **No PF / edge claims.** The scorecard reports branch reachability and book-scoped counts. No
  expectancy, profit factor, win rate, drawdown or "validated" language is derived from it, and none
  may be attached to it later.
- **No proxy hacks.** In particular no volume substitute for D (see
  `BRANCH_D_OFF_FORMAL_NOTE.md` §6.3).
- **No silent definition changes.** B5, E1 and any D redesign are **new trade definitions**, each
  requiring its own design lock, dated ruling and pre-registered measurement.
- **No retroactive relabelling.** Statuses change only through a new dated ruling recorded in
  `00_LOCKED/CHANGELOG.md`.

---

## 7. NEXT program options — Architect only

Presented as options. **None is recommended, started, or pre-judged here.** Each row states what it
is and what it would cost.

| Option | What it is | Requires | Cost / risk |
|---|---|---|---|
| **P1 — Ship F-led + honest scorecard** | Take the live product to forward/demo validation as an **F-led** book, publishing this table as the true composition | A dated ship ruling; the §3 wording carried into any external summary | Lowest cost; F-only fill distribution must be stated, not hidden |
| **P2 — F7 resubmit** | Implement F7 backtest/forward parity (the A close-out's global composition gap: the §2 20:00–24:00 session single-submit window) | Dated ruling + parity measurement; touches session submit policy → **global** effect on every branch | Medium: changes a shared gate; needs a pre-registered before/after |
| **P3 — E1 design** | Address E's unsatisfiable first-neckline-break when the break falls inside the `N_BAR_HTF = 5` confirmation lag (C1's problem in a different gate) | Design lock + pre-registered measurement; changes what E trades | Medium: new definition, must not touch EQH (4.5 pips) or RSI |
| **P4 — B5 definition** | Zone-owned B plan: premise gate at POI origin, entry at proximal edge, completion = first close inside the body, stop re-based | New strategy-definition task, own design lock + acceptance run | High: it is a different trade; **no measured route count exists at all** |
| **P5 — Multi-strategy plugins** | Run branches as independent parallel books/sleeves rather than one-shot menu competitors, so each branch's book is a first-class product path | Architecture ruling + admission/risk/capital rules per sleeve; new book composition | High: sidesteps one-shot allocation, so it needs its own capital and duplicate-exposure policy |
| **P6 — Mode B stub** | Advance the mid-TF scalping stub (`06_RESEARCH/MODE_B_MID_TF_SCALPING_STUB.md`) into a defined mode | Design work from stub to lock | Medium-high: new mode, currently a stub only |

**Dependency note:** P2 changes a shared gate and therefore shifts the book every other option is
measured against, so it should be decided **before** P3/P4 measurement if both are pursued. P5
would change what "mixed book" means for every status in §1.

---

## 8. Freeze declaration

- This table is the **authoritative** engineering status of the tag program as of 2026-11-29.
- The tag program is **CLOSED for measurement**; the next action is an **Architect program pick**
  from §7.
- Any reopening must name the option, carry a dated ruling, and register its measurement before a
  run — and must update §1 rather than quietly diverge from it.

**CODE_CHANGED: NO · LOGIC_CHANGED: NO · LOCKED_CONSTANTS: UNCHANGED.**
