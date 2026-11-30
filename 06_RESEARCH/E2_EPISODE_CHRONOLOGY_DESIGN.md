# E2 — DESIGN LOCK: Trigger E Episode Chronology

**Status:** DESIGN LOCK — awaiting Architect acceptance of the recommended option.
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** (no `04_SRC`, no `locked_constants`, no test, no tier table).
**Recommended option:** **E2-1 — episode-anchored attachment (no amendment; E stays `DARK_IN_WINDOW`)** §4.
**Architect alternative:** **E2-5 — product-OFF** §3.5.
**Authority:** Lead Architect *E2 DESIGN LOCK ONLY — TRIGGER E EPISODE CHRONOLOGY*.
**Upstream:** `06_RESEARCH/E1_IMPLEMENTATION_NOTE.md` (`S1: FAIL`, 0 product completions),
`06_RESEARCH/E1_NECKLINE_KNOWABILITY_DESIGN.md` (E1A, accepted), E1 probe
`results/e1_implement/e1_probe_completion_vs_arm.json`, **new** measure
`results/e2_design/e2_episode_chronology_probe.json`
(`06_RESEARCH/scripts/e2_episode_chronology_probe.py`, read-only).
**Frozen window (re-used, not re-picked):** exec 2025-06-01 → 2025-11-30 UTC on M5,
warm-up 2025-05-01 — the same 6m window as the E close-out and E1.

```
E2_DESIGN_STATUS: PASS (design lock; recommendation pending acceptance)
RECOMMENDED_OPTION: E2-1 — episode-anchored attachment, no amendment
CODE_CHANGED: NO
```

---

## 1. Measured timeline (one pattern, three POIs)

E1 measured the gap against the **arm bar**. The product path does not evaluate
there: `ProductMenuEngine._route_for` (`product_menu_mtf.py:854`) calls
`router.evaluate_at(..., index, from_index)` with
`from_index = _first_close_at_or_after(ctf, episode.sweep_close_ts)`, i.e.
**`from_bar` = the first H1 close at/after the R2 SWEEP close**, not the arm
bar. The E2 probe re-derives every instant on the product's own terms
(`e2_episode_chronology_probe.py`, artifact above):

| POI | peak1 | peak2 | knowable | completion | completion close | neckline | arm bar | arm close | **menu anchor** (`from_bar`) | anchor close | completion→anchor |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `poi-005306` | 1464 | 1473 | **1478** | **1478** | 3301.949 | 3321.655 | 1498 | 3305.998 | **1670** | 3348.848 | **+192** |
| `poi-005373` | 1464 | 1473 | **1478** | **1478** | 3301.949 | 3321.655 | 1510 | 3290.098 | **1670** | 3348.848 | **+192** |
| `poi-006302` | 1464 | 1473 | **1478** | **1478** | 3301.949 | 3321.655 | 1678 | 3355.405 | **1716** | 3362.565 | **+238** |

H1 timeline, 3,481 bars. Completion close **2025-07-30 15:00 UTC**; the
neckline is cleared by **19.706** (3301.949 vs 3321.655); the second peak
(3,333.815) sits in the POI body, ATR ≈ 8.39 at completion (E1 `gap_atr`
0.03693 for a 0.31 gap), so the E zone band is ≈ ±4.2.

Four clocks, all measured, and only one of them is E's:

| Clock | Value | Meaning |
|---|---|---|
| **Break clock** | completion 1478, §24 last bar **1493** | E1A is correct: the pair is knowable at 1478 and the break is live there |
| **Arm clock** | 1498 / 1510 / 1678 | the D1 POI became a product thesis 20–200 H1 bars after completion |
| **Menu clock** (the binding one) | anchor **1670 / 1670 / 1716** | first H1 close at/after the sweep close (2025-08-12 / 08-14) |
| **Episode window** | 2025-09-04 / 09-04 / 09-06 (≈390 H1 bars) | sweep D1 bar + `MENU_EXPIRY_BARS` (20 D1) |

**Consequences, all measured:**

1. **E's 15-bar window closed 177 / 177 / 223 H1 bars before the menu's first
   evaluation bar** (1493 vs 1670/1716). No expiry rule inside E can bridge it.
