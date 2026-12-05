# ISOLATION SYNTHESIS — A / B / C (POST-F7, FROZEN 6m)

**Date:** 2026-12-01
**Authority:** Lead Architect — *ISOLATION SYNTHESIS MEMO — DOCS ONLY*
**Status:** COMPLETE
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** · no `04_SRC` edit · `locked_constants.py` untouched · **no new runs** (synthesis of measurements already on `main`)
**Doctrine:** `06_RESEARCH/SUB_BOT_OPERATING_MODEL.md` (M-RESEARCH, tag-owned book, D1–D6)
**Inputs:** `A_ISOLATION_BASELINE_REPORT.md` · `A_POLICY_MATRIX_V0.md` · `C_ISOLATION_BASELINE_REPORT.md` (`298cc44`) · `B_ISOLATION_BASELINE_REPORT.md` (`8bdb981`)
**Outside this set:** F (mixed-book control, rollout step 4, not run) · E (blocked on E2-1) · D (`OFF (volume)`)

No expectancy, PF, win-rate or edge statement is made anywhere in this memo. Nothing here ranks the
tags as products; every number is a book-scoped engineering funnel.

---

## 1. Purpose

Three tag-owned books have now been measured on **one frozen window, one harness template, one
execution stack, with F7 live**: A (47 routes / 24 places / 23 fills), B (3 / 1 / 1) and C (1 / 1 / 1).
That closes doctrine goal **G1** (every story can trade) for A, B and C, and it makes the
*engineering* phase of isolation science **complete for those three tags** — not because more
measurement is impossible, but because the remaining questions are **rule questions, not
measurement questions**.

Three claims must be held apart, and this memo is where they stop being mixed:

| Claim | What the A/B/C baselines licence | What they do **not** licence |
|---|---|---|
| **Capability** | Each tag, given its own episodes and the frozen product path, completes → C3 → routes → places → fills to the stated counts | Any statement about how often it would win those episodes against another tag |
| **Upper bound** | The isolated funnel is the **ceiling** of that tag's mixed-book contribution | A mixed-book share, a portfolio total, or a "best tag" ranking |
| **Allocation** | Only a **mixed** run measures allocation (F owns one-shot episodes; A/C/B baselines deliberately remove that contest) | Any inference of allocation from isolated numbers, in either direction |

**Isolation is an upper bound, not a live share.** With no competitor, a tag wins windows it loses in
the mixed book; removing a competitor is not a neutral filter (doctrine §5.1). Every count below is
that tag's own capability and its ceiling — never its contribution.

---

## 2. Comparison table (all three: frozen 6m, F7 on, dual run bit-identical)

| Metric | **A** | **B** | **C** |
|---|---:|---:|---:|
| Book (admission) | A on all 4 tiers (A is in `_DAY_TRIGGERS` **and** `_TIER_ADF`) | DAY only `(B,)`; mid tiers empty | DAY only `(C,)`; mid tiers empty |
| Armed POIs | **286** | **286** | **286** |
| Completions | **120** (66 POIs) | **16** (16 POIs) | **2** (2 POIs) |
| Completions per 100 armed POIs | **42.0** | **5.6** | **0.7** |
| — C3 `not_in_between` rejects | **73** (60.8 % of completions) | **13** (81.3 %) | **1** (50.0 %) |
| **Routes** (menu winners) | **47** | **3** | **1** |
| — ONE-STORY intake drops | **18** | **2** | **0** |
| Menu claims | **29** | **1** | **1** |
| — accepted / window-expired | **24 / 5** | **1 / 0** | **1 / 0** |
| **Placed** | **24** | **1** | **1** |
| **Fills** | **23** | **1** | **1** |
| Unfilled placements | **1** | **0** | **0** |
| Routes → fills | **23 / 47 (48.9 %)** | **1 / 3 (33.3 %)** | **1 / 1 (100 %)** |
| Session blocks (pre-F7 → post-F7) | **6 → 0** | **0 → 0** | **0 → 0** |
| `menu_resubmitted` / `menu_expired_unplaced` | **0 / 5** | **0 / 0** | **0 / 0** |
| Hard-block evictions | 0 | 0 | 0 |
| Other blocks | 1 (`skip_place_far_from_zone` → R9) | 0 | 0 |
| Determinism | dual run identical | dual run identical | dual run identical |

**Arithmetic closes on every seam in all three books** (`completions = C3 + routes`;
`routes = ONE-STORY + claims`; `claims = accepted + expired`; `accepted = placed = fills + unfilled`).

### 2.1 One comparability caveat, disclosed rather than smoothed

