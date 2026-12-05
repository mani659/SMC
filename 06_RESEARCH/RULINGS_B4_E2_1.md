# RULING BATCH — B4 WORDING + E2-1 E CHAPTER (DOCS ONLY)

**Date:** 2026-12-05
**SHA at ruling:** `6aced4ee3d1b8e0219f86f6628b6f73a0ae458a7` (main, = R7-O1 commit)
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** · **`locked_constants.py` diff empty** · **no runs**
**Authority:** Lead Architect, *RULING BATCH — B4 + E2-1 (DOCS ONLY)*.
**Closes:** synthesis D4 (B4 wording, `ISOLATION_SYNTHESIS_A_B_C.md` §8) and D5 (E2-1 / E Hybrid).
**Upstream:** `BRANCH_B_DESIGN_LOCK.md` §5 (B4), `B_ISOLATION_BASELINE_REPORT.md` §8.3 / §10 Q1,
`E2_EPISODE_CHRONOLOGY_DESIGN.md` (`RECOMMENDED_OPTION: E2-1`), `SUB_BOT_OPERATING_MODEL.md`
(rollout `A -> C -> B -> F control -> E`).

```
RULINGS_STATUS: PASS
B4: CLOSED
E2-1: CLOSED
CODE_CHANGED: NO
```

---

## 1. Why these two, and why now

Both are **claim** questions, not measurement questions. A/B/C isolation is finished and
deterministic; the two items still generating wording uncertainty were:

- **B4** — what a scorecard or report is allowed to say about B's three routes and one fill,
  given that isolation proves a mechanical path, not an economic one.
- **E2-1** — whether E's absence from the A/B/C window counts against E, and what the next
  E step is (a design lock, not a code change).

Neither ruling creates work. Both remove a way of writing something wrong.

---

## 2. B4 — RULING (CLOSED)

### 2.1 The rule

> **B4 — wording / scorecard language for Trigger B isolation.**
> B isolation remains an **engineering upper-bound proof only**. Published language **MUST NOT**
> imply portfolio share, expectancy, or mixed-book contribution from B's 3 routes / 1 fill.
> Scorecards may show B funnel counts with the banner **"isolation / diagnostic — not edge"**.
> No code change. No C3 change.

### 2.2 What this settles

| Question | Ruling |
|---|---|
| Does the B isolation baseline resolve B4? | Yes, as a **wording** closure. B4 is closed by this ruling, not by the run's numbers. |
| Is B a live, filling product branch? | **No claim either way is permitted from isolation.** B is implemented and routable in principle; the 6m mixed product book produces no B route. |
| May B's `3 / 1 / 1` be read as contribution? | **No.** It is an engineering upper bound on what the branch can do alone, not a share, not a rate, not a comparison. |
| What may a scorecard show? | The funnel counts (routes / places / fills) **with** the banner `isolation / diagnostic — not edge`. |
| Is B5 authorised? | **No.** A routable B would be a new trade definition with its own design lock and window. |
| Does anything in code change? | **No.** `_DAY_TRIGGERS`, `_TIER_ADF`, `PRODUCT_MENU_TIERS`, C3, `in_between.py`, zone band, sessions, EQH, risk, execution untouched. |

### 2.3 Permitted and forbidden sentences

**Permitted**

- "B-owned isolation funnel, 6m: 3 routes / 1 place / 1 fill — isolation / diagnostic, not edge."
- "B is routable on H1 in principle; the frozen 6m mixed product book yields no B route."
- "The B path is mechanically closed at the branch definition, not by an execution defect."

**Forbidden**

- Any figure expressing B's share of a mixed book, or a mixed-book contribution.
- Any expectancy, PF, win-rate, R-multiple or "edge" statement derived from `3 / 1 / 1`.
- Cross-tag ranking or "B is better/worse than A/C" claims.
- "B is live", "B trades", "B is validated" without the isolation banner and the mixed-book
  qualifier.
- Any statement that B5 has been decided, commissioned or is unnecessary *because of* this run.

### 2.4 Effect on existing artefacts

- `FULL_BOOK_ENGINEERING_SCORECARD.md` stays **FROZEN** and unchanged; its B row
  (`ROUTED_WITH_FILLS (B-owned 6m) / ARCHITECT_REOPEN`) is now read **through** this ruling:
  the `B-owned 6m` half is the isolation statement, the `ARCHITECT_REOPEN` half is closed as
  wording by §2.1, not reopened as a branch question.
- `B_ISOLATION_BASELINE_REPORT.md` §8.3 and its `B4_CLAIMED_RESOLVED: NO` line become
  historical; §10 Q1 is answered here and needs no further adjudication.
