# E HYBRID — DESIGN LOCK: HTF POI × Trigger E Confirmation

**Date:** 2026-12-05
**Status:** DESIGN LOCK — awaiting Architect acceptance of the recommended option. **Nothing is implemented.**
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** · **`locked_constants.py` diff empty** · **no run**
**Authority:** Lead Architect, *E HYBRID DESIGN LOCK — DOCS ONLY* (precondition fixed by
`RULINGS_B4_E2_1.md` §3, ruling E2-1).
**Recommended option:** **E1 — research-only parallel book** (§5.2, §6).
**Upstream:** `E2_EPISODE_CHRONOLOGY_DESIGN.md` (measured chronology, E2-1 recommendation),
`E1_NECKLINE_KNOWABILITY_DESIGN.md` / `E1_IMPLEMENTATION_NOTE.md` (E1A accepted, S1 FAIL),
`BRANCH_E_CLOSEOUT_6M_REPORT.md` (`DARK_IN_WINDOW`, 0/0/0/0/0 on 14,161 evaluations),
`SUB_BOT_OPERATING_MODEL.md` (M-RESEARCH / M-PORTFOLIO / M-LEGACY, instance-scoped tier injection),
`ISOLATION_SYNTHESIS_A_B_C.md` §8 (D6–D8), `O3_ONE_CLOCK_IMPLEMENTATION_NOTE.md`,
`R7_STALE_PLAN_DESIGN.md` / `fill_regime_policy.py` (R7-O1).

```
E_HYBRID_DESIGN_STATUS: PASS (design lock; recommendation pending acceptance)
RECOMMENDED: E1 — research-only parallel book (tag-owned), no product-path enable
CODE_CHANGED: NO
```

---

## 1. What "Hybrid" means

**Hybrid means the HTF POI owns the trade and Trigger E is only its confirmation — never that E
owns the trade and a POI is found nearby.** In the pure-E reading, every RSI-divergent double
top/bottom anywhere on the chart is a candidate signal ("E spray"): the pattern is the thesis and
the zone is decoration. In the Hybrid reading, the sequence is the frozen sweep-first story —
a D1 POI is detected and armed, an R2 **sweep of that POI** opens the one-shot episode, and only
then, on H1 inside that episode's window, may a double top/bottom with RSI(14) divergence that is
physically located at the swept zone complete and place a LIMIT at its neckline (§2, §3). The POI
supplies direction, location, stop reference and the episode clock; E supplies timing and entry
geometry inside it. A pattern that is not the confirmation of an already-armed, already-swept POI is
not a Hybrid signal at all — it is the E spray this design rejects, and it is exactly what the
E2-3 / E2-4 carry-forward family would have smuggled in.

---

## 2. Preconditions — what must already be true before E is consulted

### 2.1 Timeframe roles (unchanged, all frozen)

| Role | Timeframe | Value | Frozen by | May Hybrid change it? |
|---|---|---|---|---|
| POI detection / episode ownership | **D1** | zone body, POI id, sweep target | tier table `DAY`, §24 E row | **No** |
| E pattern + neckline confirmation | **H1** | `detect_swings` swing pair, EQH, RSI, break | §27 `N_BAR_HTF = 5`, §2 EQH 4.5 pips | **No** |
| Execution / fill / stop management | **M5** | order path, R7 place guard, exits | `MENU_EXPIRY_BARS`, §23 | **No** |
| H4 / H1 / M15 detection tiers | — | E is **not** admitted | `_TIER_ADF`, `PRODUCT_MENU_TIERS` | **No** |

E stays DAY-only (`E ∈ _DAY_TRIGGERS`, `E ∉ _TIER_ADF`). **E vs models is not the open question:**
`LOCKED_DECISIONS` §15 marks RSI(E) structurally compatible on Model 1–8 (✓, no ○, no ★), and
`compatibility_matrix.py` maps `E_RSI_DIVERGENCE → "structural"` on M1–M8. The blocker E2 measured
is **chronology**, not model compatibility, so Hybrid must not touch the matrix.

### 2.2 POI ownership