The **episode ledger is not the same population across tags**: A's book opened **458** one-shot
episodes (`episodes_opened = 458`, 393 expired / 47 won / 18 active), while B's and C's opened
**652** (DAY 41 / H4 71 / H1 146 / M15 394). All three registered the same 286 armed POIs, so this is
a **composition difference inside the engine, not a data difference**, and A's harness does not export
a per-tier episode ledger (`EPISODES` is absent from its summary; B/C write `episodes.csv`).

Consequences, applied throughout this memo:

- **Do not compare "episode expiry rates" across tags.** A's 85.8 % is 393/458 in **A's** population;
  B/C's figures are DAY-tier 41-window denominators. They are different quantities.
- **Do compare** armed-POI-normalised completion rates (all 286), C3 survival *within* a tag's own
  completions, and everything downstream of a route.
- The cause of 458 vs 652 is **not documented** in any current artefact. It needs a measured
  explanation before any tag-vs-tag episode-rate claim is made (see §8 Q7). It is recorded here as a
  gap, not explained away.

---

## 3. First zero by tag (named stage + implication)

| Tag | **FIRST ZERO** | Measured | What it means |
|---|---|---|---|
| **A** | **Pre-plan** — one-shot windows close with no A plan | **393 of 458** of A's own episodes (**85.8 %**) | A's binding constraint is trigger frequency + C3 geometry before any plan exists. Downstream of a plan A is healthy: 47 routes → 24 placed → 23 fills. |
| **B** | **C3 in-between** — completion close outside the POI body | **13 of 16** completions (**81.3 %**) | B's trigger is *not* rare (16 completions at one instant); it is **out-of-body**. The frozen C3 identity, not supply, decides B. |
| **C** | **Pre-plan** — no C completion at all | **39 of 41** DAY windows (**95.1 %**): 29 expired, 10 still open | C is genuinely scarce on XAUUSD D1→H1 (2 completions over 6m, one diagonal). Everything after C3 is clean (1 → 1 → 1). |

**Implication, stated once:** the three tags die at *different* stages, so **no single rule change
would fix them, and any single rule change would help one tag while distorting the other two**:

- Widening C3 would move **B** most (13 of its 16 completions), **A** substantially (73 of 120), and
  **C** almost not at all (1 of 2) — and it would break the locked meaning of a confirmation.
- Stretching the expiry window would mostly inflate **A**'s pre-plan count by re-opening windows,
  leaving **C**'s scarcity untouched (its 39 empty windows have no completion to hold).
- Softening ONE-STORY would only re-create duplicate orders for **A** (18) and **B** (2), and change
  **C** nothing (0).

That asymmetry is the strongest argument in the programme **against** global gate edits and **for**
per-tag policy work.

---

## 4. F7 across tags: one stressed path, two inert ones — and what that does to the erratum

| Tag | Pre-F7 session blocks | Post-F7 blocks | Rescued | Expired at window bound | Verdict |
|---|---:|---:|---|---|---|
| **A** | **6** | 0 | **3 filled** (`poi-003926`, `poi-006833`, `poi-012314`) | **3** (`poi-011682`, `poi-013832`, `poi-013339`) | F7 **stressed and partially effective** |
| **B** | 0 | 0 | — | — | F7 **inert** (all routes NY 19:00) |
| **C** | 0 | 0 | — | — | F7 **inert** (route London 09:00) |

**Only A exercises the session soft-hold path.** B and C confirm in-session, so they generated no
`BLOCK_SESSION`, no hold, no resubmit and no window-bound expiry. Their identical pre/post funnels
(bit-identical artefacts, only the `menu_accepted` counter path appearing) are therefore evidence
that **F7 changes nothing when it is not needed** — not evidence that F7 works.

**Erratum scope (important).** The 3/6-vs-6/6 question in `F7_RESUBMIT_IMPLEMENTATION_NOTE.md` is a
statement about **the product-path rescue rate of blocked instants**. B and C had zero blocked
instants, so they can neither corroborate nor contradict 3/6; the erratum remains **adjudicable on A
alone** and must not be averaged, pooled or "cross-validated" with B/C. Likewise, the one-bar
deferral that cost A `poi-001020` and `poi-002374` **did not fire in B or C** — that makes the
deferral **untested** outside A, not proven neutral.

> **Erratum (2026-12-03, O3 implemented) — mechanism and attribution.** Two statements above are
> superseded. (1) The three "expired at window bound" routes were **inside** their bar-counted window;
> they died on the wall-clock deadline stamp, not on the window (A‑P1 §2). (2) `poi-001020` and
> `poi-002374` were not cost by the one-bar deferral either — their stamp was 1 h early and expired
> them on the first resubmit bar, in-session. With the stamp removed (bar index only) all five place,
> three fill, while **B/C stay bit-identical** — which is the identity this section's argument relies
> on. See `O3_ONE_CLOCK_IMPLEMENTATION_NOTE.md` (§4.1, §4.2, §6). The **3/6** figure is unchanged as history.

