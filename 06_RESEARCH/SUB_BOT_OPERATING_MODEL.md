# SUB-BOT OPERATING MODEL — DESIGN / DOCTRINE

**Date:** 2026-11-30
**Authority:** Lead Architect — *SUB-BOT OPERATING MODEL — DESIGN / DOCTRINE DOC ONLY*
**Status:** PROPOSED (design lock requested)
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** · no `04_SRC` strategy edit · `locked_constants.py` untouched
**Predecessors:** `06_RESEARCH/FULL_BOOK_ENGINEERING_SCORECARD.md` (§3 "a full functional bot ≠ equal mixed-book fill share"), `06_RESEARCH/F7_RESUBMIT_IMPLEMENTATION_NOTE.md`, `06_RESEARCH/E2_EPISODE_CHRONOLOGY_DESIGN.md`
**Companion measurement (separate task, same round):** `06_RESEARCH/A_ISOLATION_BASELINE_REPORT.md`

No expectancy, PF, win-rate or edge statement is made anywhere in this document.

---

## 1. Purpose & goals

**The problem this doctrine answers.** Every branch except F has been judged in one of two ways:
either inside the **mixed one-shot book**, where F completes earliest and therefore takes the
episode (A 3 routes / 0 fills of 36 F routes in the 3m liveness audit), or in a **single-branch
book** that is mechanically identical to the mixed book minus the competition. The first says
nothing about the branch; the second says a lot, but has been treated as an ad-hoc measurement
rather than an operating mode. The tag programme has therefore been unable to answer the only
engineering question that matters for each story: *does this branch, given its own episodes,
complete → route → place → fill?*

**The sub-bot model is that answer.** Each tag is a **process-level owner of a book**: it receives
the shared market and structure, decides within its own episodes, and is reported on its own
funnel. Tags are not competing for one verdict; they are separate stories whose interaction is a
**portfolio policy** decision, made later and deliberately.

### Goals

| ID | Goal | Test of success |
|---|---|---|
| **G1** | **Every story can trade.** No tag is judged dead merely because F wins one-shot allocation. Each tag has a book in which it is the only competitor of its episodes. | Every non-OFF tag has an isolated funnel with non-zero completions and a named gate for the first zero. |
| **G2** | **Isolation for truth.** Measurement of a tag uses a book only that tag can win, with the production path otherwise unchanged (same tiers, expiry, C3, session, risk, ONE-STORY). | Isolated and mixed results are reported as separate columns, never substituted for each other. |
| **G3** | **Policy lab.** Once each tag is truthful in isolation, the mixed/portfolio behaviour becomes a *policy* question (which books run together, how a shared level is split), testable per policy, not a side effect of one-shot ordering. | Policies are named, versioned and measured on the same frozen window. |
| **G4** | **Edge last.** No sub-bot research task accepts or rejects a tag on PF/expectancy/win-rate. Engineering truth (wiring → admission → funnel → named gate) precedes any performance claim. | Bans list (§9) is honoured in every artefact; no report closes a tag on a performance number. |

---

## 2. Definitions

| Term | Definition | What it is **not** |
|---|---|---|
| **Tag-owned book** | A product menu instance whose tier table admits **one tag** (`MenuTier.trigger_types` narrowed to that trigger) on the frozen detection/confirmation TFs and `MENU_EXPIRY_BARS`. Realised today by the instance-scoped `ProductMenuEngine(tiers=...)` injection (`product_menu_mtf.py:362`, built for parallel books) — no `04_SRC` patch, no global edit. | A filter applied after the mixed book ran. Removing competitors is not neutral (§5.1). |
| **Mixed menu** | The frozen `PRODUCT_MENU_TIERS` instance: all admitted triggers compete for each POI's one-shot episode; the first valid completion wins. | The product's only valid measurement. It measures **allocation**, not per-tag capability. |
| **Sub-bot process** | An isolated execution unit that owns one tag's book: its own menu instance, its own risk/order context, its own funnel counters, one shared feed. Today this is expressible as a **separate backtest process per tag**; in live it implies a process (or engine instance) per book. | A new trigger, a strategy change, or a change to any frozen rule. |
| **Shared substrate** | M1 feed and resampling, structure/swing detection, POI/zone derivation, session calendar, cost model, risk engine, exit primitives. | Per-tag policy. |
| **Episodes** | The one-shot windows a sweep opens on a POI; the unit the menu allocates. | Bars, or routes. |