2. **The break state is gone at the anchor.** Anchor closes are 3348.848 and
   3362.565 — **27.2 and 40.9 ABOVE the neckline**. (It was still broken at the
   arm bar for two POIs: 3305.998 and 3290.098, 15.7 / 31.6 below. The third,
   3355.405, is already 33.8 above.)
3. **The pair is not in the swing list at the anchor.** `_detect` reads
   `highs[-2:]` (`trigger_e_rsi_divergence.py:163`); at bar 1670 those are the
   recent highs near 3,348, not 1464/1473. Relaxing `peak2 ≥ from_bar` alone
   cannot resurrect the pattern — it would change nothing (§3.2).
4. **The neckline is broken again inside the episode window:** 12 H1 closes
   below 3321.655, first at **bar 1802, 2025-08-19 17:00 UTC, close 3317.315**
   (min 3313.825 in the window). That is 324 bars after peak2 and 132 bars after
   the anchor — the only raw material any "carry the pattern" rule could use.
5. **C3 is not resolvable from the exported artifacts.** `episodes.csv` carries
   no zone columns, and a fresh one-batch D1 detection does not reproduce the
   product POIs (different ids, 0 passed), so the body bounds are **not
   measured** here. What *is* measured bounds them: the E zone gate puts peak2
   inside `[bottom − 0.5·ATR, top + 0.5·ATR]` ⇒ `bottom ≤ 3338.0`,
   `top ≥ 3329.6`. Whether the body reaches down to 3317.315 (the carry close)
   is **Q4**, and no option below depends on guessing it.

**Correction to the E1 note's framing** (conclusion unchanged): E1 measured the
gap against the **arm bar** (+20/+32/+200). Against the product's real
evaluation anchor it is **+192 / +192 / +238**, because the menu waits for the
sweep. The residual is the same class — **episode chronology** — and it is
larger, not smaller.

---

## 2. Intended story vs the measured order

The frozen story (R1 §7, `BRANCH_E_STORY_CARD.md` §1) is **sweep-first**:

```
D1 POI armed → R2 sweep of the POI (episode opens) → LTF structure forms AT the
swept zone → double top/bottom + RSI divergence there → first body close below
the neckline → LIMIT at the neckline
```

E's own admission agrees: E is a **DAY** trigger, D1 detection → **H1**
confirmation, evaluated only on bars at/after the sweep
(`_route_for` → `from_bar = sweep anchor`), inside the sweep's D1 window, with
C3 requiring the completion close inside the POI body.

The measured order is **pattern-first**:

```
pattern completes 2025-07-30 → POI arms 2025-07-31/08-01/08-12 →
sweep 2025-08-12/08-14 → menu evaluates from the anchor, 192–238 bars later
```

These are not two clocks that drifted apart (C1) or a scan window that started
before its own data existed (E1A). They are **two different stories**: a pattern
that formed while the POI was still a detection hypothesis, versus a
confirmation the menu is designed to wait for. The frozen rules pick the second
story — and they do it *before* E is consulted (`from_bar`), not inside E.

**Therefore:** any rule that attaches this pattern must decide, explicitly, that
a pre-sweep pattern may be **carried into** a post-sweep episode. That is a new
product rule, not a repair of E, and §3 measures what it would actually buy.

---

## 3. Options

All five preserve: EQH 4.5 pips, RSI(14)/Wilder, the 0.5×ATR zone band, E1A,
C3, the tier table `E ∈ _DAY_TRIGGERS \ _TIER_ADF`, session/ONE-STORY/risk.
No option touches another trigger.

### 3.1 E2-1 — **Episode-anchored attachment (status quo, formalised)** — RECOMMENDED

E may attach only when it **completes on a bar at/after the episode anchor**,
with the pattern visible in the swing list at that bar. Nothing changes in code:
this is what `evaluate()` already enforces via `from_bar`, `highs[-2:]` and the
§24 window.

- **Measured effect:** 0 completions in this window (unchanged from E1).
- **Frozen artifact touched:** none. `LOCKED_DECISIONS` needs no §24d — the rule
  already exists; this note only records *why* no amendment is admissible.
- **Lookahead:** prefix-safe by construction (pure function of `candles ≤ bar`,
  `swings`, `zone`, `from_bar`).