1. The POI is a **product POI** from the D1 detector with a valid zone body (`bottom < top`), not a
   zone reconstructed after the fact from an E pattern.
2. The POI has been **swept** — there is an episode record whose `sweep_close_ts` is the anchor that
   `_route_for` derives `from_bar` from.
3. The episode is **unconsumed** (one-shot, §12 chronological first-valid) and inside
   `MENU_EXPIRY_BARS`.
4. E never creates, moves, widens or re-dates a POI. No POI is admitted because an E pattern exists.

### 2.3 What must already be armed (evaluation gate, in order)

```
D1 POI armed → R2 sweep opens episode → ONE-STORY/one-shot claim free
             → DAY tier admits E → bar ≥ from_bar (menu anchor)
             → bar ≥ knowable_at (peak2 + N(confirm_tf))
             → E may now be evaluated
```

If any precondition is missing, E is **not evaluated** and no signal exists. "E finds a nice double
top" is never an input to this chain.

---

## 3. Normative rules (H1–H10)

- **H1 — POI-first, E-second.** A Hybrid signal exists only as the confirmation of a swept product
  POI. No standalone E signal, no "divergence scan", no cross-POI ranking.
- **H2 — No pre-anchor attachment (E2-1, unchanged).** `peak2.candle_index ≥ from_bar` and
  `completion_index ≥ knowable_at = peak2.candle_index + N(confirm_tf)`. No pattern memory, no
  carry-forward, no re-dating of a completion (§24c, E1A, untouched).
- **H3 — Expiry stays E's own.** `TRIGGER_E_EXPIRY = 15` bars from `completion_index`. Not
  re-anchored to the sweep, the anchor, the arm bar or the episode window.
- **H4 — C3 unchanged.** The completion bar's **close** must be inside the POI body
  (`in_between.trigger_in_between`, inclusive, no band). Outside → `not_in_between`, recorded.
- **H5 — Pattern gates unchanged.** `h2.level ≥ h1.level`, EQH 4.5 pips, `±0.5×ATR` zone band for
  the second peak, RSI(14)/Wilder with `r2 < r1`, neckline = `min(low)` between the peaks.
- **H6 — Geometry unchanged.** Entry = LIMIT at the neckline; stop = `structural_sl(peak2, +0.3×ATR)`;
  TP/BE/age path untouched.
- **H7 — Admission unchanged.** E stays DAY-only, in `_DAY_TRIGGERS`, out of `_TIER_ADF`; one-shot,
  chronological first-valid; no tier row added, no confirmation TF added, no router change.
- **H8 — Stateless.** `evaluate()` remains a pure function of `(candles ≤ bar, swings, zone,
  from_bar)`. Hybrid introduces no trigger-layer store and no cross-episode state.
- **H9 — Same funnel vocabulary.** Report `evaluations / completions / c3_rejects / routes /
  places / fills` per book, with the first zero's named gate. Never aggregate books.
- **H10 — Claim wording.** Book-scoped engineering status only. "Hybrid works", "E is validated",
  any PF / expectancy / win-rate / edge / mixed-book share statement is forbidden at every stage.

**Hard non-goals (structural, not stylistic)**

- **No B/C rescue.** Hybrid may not be used to make B (leading diagonal) or C (ending diagonal)
  fire, to re-open B5, to reopen C3, or to reinterpret their isolation funnels. B4 and E2-1 stay
  closed exactly as ruled.
- **No volume invention for D.** D (two-bar reversal) is not given a synthetic volume/tick input by
  this design, and no missing data field is fabricated to make any trigger look alive. Hybrid reads
  the same M1 feed and the same derived series as every other book.
- **No threshold movement.** EQH 4.5, RSI 14, the 0.5×ATR band, `N = 5`, 15 bars, `MENU_EXPIRY_BARS = 20`:
  none is a tuning surface for E.
- **No mixed-book enable.** Hybrid is not switched on inside `PRODUCT_MENU_TIERS` in any step of
  this note; a mixed enable would be a separate ruling after measurement (E2, §5.3).

---

## 4. Interaction with the O3 clock and R7 through-stop (must not weaken)

