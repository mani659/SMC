# R7 STALE-PLAN DESIGN LOCK — should placement refuse an already-invalid plan?

**Status:** DESIGN ONLY. `LOGIC_CHANGED: NO`. No file under `04_SRC` was edited, no
constant was written, `locked_constants.py` diff is empty. Nothing here re-opens O3
(`O3_ONE_CLOCK_IMPLEMENTATION_NOTE.md`, commit `5d787f8`) — see §7.

**Question.** At the first allowed bar of the O3 rescue, `poi-013832` was placed with the
market already **5.65 points through its stop**, and the limit then filled. R7
(`zone_place_allowed`) admitted it. Should placement refuse a plan that is already invalid
against current market — and if so, by which rule?

The deliverable is a **ruling menu**, not a threshold. No option below proposes a number
that would have to enter `locked_constants.py`.

---

## 1. Facts — the one measured case

Sources are named per row; nothing is inferred silently. "Note" = O3 implementation note
§5, "CSV" = `06_RESEARCH/results/o3_one_clock/a_run2/{routes,orders,fills}.csv`
(gitignored, reproducible with `BRANCH_A_PROFILE=6m BRANCH_A_HINTS=1`).

| Field | Value | Source |
|---|---|---|
| POI / route | `poi-013832` / `poi-013832:A@195138` | CSV `routes.csv` |
| Side / detection / confirm TF / exec TF | **SHORT** / M15 / M15 / M1 | CSV |
| Sweep bar (t_sweep) | 2025-11-14 18:30 UTC (Fri) | CSV |
| Bar-counted window end | 2025-11-17 00:45 UTC, `sweep_index` 12996 + 20 bars | CSV `window_end_ts_bar` |
| Confirmation | 2025-11-16 23:05 UTC (Sun), `confirm_bar` 39029, session **none (gap)** | CSV |
| Placement | 2025-11-17 00:00 UTC, bar 39041, session **asia**, ticket **26**, `rest_bars` 48 | CSV `orders.csv` |
| Entry (resting limit) | **4078.849** | CSV |
| Stop / target | **4088.9912691829127** / 4063.0320775611635 | CSV |
| Market at placement (M1 close) | **4094.638** | Note §5 |
| Market at confirmation | 4076.445 | `A_P2_WINDOW_GAP_DESIGN.md` §1.3 |
| **Distance past stop** | **4094.638 − 4088.991269 = 5.647** ("5.65 through") | derived |
| SL distance | \|4078.849 − 4088.991269\| = **10.142** | derived |
| Past-stop as % of SL distance | **55.7 %** | derived |
| Adverse excursion from entry at place | 4094.638 − 4078.849 = **15.789** = **155.7 %** of SL distance | derived |
| R7 verdict | **admitted** (`skip_place_far_from_zone` stayed 1 in the whole book) | Note §5 |
| Fill | 2025-11-17 00:05 UTC, bar 39042, at the plan's own entry **4078.849** | CSV `fills.csv` |

Two readings of the same fill, both true and both needed for the ruling:

1. **Mechanically benign.** The limit filled 5 minutes later at its own price, so the trade
   that resulted carried an ordinary 10.14-point risk from entry to stop. Nothing about the
   *order geometry* was wrong: a sell limit below a spiking market is a normal resting order,
   and the §23 fill model treated it normally.
2. **Doctrinally invalid.** The plan's own invalidation level had already been traded
   through, in the direction that kills a short, **before the order existed**. The system
   already treats exactly this as a dead thesis — `runner.cancel_pending_for_poi`
   (`04_SRC/smc/backtest/runner.py:788-802`): *"a violated zone is a dead thesis, so its
   unfilled limit must not linger and fill later"* — but that cancellation runs on **POI
   state death**, which can only reach orders that already rest. A plan arriving *after* the
   breach never gets that check. `poi-013832` is that plan.

The second reading is the real finding. The hazard is not "the stop was 5.65 away", it is
that **the invalidation test and the placement test are not the same test, and placement has
no invalidation test at all**.

No outcome, PF or expectancy claim is made about this fill; the artefacts carry entries, not
exits.

---

