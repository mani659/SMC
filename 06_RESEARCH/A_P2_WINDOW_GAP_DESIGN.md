# A-P2 DESIGN LOCK — MENU ONE-SHOT WINDOW vs SESSION GAP

**Date:** 2026-12-02
**Authority:** Lead Architect — *A-P2 DESIGN LOCK — MENU/ONE-SHOT WINDOW vs SESSION GAP*
**Status:** DESIGN ONLY — **NEEDS ARCHITECT RULING** (O0 vs O3)
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** · no `04_SRC` edit · `locked_constants.py` untouched · **no strategy run**
**Inputs:** `A_ISOLATION_BASELINE_REPORT.md` §5 · `A_POLICY_MATRIX_V0.md` (L-2, F-5) · `F7_RESUBMIT_IMPLEMENTATION_NOTE.md` · `ISOLATION_SYNTHESIS_A_B_C.md` §4 · `SUB_BOT_OPERATING_MODEL.md` §5.1
**Code read (not modified):** `product_menu_mtf.py:97,788-802,895-903` · `pipeline_adapter.py:572-600,652-700` · `session_filter.py` · `trigger_expiry.py` · `fill_regime_policy.py:111-140` · `backtest/runner.py:546-570`
**Measurement performed for this memo:** read-only replay of the detection series (H1/H4/M15 resampled from `07_DATA/XAUUSD_M1.parquet`, warm-up 2025-05-01) to locate each sweep bar and the close of the bar at `sweep_index + 20`; plus M5 closes at the named instants. No engine run, no order, no fill.

---

## 1. Problem statement — exact measured facts

### 1.1 The three routes

All three are A routes that confirmed inside the **20:00–24:00 UTC** no-session gap and were
`menu_expired_unplaced`. Times are UTC; `routes.csv` (`a_isolation_baseline/run1`) supplies sweep,
confirmation, tier and geometry; the window arithmetic is measured in this memo.

| POI | Tier | Sweep bar | Confirmed | Geometric window end (close of bar `sweep_index+20`) | Deadline actually stamped | Next allowed bar |
|---|---|---|---|---:|---|---|
| `poi-011682` | H1 | 2025-10-10 19:00 (Fri) | **2025-10-12 22:15** (Sun) | **2025-10-13 17:00** (Mon) | **2025-10-11 16:00** (Sat) | 2025-10-13 00:00 |
| `poi-013832` | M15 | 2025-11-14 18:30 (Fri) | **2025-11-16 23:05** (Sun) | **2025-11-17 00:45** (Mon) | **2025-11-14 23:45** (Fri) | 2025-11-17 00:00 |
| `poi-013339` | H4 | 2025-11-14 08:00 (Fri) | **2025-11-18 20:15** (Tue) | **2025-11-19 16:00** (Wed) | **2025-11-17 20:00** (Mon) | 2025-11-19 00:00 |

### 1.2 The correction this memo must make (fail-loud)

`A_ISOLATION_BASELINE_REPORT.md` §5.2 and `ISOLATION_SYNTHESIS_A_B_C.md` §4 say these three expired
because **"their one-shot window closed inside the off-session gap"**. That mechanism statement is
**not supported by the measurement above**, and this memo supersedes it:

- **In all three cases the confirmation was inside the frozen window** — it closed before the close of
  the detection bar at `sweep_index + 20` (`poi-013832` by 2 h 0 m of calendar time; `poi-011682` by
  18 h 45 m; `poi-013339` by 1 d 19 h 45 m). That is why `_route_for`'s `end_ts` bisect admitted them
  at all. F-5's bar-counted window had **not** closed.
- What had already passed is the **deadline stamp**: `MenuWinner.window_end_ts` is `None` while the
  window's last detection bar is still open, so `product_menu_mtf._window_end_ts` falls back to
  `sweep_close_ts + expiry_bars × detection_tf.minutes` (and `pipeline_adapter._menu_deadline` repeats
  the same fallback) — **a wall-clock span that ignores weekend/holiday closures**.