- No other report is edited by this round.

---

## 3. E2-1 — RULING (CLOSED)

### 3.1 The rule

> **E2-1 — E chapter status.**
> E remains **OUTSIDE the isolation set** until an explicit **E Hybrid** (or successor) design
> lock is **accepted and measured**. Do **NOT** treat missing E routes on the A/B/C window as a
> failure of E. Next E work **requires a design lock first**; no silent enable in the mixed book.

### 3.2 What this settles

| Question | Ruling |
|---|---|
| Has E2-1 been accepted as a code change? | **No.** E2-1 was a *design* recommendation; this ruling closes the *chapter question*, not the design. E stays `DARK_IN_WINDOW` as shipped. |
| Is E's zero-route result on the 6m window a failure? | **No.** The window is not an E test. A `DARK_IN_WINDOW` tag cannot fail a measurement it was never in. |
| Is E in the isolation set? | **No — outside it** until an E Hybrid (or successor) design lock is accepted **and** measured. |
| Can E be switched on to see what happens? | **No.** No silent enable, no mixed-book trial, no "just to check" run. |
| What is the next E step? | An **E Hybrid design lock**, authored as a design note with options, lookahead analysis and acceptance tests — then architect acceptance, then measurement. |
| Does E2-1 change code? | **No.** `locked_constants.py`, `_DAY_TRIGGERS`, `_TIER_ADF`, EQH 4.5, RSI 14, zone band, C3, E1A, F7, session / ONE-STORY / risk all untouched. |

### 3.3 What "E Hybrid" means here (scope guard, not a design)

The ruling fixes only the **precondition**, not the design. An E Hybrid design lock may consider
any attachment rule (episode-anchored, alternative anchor, product-OFF with a successor story),
but it must state its window, its lookahead argument, its acceptance tests and its non-goals
before any run is authorised. Nothing in this document selects among them.

### 3.4 Bans carried forward unchanged

- No EQH / RSI threshold movement, no lookback widening, no C3 change to make E fire.
- No carry-forward / arm-bar re-dating that stretches §24's expiry window (the rejected E2-3 / E2-4 class).
- No mixed-book enable, no summing E into a portfolio statement.
- No cross-tag episode-rate comparison until D8 (episode-ledger export) exists.

---

## 4. Explicit non-goals (this round)

1. **No code.** No `04_SRC` edit, no test edit, no harness edit, no script, no run.
2. **No constant edits.** `locked_constants.py` diff must stay empty.
3. **No threshold search.** Neither ruling authorises a value search of any kind.
4. **No B5 proposal**, no B definition change, no tier admission change.
5. **No E design content**: this ruling does not choose an E Hybrid option, pick an anchor or
   pre-approve a window.
6. **No scorecard rewrite.** The FROZEN scorecard is read through §2.1; it is not edited here.
7. **No edge / PF / expectancy / win-rate claim**, for any tag, in any form.
8. **No mixed-book truth**, no summing isolated books, no cross-tag ranking.
9. **No F control authorisation** and no M-PORTFOLIO movement — both stay where they are.

---

## 5. What is still open

| ID | Item | State after this ruling |
|---|---|---|
| **D3** | F7 rescue-rate erratum remainder (3/6 operative, note annotation) | **Open** — bookkeeping, no run |
| **D6** | F control isolation run (rollout step 4) | **Not authorised** — needs explicit Architect authorisation |
| **D7** | Risk split (doctrine Q1: equal split / shared budget with priority / per-book caps) | **Unresolved** |
| **D8** | Episode-ledger export (A per-tier ledger; the 458-vs-652 gap) | **Open** — harness-only, recommended |
| — | Costed A diagnostic | **Not commissioned** — would be a new design lock |
| — | E Hybrid design lock | **Next E step**, not yet authored |
| — | A-P2 / A-P3 design locks, mid-tier C2 question | Unchanged by this round |

---

## 6. Status block

```
RULINGS_STATUS: PASS            (docs only; no 04_SRC, no constant, no run)
DATE: 2026-12-05
SHA_AT_RULING: 6aced4ee3d1b8e0219f86f6628b6f73a0ae458a7
B4: CLOSED                      (engineering upper-bound only; banner "isolation / diagnostic - not edge")
E2_1: CLOSED                    (E outside the isolation set until an E Hybrid design lock is accepted + measured)
LOGIC_CHANGED: NO
CODE_CHANGED: NO
LOCKED_CONSTANTS_DIFF: EMPTY
NEXT_READY: F control isolation | E Hybrid design | costed A diagnostic | idle
```