## 2. Current semantics — what the place gate checks, and what it ignores

### 2.1 The gate itself

`zone_place_allowed(direction, zone_low, zone_high, price, atr)` —
`04_SRC/smc/risk/fill_regime_policy.py:111-150`. One sentence: **is the market reference
inside the routed POI zone, widened by the frozen FR-3 band `ZONE_REFINEMENT_ATR × ATR`
(`±0.5 × ATR`, `04_SRC/smc/config/locked_constants.py:128`)?**

| It checks | It ignores |
|---|---|
| market **price** vs **zone bounds ± 0.5·ATR** | the plan's **stop** entirely |
| direction-symmetric band (both sides same multiplier) | whether market is already **beyond the stop** (the invalidation level) |
| fail-closed on unlocatable/inverted/non-finite zone; fail-closed on `price=None`/NaN | whether market is already beyond the **target** |
| dormant (allows) when ATR is missing/≤0, and when the zone is missing (M3 seam) | plan **age** in bars; time since confirmation; any excursion history |

`direction` is accepted "for call-site clarity and future symmetry" and is **not used** in
the comparison (`fill_regime_policy.py:118-120`). The band is a **composition** control — it
was built for the September-2025 runaway class (market 54–162 units away at signal time),
not for plan validity. Its docstring says so: *"R7 re-checks the placement pipeline, it does
not widen or re-implement the gate."*

### 2.2 Where it runs

| Site | Call | Consequence of a refusal |
|---|---|---|
| Backtest runner | `04_SRC/smc/backtest/runner.py:543-578` (call at `:551`) | `blocked_log` + `SKIP_PLACE_FAR_FROM_ZONE`, then **arm an R9 intent** (deferred, not dropped); one-shot unburned |
| Paper runner | `04_SRC/smc/paper/runner.py:1009-1040` (call at `:1015`) | same policy, KPI `place_skip` + intent |
| Menu spine | reaches the runner through `PipelineAdapter.queue_menu_candidate` (`pipeline_adapter.py:512`) → `submit_entry` → `_pending_entries` → `_process_entries`; **no separate gate** | identical |
| R9 intent placement | `runner._place_due_intents` (`runner.py:638-660`) uses `market_reentered_zone` (`fill_regime_policy.py:66-108`), which is **R7's band OR a limit touch** | no stop check either |

### 2.3 What is *not* checked anywhere at place time

- **Risk.** `risk_engine.evaluate_entry` sizes on `abs(entry_price − sl_price)`
  (`04_SRC/smc/risk/risk_engine.py:251`) — an **absolute** distance. There is no sign test,
  so a plan already past its stop is `ENTER`-eligible and sized as if fresh. Verified by
  inspection: no `entry_price >`/`<` `sl_price` comparison exists in the engine.
- **Plan freshness.** No bar-age counter, no excursion accumulator, no "was the stop ever
  traded through since confirmation" test.
- **Placement-side POI state.** `cancel_pending_for_poi` is called on VIOLATED, but only for
  orders that exist.

### 2.4 Why `poi-013832` passed, exactly

R7 admitted it, so by construction **4094.638 ∈ [zone_low − 0.5·ATR, zone_high + 0.5·ATR]**.
That is the whole explanation: for a SHORT whose limit sits at 4078.849, the routed zone was
still high enough — within half an ATR of 4094.638 — that the market had not "left the zone".
The stop at 4088.991 sits **inside that same band**, so a plan can be simultaneously
*in-band* (R7 passes) and *past its stop* (invalid). The zone bounds and the ATR at that
instant are **not exported** in `routes.csv`, so this note asserts the inequality, not a
band width; no number is invented to fill the gap.

---

## 3. Options

Every option is stated as a **rule**, with the quantity it reads. None writes a constant.

### O0 — Keep as is; document the hazard

No code change. Record `poi-013832` as a known, measured consequence of R7 being a
composition guard, and state in the record that a plan can be placed with its invalidation
level already breached.