- `_resubmit_menu_pending` checks `now > deadline` **before** it checks the session, so each candidate
  expired on the **first bar after it was queued**, not at session open.

So the residual is not "a window that ended in the gap". It is a **disagreement between two clocks the
code already carries**: the window's *bar index* (F-5, frozen, authoritative for eligibility) and a
*wall-clock timestamp* invented for the retry deadline when the index clock has not yet materialised.
The session gap is the occasion, not the cause — any market closure long enough to separate the two
(weekends, holidays) produces the same mismatch, in-session or not.

**Consequence for the record.** The 3/6 figure stands as measured, but its stated *mechanism* must be
corrected in the two artefacts named above, and no future A-P2 argument may cite "window closed in the
gap" as established. §8 sets out how the erratum is quoted until that correction lands.

### 1.3 Why this is not a comfort finding

At confirmation the plans were fresh (entry ≈ market: −0.29 / +2.40 / +0.06 against SL distances of
23.07 / 10.14 / 10.23). At the next allowed bar the same plans had aged:

| POI | Side | Entry | Market at confirm | Market at next allowed bar | Drift / SL distance | Stop already through at open |
|---|---|---|---:|---:|---:|---|
| `poi-011682` | long | 4021.075 | 4021.365 | 4032.248 | −48.4 % (price 11.17 above entry) | no |
| `poi-013832` | short | 4078.849 | 4076.445 | 4092.978 | **−139.3 %** (price 4.0 **through** its 4088.991 stop) | **yes** |
| `poi-013339` | short | 4073.375 | 4073.315 | 4073.395 | −0.2 % | no (later, inside the window) |

One of three would therefore be submitted with its stop already violated. The existing **R7 guard**
(`zone_place_allowed`, market within the `ZONE_REFINEMENT_ATR` band of the zone; `runner.py:546-570`)
is the composition control for exactly this: it skips placement and arms one R9 intent. Whether each
route passes R7 cannot be settled here (the zone band is not in `routes.csv`) — that is A-P1's export,
not an inference for this memo.

---

## 2. Current semantics (three clocks, one seam)

| Clock | Rule as implemented (frozen unless stated) | Owner |
|---|---|---|
| **A. One-shot window** | 20 **detection-TF** bars from `episode.sweep_index` (`MENU_EXPIRY_BARS`, F-5). Eligibility is decided by **bar index**: `_route_for` bounds confirmations under `end_ts = _window_end_ts(episode)`; `None` while that bar is still open. | `product_menu_mtf.py:97,788-802,835-841,895-903` |
| **B. Session allow-list** | ASIA 00:00–07:00, LONDON 07:00–13:00, NY 13:00–20:00 UTC; **20:00–24:00 belongs to no session** and neither do weekends. `is_allowed_session` is the only gate; the allow-list itself is caller configuration. | `session_filter.py` (F-1) |
| **C. F7 soft hold** | Session block only is soft. A queued winner waits in `_menu_pending`; `_resubmit_menu_pending` runs **every bar**, expires on `now > deadline`, then skips submission while outside session, then submits at the first allowed bar. Any other block evicts and releases the claim. | `pipeline_adapter.py:652-700` |

**The seam.** Clock C needs a *timestamp* for clock A, but A is an *index*. When A's last bar is open,
the code substitutes a wall-clock estimate (B-style arithmetic over a calendar that contains closures).
That estimate is the thing that expired these routes. Everything else — session hold, window
eligibility, one-shot consumption — behaved exactly as specified.

Two further clocks bound what a rescue could achieve (unchanged, cited only):
the **§23 unfilled-order expiry** (M5 12 / M1 30 bars, F-7) starts once an order rests, so a deferred
placement lives on borrowed bar-count too; and **R9** consumes a skipped placement as an intent with
its own re-entry clock.

---

## 3. Options