---

## 5. What NOT to do

1. **No global C3 widening.** C3 is `LOCKED_DECISIONS` §25 (frozen identity F-9). It removes 60.8 % of
   A's completions, 81.3 % of B's and 50 % of C's; reopening it would manufacture routes for all three
   and destroy comparability with every prior measurement.
2. **No global expiry stretch.** `MENU_EXPIRY_BARS = 20` from `sweep_index` (F-5) is the one-shot
   identity. Extending it would inflate A's pre-plan denominator and silently change what "one-shot"
   means for B and C.
3. **No mixed-book-as-truth.** M-LEGACY measures *allocation*, not capability. Quoting a mixed funnel
   as a tag's ability (or an isolated funnel as its share) is the exact error the doctrine exists to
   stop.
4. **No summing isolated books.** 47 + 3 + 1 routes is **not** a portfolio total. Two books can target
   the same level; summation hides precisely the collisions that matter (§7).
5. **No cross-tag ranking by fill count.** 23 vs 1 vs 1 is a funnel description of three different
   patterns on one window, not a verdict on which tag should ship.
6. **No per-tag gate edits disguised as policy.** A session allow-list or an admission narrowing is
   policy and must be pre-registered; a threshold or C3 change is a bug fix in disguise and is banned.
7. **No B4/B5 resolution by inference.** The B baseline reproduces B4's upper bound; it does not
   adjudicate B4, and nothing here authorises B5.

---

## 6. Authorised next experiments by tag (with the gate each needs)

| Tag | Experiment | Gate | Status today |
|---|---|---|---|
| **A** | **A-P1** route-level F7 forensics (export per-route `window_end_ts` + true submission instant) | none — harness-only, no `04_SRC` | **Unblocked, cheapest** |
| **A** | **A-P4** session allow-list variants | pre-registration on same 6m + A-P0 control | Pre-registrable |
| **A** | **A-P6** admission-set narrowing (narrowing only) | pre-registration | Pre-registrable |
| **A** | **A-P8** spread/cost scenario (non-zero spread input) | pre-registration, separate control run | Pre-registrable |
| **A** | **A-P2** window-end-in-gap policy | **Architect design lock** (`A_POLICY_MATRIX_V0` L-2) | **Blocked — rule question, no values** |
| **A** | **A-P3** same-bar submission (deferral) | **design lock** (L-3) | Blocked |
| **A** | **A-P5** per-book risk split | **design lock** (L-5, doctrine Q1) | Blocked |
| **A** | **A-P7** cross-book duplicate policy | **design lock + M-PORTFOLIO** (L-7) | Blocked |
| **B** | **B4 wording ruling** (defer product B; correct "signal-only by construction") | Architect ruling — documentary, no code | **Pending** |
| **B** | B1/B2/B3 (re-anchor / containment / band-intersection) | **killed by measured geometry** — do not re-run | Closed |
| **B** | B5 (zone-owned plan = new trade definition) | **new design task**, not authorised | Blocked |
| **C** | **C2** mid-tier C injection (counterfactual) | **design lock** — tier-map change, not a baseline | Blocked |
| **C** | C matrix v0 | not written | Not started |
| **F** | **Control isolation run** (mixed-book upper bound) | **Architect authorisation** (rollout step 4) | **Not authorised** |
| **E** | E Hybrid design | **E2-1 ruling** | Blocked |

**Rule:** nothing above runs without its gate. There is no authorised way to "just try" a variant —
that is what the matrix and design locks exist to prevent.

---

## 7. Portfolio / sub-bot implications (when the mixed book is still useful)

Isolation answered *capability*. It deliberately cannot answer *coexistence*, and the three baselines
contain direct evidence that coexistence is non-trivial:

- **A, B and C each route into the same D1 POI population.** B's only C3-valid zone (4153.465–4217.995)
  is the class **F** owns in the mixed book; C's only C3-valid POI is the one F wins **145 bars
  earlier** in the mixed book. These are allocation collisions, not independent books.
- Therefore **M-PORTFOLIO needs a declared claim policy before it can be measured** (doctrine Q4):
  record-only in research, and any suppression rule must be something other than "first to complete",
  which would simply recreate one-shot ordering across books.

**Where the mixed book stays useful — and must stay:**

1. **As the frozen control (M-LEGACY).** It is the only measure of what the programme actually ships
   today, and it is the reference against which isolation deltas are read.
2. **As the allocation measurement.** Cross-book collisions (`duplicate_story_cross_book`,
   `CrossBookPlanRegistry`) are only observable in a shared book.