- **Reads:** nothing new.
- **Cost:** the doctrine already says a violated zone is a dead thesis
  (`cancel_pending_for_poi`). O0 keeps two different answers to the same question depending
  on *when* the order happens to exist — resting orders are cancelled, arriving ones are
  placed. Every future gap rescue inherits the exposure, and the size of the exposure is
  unknown because it is unmeasured per route.

### O1 — Refuse when the market is already through the plan's own stop (direction-aware)

A pure predicate on the plan's own geometry, evaluated at **every** placement seam:

> LONG: refuse if `market <= sl`. SHORT: refuse if `market >= sl`. Otherwise allow.

- **Reads:** the placement bar's reference price (the same `bar.close` R7 already reads) and
  the candidate's `sl_price` — a **frozen per-plan value**, not a new parameter.
- **New constant:** none. The threshold is the plan's own stop, which the risk engine and the
  fill model already treat as the invalidation price.
- **Semantics chosen with it (must be ruled, see §4.3):** refuse-and-**retire** (no R9 intent;
  the thesis died before it was armed) versus refuse-and-**defer** (arm an intent whose
  placement is re-tested each bar). This note recommends **retire at the immediate seam**,
  because the invalidation is a property of the POI, not of the price path — but a *live*
  intent that becomes stale later must still be refused at its own placement, which the same
  predicate gives for free.

### O2 — Refuse when the excursion exceeds a band X (note-only proposal)

> Refuse if `|market − entry|` or the adverse excursion exceeds `X × SL distance`
> (or `X × ATR`).

- **Reads:** entry, SL/ATR, market.
- **X is a free parameter.** Any value ("0.5 SL", "1.0 SL", "1.5 ATR") is a **tuning
  decision made after seeing the route that failed** — precisely the banned move. It would
  also have to be written into `locked_constants.py` to be policy, which this round is
  forbidden to touch.
- Where O2 is *legitimately* different from O1: it can refuse a plan that is merely **stale**
  (drifted far, stop not yet breached). `poi-011682` is that case — **14.26 points favourable**
  at placement (a long placed well above its entry), admitted, unfilled. Whether "too far
  from entry" should be refused is a real question, but it is a **band** question and belongs
  behind a pre-registered measurement, not in this lock.
- **Verdict:** keep as the documented alternative, **do not recommend**, and do not pre-commit
  a value. If the Architect wants staleness-distance control later, X must be chosen by a
  pre-registered study over A's 47 routes, not on one case.

### O3 — Reuse the existing guard with a clarified contract only

No new behaviour; make R7's contract explicit so no future reader mistakes it for a validity
guard, and add the tests that pin what it does and does not refuse.

- **Reads:** unchanged.
- **What it buys:** the record stops implying R7 covers staleness; `zone_place_allowed`'s
  docstring states "composition only — the plan's invalidation level is not tested here"; the
  existing unit tests gain the two cases that would have caught the misreading
  (market in-band but past the stop → **allowed**, asserted as a documented limitation).
- **What it does not buy:** `poi-013832` still places. O3 is documentation plus pinning, not
  a fix.

### O1+O3 — the recommended composition

O1 supplies the rule; O3 keeps the record honest about which guard does what. They are
complementary (a new predicate, not a widened band), and together they cost one pure
function, two call sites and no constant.

---

## 4. Assessment

### 4.1 Lookahead

| Option | Lookahead exposure |
|---|---|
| O0 | none |
| **O1** | **none.** The reference is the placement bar's close — the same value R7 already reads at the same instant, and the engine places on bar *B* with fills starting on *B+1* (`runner._place_due_intents` docstring: "a bar-B placement cannot fill on B"). `poi-013832` is consistent with this: placed 00:00 bar 39041, filled 00:05 bar 39042. |
| O2 | none if X reads the same close; but X itself is chosen **with knowledge of the outcome**, which is selection, not lookahead — and is why it is not recommended. |
| O3 | none (no behaviour). |

The stop is part of the candidate the engine already holds; reading it at placement is not
future information. No closed-bar lookahead is introduced anywhere.

### 4.2 Spray / deferral interaction — the trap in a naive O1