| ID | Option | What changes | What does **not** change |
|---|---|---|---|
| **O0** | **Keep as is.** Document the 3-route residual as a known consequence of the wall-clock deadline; quote 3/6 with that mechanism. | Nothing. | Everything. |
| **O1** | **Defer the deadline to the next session open, once.** A candidate held across a closed market gets exactly one submission attempt at the first allowed bar, even though its stamped deadline has passed. | The retry deadline becomes `max(stamp, next allowed bar)` for the first attempt; one deferral per route, never chained. | The 20-bar window length; the session hours; the eligibility rule. |
| **O2** | **Extend the hold only; never extend the menu/one-shot clock.** The pending entry may survive the gap, but the window's own bound decides. | Wording/definition only: hold ≠ extension. | Everything measurable — these three still expire, because their *stamp* is already past. |
| **O3** | **One clock: stop inventing a deadline.** The bar-counted bound is the only authority. When `_window_end_ts` is `None` because the last detection bar is open, carry the **index bound** (`sweep_index + 20`) and re-derive the timestamp at resubmit from closed detection bars; expire only when the bar count is exhausted, never on an estimated clock. | The deadline *source* (index, not wall-clock). The window itself is **restored to F-5**, not extended: these three were legal under F-5 and remain legal. | The 20-bar length; session hours; C3; the soft-block scope; consumption. |

O3 is the non-numeric structural option the prompt allows (O3 rather than a fourth "O4"): it changes no
threshold, no length, no hour — it removes a fabricated timestamp. O2 is retained because it is the
cleanest statement of the doctrine's intent even though its measured effect equals O0.

---

## 4. Option-by-option assessment

| Criterion | **O0** | **O1** | **O2** | **O3** |
|---|---|---|---|---|
| **Lookahead risk** | none | none if "next allowed bar" is read from the session clock (known in advance) — but the *submission* uses the bar's close, as every placement does | none | none: re-deriving `window_end_ts` reads only **closed** detection bars whose index ≤ `sweep_index + 20` |
| **Spray / re-entry risk** | none | one deferral per route, but it creates a new class: "placed after its window"; if later generalised it invites chaining (defer → gap → defer) | none | none: identical consumption; the same one pending candidate per episode, one submission attempt per bar |
| **B / C impact** | none (they had 0 gap confirmations) | none expected, but they would inherit a widened rule they never needed | none | **none expected and testable**: B/C funnels must stay bit-identical (`3/1/1`, `1/1/1`) |
| **Interaction with F7 soft path** | unchanged | unchanged in scope (session only) but the hold now outlives the window | makes the existing split explicit | unchanged scope; only the deadline source moves. Hard blocks still evict |
| **Staleness at submission** | plan dies (no exposure) | **measured hazard**: 1 of 3 arrives with price 4.0 through its stop; R7 would have to catch it | plan dies | same exposure as O1, **mitigated by the guard that already exists** (R7 → R9), and bounded by §23 order expiry once resting |
| **Testability** | trivial (current state) | medium: 3 named routes + "no chaining" test + full regression | trivial (no behaviour change) | **high**: the same 3 routes give a per-route pass/fail, and the change is separable from the window rule it claims not to touch |
| **Precedent set** | "a stamp may contradict the rule it encodes" | "the window may be extended by the session clock" (a new product definition) | "hold ≠ extension" (definitional) | "the index clock is authoritative; estimates are never deadlines" |
| **Reversibility** | — | needs a new ruling to undo a placed-after-window class | — | small, local: one function's source of truth |
| **Cost to the record** | every future gap residual is explained by a mis-stamp, not by policy | the 47-route A baseline is no longer comparable to a post-O1 run without re-baselining | none | A's funnel changes (these three can place); B/C must be re-run to prove no change |

**Reading the table.** O1 and O3 look similar in outcome (both submit at 00:00) but are opposite in
*claim*: O1 says "the frozen window may be extended by the session clock"; O3 says "the frozen window was
never closed — the deadline was wrong". Only one of those can be true of the same code, and §1.1 shows
which: the confirmations were inside F-5's own bound. O1 therefore buys the same three submissions at
the price of redefining the one-shot window for every tag, which is why it is the option to reject first.

---

## 5. Recommendation