### 4.1 O3 — bar-index authority

| O3 rule | Hybrid obligation |
|---|---|
| `MENU_EXPIRY_BARS` = 20 **detection bars** is the only window authority | E must complete inside the same bar-counted episode window; Hybrid adds no bar allowance to E or to the episode |
| `window_end_ts` may be `None` while the last bar is open; **never estimated** | Hybrid may not fill a missing `window_end_ts` with `sweep + 20 × tf-minutes`, nor derive one from E's 15-bar expiry |
| `window_state_for` returns `closed/open/unknown` from ingested bars only | a queued E candidate expires only when the index clock reports `closed` and `now > close`; no trigger-specific deadline branch |
| candidate stamp carries `window_end_bar_index` | unchanged; E's `completion_index` is **not** a window index and must not be substituted for it |

**Two clocks, never merged:** the episode window (20 D1 bars from the sweep) governs *whether the
episode is alive*; E's 15-bar expiry (from `completion_index`) governs *whether the pattern is
still tradable*. An E completion that satisfies one and not the other dies, and the death is
recorded with the clock that killed it.

### 4.2 R7-O1 — through-stop place refusal

`plan_stop_valid(direction, sl_price, price)` stays the placement-bar validity rule for **every**
trigger, E included: LONG is invalid at `price <= sl`, SHORT at `price >= sl`, fail-closed on a
missing/NaN price or stop, and the refusal is a **hard, non-session** reason
(`SKIP_PLACE_THROUGH_STOP`) that retires the confirmation.

- Hybrid may **not** add a tolerance, a band, a "trigger E exception", or a re-price so that an
  E plan whose stop was already traded through can place.
- Hybrid may **not** convert the refusal into a session hold: a through-stop plan is dead, not
  late.
- If E's neckline LIMIT is unreachable because price has already run past the stop, the route is
  refused and counted — that is the correct outcome, not a defect to repair.

R7 (`zone_place_allowed`), C3, ONE-STORY, session/F7, spread and risk are equally untouched.

---

## 5. Options

### 5.1 E0 — stay dark (status quo, E2-1 as ruled)

E remains in `_DAY_TRIGGERS` but is never the confirmation that matters; the frozen 6m window
yields 0 E completions and the scorecard stays `DARK_IN_WINDOW`.

- **Cost:** nothing. **Buys:** no information.
- **Claim:** honest but permanently open — "E is rare" is an untested statement about ordering,
  because no post-sweep pair was ever observed.
- **Verdict:** acceptable fallback, not a resolution.

### 5.2 E1 — research-only parallel book (tag-owned, M-RESEARCH) — **RECOMMENDED**

An **E-owned book** built the way the sub-bot doctrine already builds isolated books: a separate
`ProductMenuEngine(tiers=...)` instance whose DAY tier narrows `trigger_types` to E, run as its own
process, reported on its own funnel. Detection/confirmation TFs, `MENU_EXPIRY_BARS`, C3, session,
ONE-STORY, risk, O3 and R7-O1 are the **shared production path**; only *who competes* changes.

- **Why it is the right first step:** it measures the Hybrid mechanism (does a post-sweep pair
  complete, reach C3, route and place, and where does the first zero sit?) with **zero product-path
  exposure** — `PRODUCT_MENU_TIERS` is not edited, no mixed-book enable, no silent admission.
- **Why it respects E2-1:** the ruling requires a design lock accepted *and measured* before E
  enters the isolation set; E1 is that measurement, in a book E can win by construction.
- **Cost:** harness/wiring only (instance injection + a report), no `04_SRC` policy change.
- **Risk:** an isolated book is an upper bound on E's own capability, never a portfolio share —
  the sub-bot §5.1 caveat is printed on the report.

### 5.3 E2 — gated product enable after measurement

E is admitted to the mixed product book only after E1's measurement, behind an explicit gate and
its own ruling: a named admission condition (episode-anchored completion only), a declared
one-shot/collision policy against F/A (D7 risk split, D8 ledger), and a pre-registered mixed-window
comparison against the M-LEGACY control.