A refusal at the R7 seam **arms an R9 intent** (`runner.py:559-568`). R9's re-entry test is
`market_reentered_zone` = *band* re-entry **OR limit touch** (`fill_regime_policy.py:66-108`).
For a SHORT whose market is **above** the limit, the touch condition `bar.high >= limit` is
**already true**, so a merely-refused `poi-013832` would arm an intent and place on the **very
next bar**, at a price still above the stop. That is the whole hazard shifted by one bar.

Therefore:

- a stop-breach refusal at the immediate seam must **retire** (no intent), or
- if an intent is armed for other reasons, the same predicate must gate
  `_place_due_intents` too (a per-bar re-test, not a one-time verdict).

Doing neither turns O1 into a one-bar delay. This is the single most important design
constraint in this note, and it is invisible from the R7 call site alone.

### 4.3 Retire vs defer — the ruling that must be explicit

| Choice | Effect on `poi-013832` | Doctrinal reading |
|---|---|---|
| **Retire (recommended)** | not placed at 00:00, no intent, episode dead; **A: placed 29 → 28, fills 26 → 25** | The POI's invalidation was traded through: the thesis is dead before the order exists, exactly as `cancel_pending_for_poi` treats it for resting orders. |
| Defer | armed at 00:00, re-tested each bar; price at 00:05 is back at 4078.849 (below the short's 4088.991 stop → test passes), so it places at 00:05 and can still fill | R9's own doctrine ("wait until the market is valid again") — but it converts a validity refusal into a latency, so the hazard is only *postponed*, and the placement bar differs from the signal bar. |

Both are defensible; they are not the same policy. **Retire** is recommended because it does
not silently create a place-later class for invalidated POIs, and because it keeps R9's
deferral meaning ("price left the zone, comes back") distinct from validity ("the level
already failed").

### 4.4 Impact on the A / B / C isolation books

- **A:** one effect, on one route. `poi-013832` would be refused and retire ⇒ predicted
  `47 / 28 / 25` (from the post-O3 `47 / 29 / 26`). This is a **prediction, not a
  measurement** — no code changed in this round, so no run was made. The other four O3
  rescues are unaffected: `poi-013339` (0.02 *inside* its stop), `poi-001020`, `poi-002374`
  and `poi-011682` are all on the valid side of their stops at placement.
- **B (3/1/1) and C (1/1/1):** expected **bit-identical**. Both books are composed of
  in-band, fresh placements; a stop-breach test can only fire where market is past a stop at
  place time, and their baselines show no such route (B placed 1, C placed 1, both filled at
  their own entries). This must be **proved** by rerun, not assumed — the hard gate does not
  relax because the rule "shouldn't" fire.
- **Armed-intent population:** `intent_expired_no_reentry` and
  `replace`/`drop` counters would be unchanged under retire (no new intents); under defer
  they would move. Any implementation must state which counters it expects to touch and
  prove the rest are unchanged.

### 4.5 Testability

| Option | How it is tested |
|---|---|
| O0 | nothing to test; record only |
| **O1** | **high.** A pure predicate (`market vs sl`, direction-aware) is unit-testable in 6 assertions; two integration pins (immediate seam, intent seam); one replay pin (`poi-013832` refused, no intent armed, no fill); two control reruns (B/C byte-identical); A funnel expected to move by exactly −1 placed / −1 fill |
| O2 | medium, but every test would reference a value that has no defensible origin |
| O3 | high but trivial (assert the documented limitation: in-band + past stop → **allowed**) |

The O1 test set is small enough to be exhaustive rather than representative — that is the
main reason to prefer it.

---

## 5. Recommendation and hard non-goals

**Recommended: O1 (stop-breach refusal, direction-aware, retire-at-immediate-seam) + O3
(clarified contract and pinning tests).**

Reasoning, in order of weight:

1. It reads a value the plan already owns (its own stop), so **no threshold is invented** and
   nothing enters `locked_constants.py`.
2. It closes the asymmetry the system already has: a violated POI's *resting* order is
   cancelled as a dead thesis, but an *arriving* plan for the same violated POI is placed.
3. It is direction-aware with no new geometry, so it cannot widen or narrow R7's band and
   cannot disturb the composition control the September-2025 class depends on.
4. Its failure modes are visible and bounded (one bar, one predicate), unlike O2's band,
   whose value would be un-arguable after the fact.

**O2 is explicitly not recommended:** X would be chosen after seeing the case that failed,
and the round's own bans make that threshold fishing. O2 stays documented as the option to
revisit only behind a pre-registered study over all 47 A routes.

### Hard non-goals (binding on any future implementation)

- **No session-hour change.** The 20:00–24:00 gap and the allow-list are out of scope.
- **No `MENU_EXPIRY_BARS` / F-5 window change.** The one-shot length stays 20 detection bars.
- **No C3 / trigger / pillar / detector change.**
- **No R7 band change.** `ZONE_REFINEMENT_ATR` stays `0.5`; R7 keeps its current admissions.
- **No new constant, no new tolerance, no `locked_constants.py` edit.**
- **No outcome/PF/expectancy claim** derived from refusing one route.
- **No re-opening O3.** The clock is settled; this is the guard question O3 handed over.

---

## 6. Acceptance tests (if O1 is later implemented)

Written now so the rule cannot be implemented loosely. Names are indicative; scope is not.

**Unit — the predicate (pure, no engine):**
1. LONG, `market < sl` → refuse; `market == sl` → refuse (inclusive, matching the fill
   model's inclusive touch); `market > sl` → allow.
2. SHORT, `market > sl` → refuse; `market == sl` → refuse; `market < sl` → allow.
3. `sl is None` / NaN / non-finite → **fail closed** (consistent with R7's unlocatable-geometry
   rule), never silently allowed.
4. The predicate ignores `zone_low`/`zone_high`/ATR — a band change must not move it.

**Integration:**
5. Immediate seam: a candidate accepted by risk whose market is past its stop is **not**
   placed, logs a new machine-readable skip reason (distinct from
   `skip_place_far_from_zone`), and — under retire — arms **no** intent; the one-shot stays
   unburned.
6. Intent seam: an intent armed while valid, whose market is past its stop on a later bar,
   does not place on that bar (and is not silently expired without an event).
7. R7 is unchanged: the existing `test_fill_regime_r7_r8.py` assertions still pass verbatim,
   including the "market in-band but past the stop → allowed by R7" case that documents the
   limitation.

**Replay / regression:**
8. `poi-013832` replay: refused, no intent, **no fill**; `poi-013339`, `poi-001020`,
   `poi-002374`, `poi-011682` unaffected.
9. **B funnel `3/1/1` and C funnel `1/1/1` with all six CSVs byte-identical** (hard gate).
10. A funnel moves by exactly `placed −1`, `fills −1`, routes unchanged at 47, C3 73 and
    ONE-STORY 18 unchanged; accounting identities still close
    (`placed = fills + unfilled`, `menu_submitted = accepted + expired`).
11. Full suite green, with the two new pins counted in the total.

---

## 7. This does not re-open O3

O3 settled **which clock** decides a one-shot window and removed an invented wall-clock
deadline. Its outcome — `47 / 29 / 26`, five stamp-class routes rescued, B/C bit-identical —
stands exactly as committed at `5d787f8`. `poi-013832` placing at 00:00 was **correct under
O3**: its window was open, the bar count was not exhausted, and O3 does not place anything —
R7 and the runner do.

What this note proposes is a change to **the guard that runs after the window**, not to the
window. If O1 is later accepted, the O3 note stays valid as written, its A figures stay the
pre-O1 baseline, and the only edit needed anywhere is a forward reference ("R7 admits this
plan — see `R7_STALE_PLAN_DESIGN.md`"), not an erratum.

For the avoidance of doubt: **O3 is closed.** No item below asks for the deadline encoding,
the stamp, `window_state_for`, or the expiry rule to be revisited.

---

## RETURN BLOCK

```
R7_DESIGN_STATUS: PASS
NOTE_PATH: 06_RESEARCH/R7_STALE_PLAN_DESIGN.md
RECOMMENDED_OPTION: O1 (+O3 contract/pinning)
CODE_CHANGED: NO (docs + governance only; locked_constants.py diff empty)
NEXT_READY: Architect accept O1 / choose O0 / O2 / O3 / defer
```