**Recommended: O3 — one clock, no invented deadline — subject to an Architect ruling that the
wall-clock fallback was an implementation convenience, not policy.**

Rationale, in order of weight:

1. **It restores the frozen rule instead of overriding it.** F-5 defines the window by detection-bar
   count. O3 makes the retry deadline obey the same rule. No length, hour, threshold or tier moves.
2. **It explains all three losses with one cause**, and that cause is inside the engine, not in the
   session calendar: the deadline is the only quantity in the chain that is an estimate.
3. **It is lookahead-safe by construction** — the index bound is known when the episode opens; the
   timestamp is only ever re-derived from bars that have already closed.
4. **It leaves the composition guards in charge of staleness.** R7 already refuses to place when the
   market has left the zone band; §23 already bounds a resting order's life. O3 hands the stale
   candidates to those rules instead of inventing a new one.
5. **It is falsifiable.** If O3 is right, the three routes submit at their first allowed bar and the
   rest of A's funnel is unchanged except through R7/§23; B and C must stay bit-identical. If any of
   that fails, O3 is wrong and O0 stands.

**If the Architect rules the wall-clock stamp normative, O0 is correct** and the residual must be
documented as designed behaviour — in which case O2's wording ("hold never extends the clock") should
be adopted as the definitional statement, and A-P2 closes as a documented non-defect.

**O1 is not recommended.** It redefines the one-shot window for all tags to recover three routes, and
its headline effect (placements at 00:00) is largely absorbed by R7 anyway.

This memo does **not** choose. `RECOMMENDED_OPTION: O3` is an engineering recommendation; the ruling
required is *defect or policy*, which is the Architect's alone.

---

## 6. Acceptance tests (behavioural — if O3 is accepted later; no constants)

To be implemented as behaviour, not as a value search. Each test names the observable, not a threshold.

1. **Gap hold survives to the first allowed bar.** For `poi-011682`, `poi-013832`, `poi-013339` (6m
   replay), the candidate is still pending after its confirmation bar and is submitted on the first
   allowed bar of its session; `menu_expired_unplaced` does **not** increment for them.
2. **No early expiry on an estimate.** A candidate whose bar-counted window is still open is never
   expired, whatever the wall clock says (unit test: `window_end_ts is None` ⇒ no deadline comparison).
3. **Negative control — exhausted windows still die.** A candidate confirmed after its 20th detection
   bar has closed expires immediately and is never submitted (`poi-001020`, `poi-002374` remain
   expired unless a *separate* ruling changes the deferral).
4. **No lookahead.** Every submission bar index is ≥ its confirmation bar index; no branch of the
   deadline derivation reads a bar whose close is after `now`.
5. **One attempt chain.** At most one pending entry per route; `menu_resubmitted` counts attempts, and
   no route id ever produces two orders.
6. **R7 stays authoritative.** A held candidate whose market is outside the zone band is still
   `skip_place_far_from_zone` and arms exactly one R9 intent — O3 must not place a stale plan.
7. **Soft scope unchanged.** A synthetic non-session block (spread, news, same-level, sweep) still
   evicts and releases the claim; only `BLOCK_SESSION` holds.
8. **Accounting closes.** `completions = C3 + routes`; `routes = ONE-STORY + claims`;
   `claims = accepted + expired`; `accepted = placed = fills + unfilled` — on the re-measured book.
9. **No collateral.** B and C 6m re-runs produce **bit-identical** artefacts (`3/1/1`, `1/1/1`); A's
   detection/C3/routing stages are unchanged (only the placement seam may move).
10. **Determinism.** Dual run, normalised `summary.json` equal and artefact SHA-256 equal.

Passing all ten is the definition of "O3 implemented"; anything less is a different option wearing O3's
name.

---

## 7. Explicit non-goals

1. **No `MENU_EXPIRY_BARS` change** (stays 20 detection bars, F-5) and no re-anchoring of the window.
2. **No session-hour change** (F-1); the 20:00–24:00 gap stays exactly where it is. O3 does not "add a
   session", it stops mis-measuring a window that spans a closed market.