- **Preconditions:** E1 PASS, D7 ruled, D8 exported, Architect authorisation — **none exists today.**
- **Verdict:** a later decision, not this lock. Naming it here prevents "measure then quietly ship".

---

## 6. Recommended option and measurement plan

**Recommendation: E1 — research-only parallel book.** Then, and only on a PASS, the Architect
chooses between E0 (stay dark), repeating E1 on a second pre-registered window, or opening an E2
gated-enable lock. **No product enable is authorised by this note.**

### 6.1 Windows (pre-registered, not re-picked)

| Window | Span | Purpose | Rule |
|---|---|---|---|
| **W1 (primary)** | exec **2025-06-01 → 2025-11-30** UTC, warm-up 2025-05-01, M5 | the frozen 6m of every E artefact — comparability is the point | mandatory, unchanged |
| **W2 (reachability, data only)** | pre-registered before the run; must **not** overlap W1 | does a post-sweep pair exist at all outside this 6m? | declared in the run manifest *before* execution; a window chosen after seeing results is a fishing violation |

W2 is a **reachability scan**, not a second measurement of success: if W1 yields no post-sweep pair,
E1 reports "no material" rather than "E fails".

### 6.2 Success = mechanism, not performance

All of the following are engineering criteria. **None is PF, expectancy, win-rate, R-multiple or
edge**, and none may be restated as one.

| # | Criterion | Evidence |
|---|---|---|
| M1 | Harness clean on W1, deterministic — dual run identical funnel **and** artefact hashes | `summary.json` + `ARTIFACT_SHA256` |
| M2 | Funnel arithmetic closes on every seam: `completions = C3 + routes`; `routes = ONE-STORY + submitted`; `submitted = session + placed + hard blocks`; `placed = fills + unfilled` | report table with the identity shown |
| M3 | **Zero pre-anchor completions**: no completion with `peak2 < from_bar` or `completion < knowable_at` (machine assertion, fail-loud) | assertion output, not prose |
| M4 | Every completion carries `peak1/peak2/knowable_at`, its C3 outcome and its placement refusal token if any | signal/route CSV columns |
| M5 | The first zero (if any) has a **named gate** with a measurement: trigger geometry / chronology / C3 / episode expiry / ONE-STORY / session / R7 / R7-O1 | gate attribution section |
| M6 | No rule widened: `locked_constants.py` diff empty, tier table and C3 untouched, no threshold edited | diff + declaration line |
| M7 | O3 and R7-O1 behave identically for E as for F: no estimated deadline appears, no through-stop plan places | guard counters, 0 of each |

**Pre-registered mechanism reading (not a fill target):**

- **If W1 produces ≥ 1 post-sweep completion** → the Hybrid ordering is *reachable*; E moves from
  `DARK_IN_WINDOW` to a book-scoped status describing its funnel, and E2 may be proposed.
- **If W1 produces 0 post-sweep pairs** → the result is **"no material in window"**, not a defect
  and not a licence to widen anything. Option: W2 reachability, or E0.
- **Kill / fail-loud conditions:** any pre-anchor completion (M3), any edited constant (M6), any
  through-stop placement (M7), or a non-deterministic dual run (M1) → **E1 FAILS**, the change is
  reverted, and E returns to E0 pending a new design lock.

**Explicitly not a success criterion:** a fill. Routes, placements and fills pass through unchanged
C3 / session / R7 / R7-O1 gates; a completion with zero routes is a valid, recorded outcome.

---

## 7. Trigger F / book A remains the primary ship path

This note does not promote E, demote F or re-open any book.

- The **shipping core remains Mode A on the Trigger-F-heavy path (book A)**; F is the trigger the
  product actually completes with, and book A is the only book with a measured, placing product
  funnel.
- B and C are **not ship-worthy** and are not rescued by Hybrid (H-hard non-goals, §3). B4 and E2-1
  stay closed as ruled; B's `3 / 1 / 1` remains an isolation upper bound with the banner
  `isolation / diagnostic - not edge`.