- **Cost:** E stays evaluated ~14k times per 6m and never fires; the scorecard
  word `DARK_IN_WINDOW` remains accurate.

### 3.2 E2-2 — Drop `peak2 ≥ from_bar`, keep E's 15-bar expiry — **INERT, reject**

- **Measured effect:** 0. The pair is not in `highs[-2:]` at any in-window
  evaluation bar, and even if it were, the §24 window closed at 1493 — 177 bars
  before the earliest anchor.
- **Cost:** a deleted ownership gate with no measured benefit; it would make the
  trigger read pre-episode structure without changing a single outcome. Reject as
  net-negative.

### 3.3 E2-3 — Carry-forward with E pattern memory — **reject on §24 + staleness**

Keep a per-POI memory of a completed-but-unused E pattern; on each confirmation
bar after the anchor, if the neckline is still broken (close below it) re-emit
with `completion_index = current bar`.

- **Measured effect:** exactly **one** eligible bar per POI — bar **1802,
  2025-08-19 17:00 UTC, close 3317.315** (7.8 below the neckline, 324 bars after
  peak2, 132 bars after the anchor). 12 bars in the window qualify; the first
  wins (§12 chronology).
- **Why reject:** (a) it re-dates a completion by 324 bars and turns §24's
  15-bar validity into the episode's 390-bar window — a §24 change with no
  measurement to justify it; (b) the emitted signal would be a LIMIT at a
  3321.655 neckline with a stop at a 3,333.815 peak from three weeks earlier —
  the "double top at the swept POI" the story requires is no longer what is being
  traded; (c) it needs a new cross-episode store (the first stateful E in the
  trigger layer) plus a retirement rule for the "close recovers above the
  neckline" case; (d) its payoff is **one** candidate whose C3 status is
  unmeasured (Q4) and whose distance from the zone is ~16 price units against a
  ±4.2 band.

### 3.4 E2-4 — Re-evaluate E at the arm bar / re-date the completion — **reject on §24**

At the arm bar two of three POIs still show a close below the neckline
(3305.998 and 3290.098), so an arm-bar re-evaluation looks attractive.

- **Measured effect on the product path:** 0 — the menu never evaluates at the
  arm bar; it starts at the sweep anchor, where all three closes are above the
  neckline. Only the engine's `scan_route` path evaluates at the arm bar, and that
  is not the E book's path.
- **Why reject:** re-dating 1478 → 1498/1510 resets E's expiry by 20–32 bars
  (a §24 change), and it would emit a signal whose break is already 20–32 bars
  old. It buys a completion on a path that does not exist and changes the
  meaning of `completion_index`.

### 3.5 E2-5 — Product-OFF (`_DAY_TRIGGERS` no longer contains E) — **Architect alternative**

- **Measured effect:** 0 completions by design; E stops being evaluated
  (14,161 → 0 product evaluations on this window).
- **Cost:** one tuple (`product_menu_mtf.py:243`) + scorecard wording
  ("not offered"); trigger, tests and E1A stay intact for research. Precedent:
  `BRANCH_C_DESIGN_LOCK.md` C3 and `BRANCH_D_OFF_FORMAL_NOTE.md`.
- **Why it is the alternative, not the recommendation:** E is **rare, not
  broken**. Its detector works (superset S7 0 → 3 after E1A; 3 real signals), and
  the intended sweep-first order is untouched: a pair forming after its own
  sweep would complete normally — none formed in six months, and this window's
  single instance was chronologically misordered. Removing E would trade an
  accurate `DARK_IN_WINDOW` for a policy statement the evidence does not require.

---

## 4. RECOMMENDED: E2-1 — episode-anchored attachment, no amendment

**Statement.** A Trigger E pattern attaches to a POI episode **only** if it
completes on a bar inside that episode's confirmation window, with both peaks
already published by `detect_swings` at the evaluation bar. A pattern that
completed before the episode's sweep is **not** carried into it, re-dated, or
re-armed.

**Why E2-1**

1. **It is the frozen story.** Sweep → structure at the zone → break. The
   alternative order (pattern → sweep) is a different trading idea and would need
   its own design lock, not an exception inside E.