**Three scopes must never be quoted interchangeably:** *tag-owned* (this tag is the only competitor),
*mixed* (all tags compete per the frozen one-shot rule), *portfolio* (several tag-owned books run at
once under a stated capital/claim policy). Every artefact names its scope in the title.

---

## 3. Shared vs per-tag responsibilities

| Layer | Owner | Rule |
|---|---|---|
| M1 data, resampling, D1/H4/H1/M15 series | **Shared** | Frozen window/calendar; identical for every book. |
| Structure (swings, `detect_swings`, §27 N-bar confirmation), POI zones, ATR | **Shared** | Per-tag books must not re-derive structure differently; a divergence is a bug, not a policy. |
| Menu tier table (detection TF → confirmation TFs, `MENU_EXPIRY_BARS`, allowed POI states) | **Shared shape, per-tag admission** | A book narrows `trigger_types` only; detection TFs, confirmation TFs and expiry stay frozen. |
| Trigger evaluation, C3 in-between, entry/SL/TP geometry | **Per-tag** | Owned by the tag's module; unchanged by isolation. |
| Session overlay, news calendar, cost model | **Shared** | F7 session soft-resubmit applies to every book. |
| Risk engine, sizing, min lots, R7 place guard, R9 intent book | **Shared code, per-book budget** | The engine is identical; the *budget* is a policy input (§10 Q1). |
| Story claim / ONE-STORY ledger | **Per-book, cross-book aware** | Inside a tag-owned book, one story per POI per book. Between books, sharing is policy (§5.3). |
| Funnel counters (armed → completions → C3 → routes → ONE-STORY → submitted → session → placed → fills) | **Per-book** | The only legitimate unit of report. Never aggregate books into one funnel and call it a tag's. |
| Scorecard status label | **Per-book, per-window** | `ROUTED_WITH_FILLS` etc. mean "in the book where this tag owns the episodes" (§7). |

**Consequence:** a sub-bot is mostly a **wiring and ownership** construct. It changes *who competes*
and *who is counted*, never *what a completion means*.

---

## 4. Three operating modes

| Mode | Composition | Purpose | Allowed claims |
|---|---|---|---|
| **M-RESEARCH (tag-owned)** | One tag's book; every other tag absent (not merely deprioritised). | Truth about the tag's own funnel: does it complete, route, place, fill, and where does it die? | Book-scoped engineering status only. Never a mixed share, never edge. |
| **M-PORTFOLIO (deploy)** | Two or more tag-owned books run **concurrently** with an explicit sharing policy (claims, capital, one-order-per-level). | Measure what the programme actually ships: which books coexist without double-betting one level. | Policy-scoped funnel and collision counts; still no edge claim. |
| **M-LEGACY (single mixed menu)** | The current default: one `PRODUCT_MENU_TIERS` instance, first valid completion wins. | Preserve the recorded baseline; the reference for "what one-shot ordering does". | Allocation facts only (`MULTI_BRANCH_FILLS: NO`, F-dominance). |

**Rule:** M-LEGACY is **frozen as a reference**, not deleted. It is the control that shows a tag's
isolated funnel against its starved one. M-PORTFOLIO is **not authorised yet** and must not be
simulated by summing isolated books — collisions are exactly what summation hides.

---

## 5. One-shot / story-claim rules under isolation

### 5.1 Isolation is not neutral (must be stated in every isolated report)

With no competitor, a tag wins episodes it loses in the mixed book. An isolated funnel is therefore
an **upper bound on that tag's product contribution** and a **truthful statement of its own
capability**. These are different claims; both are legitimate, and they are never interchanged.

### 5.2 Inside a tag-owned book

Unchanged from the frozen rules:

- An episode is opened by a sweep; it is **one-shot** — the first valid completion inside
  `MENU_EXPIRY_BARS` wins it; expiring unplaced is a recorded death, not a retry.
- **C3 in-between** still rejects a completion whose close is outside the POI body.
- **ONE-STORY** still collapses a duplicate plan for the same POI **within that book**; it removes
  duplicate proposals, not trades (measured: the surviving twin always places).