- E, even on an E1 PASS, is a **research book** until a separate gated-enable ruling (E2) says
  otherwise. It never displaces F, never shares F's episode, and never adds a second order to a
  level A or F already owns (D7 is unresolved).
- **M-PORTFOLIO stays unauthorised**; summing isolated books is forbidden and collision behaviour is
  exactly what summation hides.

---

## 8. Non-goals (explicit)

1. **No code, no test, no constant, no tier table, no harness, no run** in this round.
2. **No product enable** — `PRODUCT_MENU_TIERS`, `_DAY_TRIGGERS`, `_TIER_ADF` untouched.
3. **No B/C rescue**, no B5, no C3 change, no re-reading of their isolation funnels.
4. **No volume or data invention** for D or any other tag.
5. **No threshold search** — EQH, RSI, zone band, `N`, expiry, `MENU_EXPIRY_BARS` are not parameters.
6. **No O3 or R7-O1 softening** — no estimated deadlines, no through-stop tolerances.
7. **No mixed-book claim**, no cross-tag ranking, no summing of books.
8. **No PF / expectancy / win-rate / edge statement**, at any stage, for any tag.
9. **No D7 / D8 pre-emption** — risk split and the episode ledger remain the Architect's.
10. **No F control authorisation** and no M-PORTFOLIO movement.

---

## 9. Open questions for the Architect

1. **Accept E1 (research-only parallel book) as the Hybrid measurement?** This is the recommendation:
   it is the only option that measures the mechanism without touching the product path.
2. **Or hold E0** and leave E `DARK_IN_WINDOW` indefinitely? Cheaper claim; permanently open.
3. **W2 scope.** If W1 has no material, is a pre-registered longer reachability span (e.g.
   2024-06-01 → 2025-11-30) authorised as a data-only scan, or does E wait for a live window?
4. **Book identity.** Should the E book be a one-off harness profile or a named sub-bot
   (`M-RESEARCH / E`) with its own artefact directory and scorecard row?
5. **Zone-body export.** `episodes.csv` has no `zone_low/zone_high`, so C3's outcome for a marginal
   close is unmeasurable today. Add the columns to the E harness (measurement-only) as part of E1?
   Recommended: yes — it is the difference between "C3 rejected" and "C3 unknown".
6. **Erratum pointer.** `E1_IMPLEMENTATION_NOTE.md` measures the gap against the arm bar
   (+20/+32/+200); the product anchor is +192/+192/+238. Inline erratum, or a pointer from here?
7. **Does E2 ever open?** If E1 passes, is a gated product enable even desired, or does E stay a
   permanent research book beside a ship path that is F/A?

---

## 10. Status block

```
E_HYBRID_DESIGN_STATUS: PASS       (design lock; recommendation pending acceptance)
DATE: 2026-12-05
RECOMMENDED: E1 — research-only parallel book (tag-owned, M-RESEARCH)
E0: fallback (stay dark)
E2: later decision only, after E1 PASS + D7 + D8 + explicit authorisation
CODE_CHANGED: NO
LOGIC_CHANGED: NO
LOCKED_CONSTANTS_DIFF: EMPTY
F_A_PRIMARY_SHIP_PATH: YES (unchanged)
NEXT_READY: Architect accept option | implement only if E1/E2 accepted
```

---

## Governance

- This note is the deliverable. **No file under `04_SRC` was edited, no constant was written, no
  test or harness was changed, no run was executed** (`LOGIC_CHANGED: NO`, `CODE_CHANGED: NO`,
  `locked_constants.py` diff empty).
- `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` carry a 2026-12-05 (4) E Hybrid
  design-lock entry.
- **No `LOCKED_DECISIONS` edit is proposed**: every rule Hybrid relies on (E1A §24c, C3 §25, the
  E expiry row §24, the compatibility matrix §15, O3, R7-O1) already exists. An amendment is only
  warranted if E2's gated enable is accepted — then it must be dated, with its own pre-registered
  measurement.
- **NEXT = Architect accepts E0 / E1 / E2 (recommended: E1) → a separate implementation task.**
  Nothing is implemented, and nothing is authorised, by this note.