2. **Every alternative is either inert or a §24 change** — measured, not argued:
   E2-2 fires 0; E2-4 fires 0 on the product path; E2-3 fires once at bar 1802
   only by extending a 15-bar validity to 324 bars.
3. **It keeps E honest.** The scorecard's `DARK_IN_WINDOW` then means what it
   says: admitted, evaluated, and simply not present in this window's order.
4. **Zero blast radius** — no code, no constant, no test, no tier.
5. **It preserves the C1/E1A principle chain** without stretching it: C1 moved a
   clock to knowability, E1A moved a scan to knowability. E2 moves nothing —
   because the remaining gap is not observability, it is **ordering**, and
   ordering is a product story, not a clock.

### Normative rules (R1–R8) — what the lock means

- **R1 — No pre-anchor attachment.** `completion_index ≥ from_bar` and the pair
  must be in the swing list at the evaluation bar. No pattern memory, no
  carry-forward, no retro-dating.
- **R2 — Expiry stays E's own.** `TRIGGER_E_EXPIRY = 15`, counted from
  `completion_index`. Not re-anchored to the sweep, the arm bar, the episode
  window or the D1 close.
- **R3 — C3 unchanged.** The completion bar's **close** must be inside the POI
  body (`in_between.trigger_in_between`, inclusive, no band).
- **R4 — E stays stateless.** `evaluate()` remains a pure function of
  `(candles ≤ bar, swings, zone, from_bar)`; no new store, no cross-episode
  state, no adapter change.
- **R5 — Admission unchanged.** `E ∈ _DAY_TRIGGERS`, `E ∉ _TIER_ADF`,
  `PRODUCT_MENU_TIERS` untouched; E remains chronological-first-valid (§12) and
  one-shot.
- **R6 — Pattern gates unchanged.** `h2.level ≥ h1.level`, EQH 4.5 pips,
  zone band ±0.5×ATR, `r2 < r1`, E1A's `knowable_at` break search.
- **R7 — Recording.** The signal keeps `peak1_index`, `peak2_index`,
  `knowable_at`; the E funnel keeps reporting `evaluations / completions /
  c3_rejects / routes / places / fills` so a future window is comparable. Any
  additional column (e.g. `zone_low/high` on `episodes.csv`, Q3) is
  measurement-only and needs its own authorisation.
- **R8 — Claim wording.** Scorecard E row stays `DARK_IN_WINDOW` with the
  qualifier **"episode chronology, not a break-clock defect"**; "impossible
  forever" remains forbidden (E is rare, and the sweep-first order is untested
  only because no post-sweep pair occurred).

### Lookahead / as-of safety

E2-1 adds nothing to read: the trigger already reads only `candles[0..bar]`,
swings published at `≤ bar − N`, and `from_bar`. R1 makes the exclusion explicit
rather than incidental. **E2-3 would also be lookahead-safe** (it reads only past
bars) — it is rejected for *semantics* (re-dated completion, §24 stretch), not
for lookahead; that distinction matters if the Architect ever revisits it.

---

## 5. Blast radius and success metrics

| Option | Files | Nature | E product completions, same 6m |
|---|---|---|---|
| **E2-1** (recommended) | none | — (design record only) | **0** (measured, unchanged) |
| E2-2 | `trigger_e_rsi_divergence.py` | gate deletion | 0 |
| E2-3 | trigger + adapter/menu | new state + §24 change | 1 (bar 1802), C3 unknown |
| E2-4 | trigger | re-dating + §24 change | 0 on the menu path |
| E2-5 | `product_menu_mtf.py` tuple + card | admission removal | n/a (not evaluated) |

**Success metrics (engineering only — no PF, no expectancy, no fill claim):**

- **S1 — unchanged and pre-registered as NOT met by any option:**
  `1 ≤ E completions ≤ 3` on the frozen 6m. Measured **0**. E2-1 accepts 0 as
  the correct outcome *for this window*; no option in §3 reaches 1 without
  either a §24 change (E2-3/E2-4) or a deleted gate (E2-2), which S1's own
  design did not authorise.
- **S2 — reachability evidence for a future window (data, not code):**
  at least one qualifying pair whose `completion_index ≥ from_bar` inside its own
  episode. Pre-registered reading: if a later window produces such a pair and E
  still completes 0, the defect moves back inside the trigger and E2 must be
  reopened. On this window: **0 such pairs** (all three grandfathered pairs
  complete before their anchor).