- **F7** session behaviour still applies: session is a **soft** block (held, submitted at the first
  allowed bar), everything else is a **hard** block (evicted, claim released).

### 5.3 Between books (policy, not yet exercised)

- Two books **must not** both place against the same level without a declared rule. The existing
  seam is `parallel_books.cross_book_plan_key` / `same_cross_book_plan` / `CrossBookPlanRegistry`
  and `PipelineAdapter._story_stats["duplicate_story_cross_book"]`.
- **Default proposal (needs the Architect's ruling):** cross-book duplicate plans are **recorded,
  not suppressed**, in research mode — each book's truth is its own; suppression belongs to
  M-PORTFOLIO where it becomes part of the policy being measured.
- **No cross-tag steal:** a book may never consume another book's story claim, and isolation must
  never be implemented by editing `locked_constants`, tier tables, C3 or expiry.

---

## 6. What "done" means per tag

A tag is **done with isolation** when all of the following hold — never when a mixed funnel looks
acceptable:

| # | Exit criterion | Evidence required |
|---|---|---|
| D1 | **Harness runs clean** on the frozen 6m window: 35,725 M5 bars, 249 batches, 0 batch/menu errors; deterministic under dual run (identical funnel + artefact hashes). | `results/<tag>_isolation_baseline/summary.json` + `ARTIFACT_SHA256` |
| D2 | **Funnel table filled** and arithmetic closes on every seam: `completions = C3 + routes`; `routes = ONE-STORY + submitted`; `submitted = session + placed + hard blocks`; `placed = fills + unfilled`. | report table with the identity shown |
| D3 | **First zero has a named gate** (trigger geometry, C3, episode chronology, admission) — with a measurement, not an inference. | gate attribution section |
| D4 | **No rule widened** to make the tag look alive: no threshold, EQH, RSI, tier, C3, expiry, session or risk edit; `locked_constants.py` diff empty. | diff + declaration line |
| D5 | **Policy surface described**: which gates are *policy* variables for this tag (e.g. admission TF set, session allow-list) versus frozen, so a later policy matrix has a schema. | "policy surface" section |
| D6 | **Scorecard row updated** with a book-scoped label and status vocabulary (§7), never a performance verdict. | `FULL_BOOK_ENGINEERING_SCORECARD.md` |

A tag **failing** D1–D4 cannot be labelled; a tag passing them gets a **status**, not a verdict on
whether it should ship.

---

## 7. Relationship to the scorecard labels

The frozen scorecard vocabulary already encodes book scope; this doctrine makes that explicit and
binding:

| Label | Binding meaning after this doctrine |
|---|---|
| `LIVE` | Fills in the **mixed** book. Reserved for tags that win allocation there. |
| `ROUTED_WITH_FILLS` | In the **tag-owned** book, routes and fills are non-zero. **Never** a mixed-book share. |
| `ROUTED_ONLY` | Routes exist, no fill **in that book/window**; session/ONE-STORY/unfilled-resting must explain it before the label is used. |
| `SIGNAL_ONLY` | Completions exist, no route survives **in that book** — allocation or C3 explains it. |
| `DARK_IN_WINDOW` | Admitted and evaluated, zero completions **in that window**. Never "impossible forever". |
| `OFF (rule/data)` | The rule cannot evaluate on the accepted dataset (D today). |

**Additional rule:** a tag may hold **two labels at once** only if both are scope-tagged —
e.g. C: `ROUTED_WITH_FILLS` (C-owned 6m) / `SIGNAL_ONLY` (mixed). A single unqualified label is
non-compliant.

---

## 8. Rollout order

| Step | Tag | Why this order | Deliverable |
|---|---|---|---|
| **1** | **A** | Already measured A-owned (`BRANCH_A_CLOSEOUT_6M_REPORT.md`), has real routes/fills, and is the only tag whose isolated funnel changed materially under F7. First baseline defines the template. | `A_ISOLATION_BASELINE_REPORT.md` (this round) |
| **2** | **C** | Two completions → one route → one fill in C-owned 6m; the smallest funnel, so the fastest policy-lab subject and a test that the template generalises to a near-empty book. | `C_ISOLATION_BASELINE_REPORT.md` |
| **3** | **B** | B-owned 6m exists (3 routes → 1 placed → 1 fill) but B4 wording is under Architect review; re-baselining before that ruling would measure a moving definition. | `B_ISOLATION_BASELINE_REPORT.md` |
| **4** | **F** | **Control**, not a research subject: F is the mixed-book winner, so its isolated book is the upper bound used to interpret every other tag's isolation delta. | `F_CONTROL_BASELINE_REPORT.md` |
| **5** | **E** | Not a baseline: the E chapter is open at **E2-1** (episode chronology). An isolated E book measures the same zero until the Architect rules. | E2-1 ruling, then an E track decision (E2-3 design lock or E2-5 product-OFF) |
| — | **D** | Excluded: `OFF (volume)` is a data programme (D-1/D-2), not a book. | — |

**Dependency:** steps 2–4 reuse the step-1 harness and report template unchanged; no new engine
work is authorised by this doctrine.

---

## 9. Non-goals

1. **No edge, PF, expectancy or win-rate claim** anywhere in isolation research.
2. **No multi-process implementation** in this task or in the baselines — the doctrine describes
   the target operating model; only separate **backtest processes** exist today.
3. **No new trigger, no definition change, no threshold/EQH/RSI/tier/C3/expiry/session/risk edit.**
4. **No mixed-book share arithmetic** derived from isolated books.
5. **No portfolio deploy policy** until M-PORTFOLIO is separately authorised and pre-registered.
6. **No deletion of M-LEGACY** — it is the frozen control.
7. **No reopening of D** by proxy hacks; **no decision on E** ahead of the E2-1 ruling.
8. **No live/paper wiring** of per-tag books in this round.

---

## 10. Open questions for the Architect

| ID | Question | Why it blocks | Options |
|---|---|---|---|
| **Q1** | **Risk budget split** when several sub-bots run: does each book carry its own `equity`/`risk_fraction` (e.g. 1 % of a divided budget), or does the portfolio allocate one budget across books per bar? | Determines whether placements are comparable and whether two books can size the same level twice. | (a) equal split by book count; (b) one shared budget with a priority rule; (c) per-book notional caps, frozen per policy. |
| **Q2** | **Process vs in-process engines** for live: one OS process per book, or one process hosting N `ProductMenuEngine` instances with separate claim ledgers? | Affects failure isolation, restart semantics and whether cross-book claim sharing is enforceable at all. | (a) process per book (strongest isolation, most ops); (b) in-process multi-instance (simplest, shared failure domain); (c) hybrid: A/B in-process, E separate. |
| **Q3** | **Live portfolio timing**: when M-PORTFOLIO is authorised, does it ship before or after every tag has an isolation baseline? | Shipping before the baselines means the portfolio's first measurement is also each tag's first truth — two unknowns at once. | (a) all baselines first, then portfolio; (b) portfolio after A+C only (fastest path to two concurrent books); (c) portfolio only after an M-PORTFOLIO design lock. |
| **Q4** | **Cross-book duplicate policy**: record-only (research) vs suppress (deploy) — and if suppressed, which book wins and by what stated rule? | §5.3's default is record-only; suppression needs a rule that is not "first to complete" (that would recreate one-shot ordering across books). | (a) record-only in research, suppressed in deploy by a declared priority; (b) shared claim registry in both modes; (c) per-level single-order cap enforced at the order seam. |
| **Q5** | **Scope of the isolation claim in the scorecard**: is one `ROUTED_WITH_FILLS` (tag-owned 6m) row per tag sufficient, or must every tag also carry a policy-scoped row once M-PORTFOLIO exists? | Determines whether the scorecard stays a one-column table or grows a policy dimension. | (a) one column now, policy column later; (b) add the column when M-PORTFOLIO is authorised; (c) restructure the scorecard per mode. |

---

## 11. DESIGN LOCK STATUS

```
SUBBOT_MODEL_STATUS: PASS  (design doctrine complete; awaiting Architect lock)
LOGIC_CHANGED: NO
CODE_CHANGED: NO
04_SRC: untouched
locked_constants: untouched
NEXT_READY: A isolation baseline measure (post-F7)
```

Once locked, the model's only normative content is: **scope every claim, isolate every tag, treat
collisions as policy, and never let one mixed funnel decide a story.**