3. **No global give-up widening**: `poi_give_up_bars()` stays 20 M5 bars from arm (F-6), §23 order
   expiry stays M5 12 / M1 30 (F-7).
4. **No C3, tier, trigger, ONE-STORY or risk-gate change**; `locked_constants.py` stays untouched.
5. **No numbers**: this design lock authorises no new expiry value, band, tolerance or timeout. O1's
   "once" is a rule shape, not a magnitude.
6. **No expectancy, PF, win-rate or edge statement** — §1.3 is geometry (distance), not outcome.
7. **No B/C/E/F policy change**; no mixed book; no portfolio summation.
8. **No implementation in this round** — no `04_SRC` edit, no harness edit, no run.

---

## 8. Erratum linkage — how each option affects the 3/6 vs 6/6 quotation

The two figures measure different things and must keep their qualifiers:

| Figure | What it measured | Status |
|---|---|---|
| **6 / 6** (`F7_RESUBMIT_IMPLEMENTATION_NOTE.md` §1/§5) | replay of the 6 blocked instants placed at 00:00 **without re-applying the menu window bound** | upper bound on the blocked instants; **never** a product-path rate |
| **3 / 6** (`A_ISOLATION_BASELINE_REPORT.md` §5.1) | full product path with F7 on, under the **wall-clock deadline stamp** | the operative product-path figure for the recorded build |

- **Under O0:** every artefact quotes **3/6** with the corrected mechanism ("expired by an estimated
  deadline that ignored market closure, not by the window's own bar count"), and the F7 note's §1 gets a
  one-line caveat that its replay omitted the menu bound. The erratum closes as **bookkeeping**, with no
  code reconciliation.
- **Under O3:** 3/6 remains the historical figure for the recorded build and is **not** rewritten. A
  measured post-O3 figure (not this memo) becomes the new operative number, and the note gains a second
  caveat: its replay also skipped the deferral and the R7 guard. The erratum then closes as **resolved by
  the rule change**, with the three-route delta as evidence.
- **Under O1:** 3/6 stays operative *and* the note's 6/6 becomes closer to the product path by
  construction — which is exactly why O1 is the weakest option for the record: it makes an old upper
  bound look like a measurement.
- **Under O2:** identical to O0 for quoting; the erratum is unaffected.

**Until a ruling exists**, the operative figure is **3/6** with the "product path" qualifier, and the
mechanism sentence in the two named artefacts is flagged as superseded by this memo (§1.2). A docs-only
correction round is listed in governance; it is not performed here because it edits files outside this
round's stage list.

---

## 9. Status block

```
AP2_DESIGN_STATUS: PASS        (design only; no code, no run, no constant)
DELIVERABLE: 06_RESEARCH/A_P2_WINDOW_GAP_DESIGN.md
QUESTION ASKED: may a session-held candidate place after its window closed at session open?
QUESTION ANSWERED BY MEASUREMENT: the window had NOT closed — the 3 confirmations were inside
  F-5's bar-counted bound; the deadline stamp (sweep close + wall-clock expiry) was already past,
  because it ignores weekend closure. Residual = deadline stamp, not window policy.
OPTIONS: O0 keep as-is · O1 defer deadline to next session open once · O2 extend hold only ·
  O3 one clock (no invented deadline; bar-count is authoritative)
RECOMMENDED_OPTION: O3  — subject to Architect ruling "defect or policy"
LOOKAHEAD: O3 safe (index bound; only closed bars re-read)
B/C IMPACT: none expected; bit-identical funnels required as a test
HAZARD MEASURED: 1 of 3 candidates arrives with price 4.0 through its stop; R7 remains the guard
LOGIC_CHANGED: NO    CODE_CHANGED: NO    04_SRC: untouched    locked_constants: untouched
RULE ERRATUM FLAGGED: baseline §5.2 + synthesis §4 mechanism sentence superseded (docs-only fix pending)
NEXT_READY: Architect accept/reject O0 vs O3 (then an implement prompt if O3 accepted)
```