- **S3 — only if E2-5 is accepted:** 0 E evaluations, `E ∉ _DAY_TRIGGERS`
  asserted in `test_product_menu_mtf.py`, card says "not offered".

**What must NOT be reported from this note:** any claim that E is reachable,
that E2 "fixed" the window, or that the 3 superset signals are product signals.
The 3 signals are real trigger output at bar 1478; they are **not** episode-owned.

---

## 6. Non-goals (explicit)

- **No EQH change** — 4.5 pips stays; no ATR-relative equality, no
  pattern-specific tolerance, no "near-equal" band.
- **No RSI change** — period 14, Wilder fold, `r2 < r1` untouched; no slope or
  threshold.
- **No E1 revert** — E1A's knowability anchor stays as accepted; its scan
  window, bar gate and `knowable_at` stamp are not touched by E2.
- **No session / ONE-STORY / C3 / risk / spread / R7 rewrite.**
- **No tier change** — E stays DAY-only; no E injection onto H4/H1/M15.
- **No trigger-memory precedent** — E2 does not create a general "patterns may
  outlive their episode" mechanism for A–F.
- **No threshold fishing** — no window widening, no "carry N bars" parameter
  chosen to make this one pattern fit.
- **No other tag touched** (A/B/C/D/F are complete; F7 untouched).
- **No PF, expectancy, win-rate or edge claim.**

---

## 7. Open questions for Architect

1. **Accept E2-1 (no amendment, E stays `DARK_IN_WINDOW`)?** This is the
   recommendation: the residual is ordering, not a clock, and every alternative
   either fires 0 or changes §24.
2. **Or accept E2-5 (product-OFF) instead?** Cheaper claim, discards a trigger
   whose only measured defect is rarity. If chosen, the implementation is one
   tuple + card + one assertion, scheduled separately.
3. **Zone-body export.** `episodes.csv` has no `zone_low/zone_high`; C3's
   outcome for the carry bar (3317.315) is therefore unmeasured (Q4 of §1). Add
   the columns to the E harness (measurement-only) so any future chronology
   question is answerable without a re-run? Recommended: yes, next time the
   harness is touched for any reason.
4. **Is E2-3 worth its own design lock?** If the Architect wants a
   "pattern may outlive its episode" product idea, it needs: a completion
   re-dating rule, a new §24 anchor, a retirement rule, and a C3 measurement.
   Not recommended on this evidence (one candidate, 324 bars stale).
5. **Window policy.** S2 is a *data* condition and 6m produced zero post-sweep
   pairs. Is a longer or different window in scope for a data-only reachability
   check, or does E stay `DARK_IN_WINDOW` until a live window supplies one?
6. **Erratum handling.** The E1 note measures the gap against the arm bar
   (+20/+32/+200). Should that note carry an inline erratum pointing at §1 of
   this document (product anchor: +192/+192/+238), or is a pointer from here
   enough? (Conclusion is unchanged either way.)

---

## 8. DESIGN_LOCK_STATUS

```
DESIGN_LOCK_STATUS: PASS
RECOMMENDED_OPTION: E2-1 — episode-anchored attachment, no amendment
E2_DESIGN_STATUS: PASS (design lock; recommendation pending acceptance)
```

---

## Governance

- This note is the deliverable; **no production code, test, constant, tier
  table or harness was changed** (`LOGIC_CHANGED: NO`, `CODE_CHANGED: NO`).
  The only added file besides this note is the read-only probe
  `06_RESEARCH/scripts/e2_episode_chronology_probe.py` (artifact
  `results/e2_design/`, gitignored).
- `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` carry a
  2026-11-30 E2 design-lock entry.
- **No `LOCKED_DECISIONS` edit is proposed**: E2-1 changes no rule. A §24d entry
  is only warranted if an option that changes a frozen rule (E2-3/E2-4/E2-5) is
  accepted — then it must be dated, with its own pre-registered measurement.
- **NEXT = Architect accept E2-1 (or rule E2-5 / commission E2-3) → no
  implementation is authorised by this note.** Nothing is committed.