3. **As the pre-portfolio baseline** for any later policy (equal-split risk, per-level single-order
   cap, priority rule) — each of which changes the product and needs its own design lock.

**What is still missing before a portfolio claim could be made:** the F control book (rollout step 4)
and an authorised M-PORTFOLIO design. Until both exist, "run A+B+C together" is not a measurable
configuration — it is an implementation decision with unmeasured collisions.

---

## 8. Open Architect decisions

| ID | Decision | Why it matters | Current state |
|---|---|---|---|
| **D1** | **A-P2 — window-end-in-gap policy:** may a session-held candidate place after `window_end_ts` at session open? | It is the only measured F7 residual (3 of 6) and it gates the erratum's resolution | **Blocked — design lock, no values** |
| **D2** | **A-P3 — same-bar submission / one-bar deferral:** keep as designed, or allow same-bar submission for candidates queued before their window end? | Cost A one fill (`poi-002374`) and one placement (`poi-001020`); untested for B/C | Blocked — design lock |
| **D3** | **Erratum:** accept **3/6** (product path) as operative and annotate the F7 note, or commission the window-bound-aware replay? | Every artefact currently quotes 3/6 with a qualifier | **PENDING** (baseline Q1) |
| **D4** | **B4 wording:** does B4 stand with "signal-only **in the mixed product book** by F/one-shot allocation"? | B's funnel is stable and reproduced; the claim is what is unresolved | **PENDING** |
| **D5** | **E2-1 / E Hybrid:** accept E2-1 (episode-anchored attachment, no amendment) or commission an E redesign | E cannot be baselined until ruled; it is the last unmeasured tag | **PENDING** |
| **D6** | **F control isolation run:** authorise the mixed-book control (rollout step 4)? | Without it there is no upper-bound reference for portfolio work | **Not authorised** |
| **D7** | **Risk split (doctrine Q1):** equal split, one shared budget with priority, or per-book notional caps? | Determines whether two books can size the same level twice | Unresolved |
| **D8** | **Episode-ledger gap:** should A's harness export a per-tier episode ledger (and the 458-vs-652 difference be explained) before any tag-vs-tag episode-rate statement? | Currently the three books are **not** comparable on episode rates (§2.1) | **New — recommended harness-only** |

---

## 9. Recommended sequence (design picks, not more undirected runs)

The measurement phase for A/B/C is finished. What remains is decision work, so the sequence is
ordered by *what unblocks the most with the least new compute*:

1. **A-P2 design lock** (D1). It is the only *measured* residual in the programme, it converts the
   F7 erratum from a bookkeeping dispute into a normative answer, and it needs no run to rule.
2. **B4 wording ruling** (D4). Documentary and cheap; it closes B's open claim without a run and
   keeps the scorecard honest.
3. **E2-1 ruling, then E Hybrid design** (D5). The last unmeasured tag; nothing else in the programme
   is blocked by it, but nothing can baseline E until it is decided.
4. **F control isolation run** (D6), once authorised. It supplies the mixed-book upper bound needed to
   interpret every isolation delta and to frame any portfolio policy.
5. **M-PORTFOLIO design lock** (Q4/D7) — only after 1–4, because a portfolio measured before its
   claim policy exists would produce collisions without a rule to attribute them to.

**Alongside step 1, the only cheap evidence work worth doing:**

- **A-P1** (harness-only F7 forensics: per-route `window_end_ts` + true submission instant) — makes
  A-P2's residual per-route provable instead of mechanism-inferred.
- **D8** episode-ledger export — makes A/B/C rates genuinely comparable before anyone quotes them
  side by side.

**Explicitly not recommended:** any further undirected tag run, any global gate edit, any "try the
variant and see" session, and any portfolio simulation built by summing these three books.

---

## 10. Status block

```
SYNTHESIS_STATUS: PASS        (docs only; synthesis of A/B/C baselines already on main)
LOGIC_CHANGED: NO
CODE_CHANGED: NO
04_SRC: untouched          locked_constants: untouched          RUNS: none
SET: A (47/24/23) · B (3/1/1) · C (1/1/1) — same frozen 6m, F7 on, dual run identical
FIRST ZERO: A pre-plan (393/458) · B C3 in-between (13/16) · C pre-plan (39/41 DAY)
F7: only A stressed session path (6 -> 0, product-path rescue 3 of 6, 3 window-expired); B/C inert
COMPARABILITY CAVEAT: episode populations differ (A 458 vs B/C 652), cause undocumented -> no cross-tag episode-rate claims
OUTSIDE SET: F control (not authorised) · E (E2-1 pending) · D (OFF volume)
NEXT_READY: A-P2 design lock OR E Hybrid design OR F control isolation run
```
