# E1 — DESIGN LOCK: Neckline Break vs Swing Knowability (Trigger E)

**Status:** DESIGN LOCK — awaiting Architect option acceptance.
**`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`** (no production code in this task).
**Recommended option:** **E1A — knowability-anchored break search** (§4 below).
**Authority:** Lead Architect *E1 DESIGN LOCK ONLY*.
**Upstream evidence:** `06_RESEARCH/BRANCH_E_CLOSEOUT_6M_REPORT.md` (verdict
`DARK_IN_WINDOW`, 0/0/0/0/0 on 14,161 evaluations and 285,984 superset rows),
`06_RESEARCH/BRANCH_E_STORY_CARD.md` (intended E story, as-coded gate order,
EQH role, non-goals), `06_RESEARCH/results/branch_e_closeout_6m/neckline_probe.json`
(3/3 `BREAK_BEFORE_KNOWABLE`, break lag 3 bars).
**Frozen window (re-used, not re-picked):** exec 2025-06-01 → 2025-11-30 UTC on
M5, warm-up 2025-05-01 (the same 6m window as the E close-out).
**Precedent:** `06_RESEARCH/BRANCH_C_DESIGN_LOCK.md` (C1 — observability-anchored
validity window for Trigger C, same class of defect: frozen "first event" +
frozen confirmation lag jointly unsatisfiable).

---

## 1. Problem (measured)

Trigger E requires two adjacent H1 swing highs within the §2 EQH tolerance
(4.5 pips), the second at a swept D1 POI with RSI(14) divergence, and then the
**first body close below the neckline** (the lowest low between the peaks). The
trigger's `_detect` function evaluates the break check on every confirmation bar
`bar`, but the swing pair is only visible in the swing series once the second
peak is **knowable** — `N_BAR_HTF = 5` bars after its fractal (§27).

| Fact | Value | Code citation |
|---|---|---|
| Break search range | `range(h2.candle_index + 1, bar)` | [`trigger_e_rsi_divergence.py:188`](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/triggers/trigger_e_rsi_divergence.py#L188) |
| Earlier-break guard | `any(close < neckline for i in range)` → `return None` | [`trigger_e_rsi_divergence.py:188-189`](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/triggers/trigger_e_rsi_divergence.py#L188-L189) |
| Swing visibility | fractal at index `i` appears in `detect_swings` only when `i ≤ len(series) - 1 - N` | [`structural_swing_detector.py:59`](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/detection/structural_swing_detector.py#L59) |
| `N_BAR_HTF` | **5** (D1 / H4 / H1) — frozen §27 | [`locked_constants.py:167`](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/config/locked_constants.py#L167) |
| `EQH_EQL_TOLERANCE` | **4.5 pips** (0.45 price units) — frozen §2 | [`locked_constants.py:98`](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/config/locked_constants.py#L98) |
| `TRIGGER_E_EXPIRY` | **15** bars from pattern completion — frozen §24 | [`locked_constants.py` / `trigger_expiry.py:67`](file:///d:/Gold%20Scripts/MQL5/SMC/04_SRC/smc/triggers/trigger_expiry.py#L67) |

**The arithmetic conflict.** If peak 2 is at H1 index `P`:
- The neckline break can occur as early as `P + 1`.
- The peak is **not knowable** until `P + 5`.
- The trigger's `_detect` first runs with the pair at `bar = P + 5` (the
  earliest bar `detect_swings` can include the peak).
- At that bar, the earlier-break guard scans `range(P + 1, P + 5)` — a 4-bar
  window of past closes. If any close was below the neckline in that window,
  the trigger returns `None` ("the break already happened").
- For the break to pass, it must happen at **exactly** `bar = P + 5` or later.

**Measured (6m window, the only qualifying double top in 6 months):**

| Fact | Value |
|---|---|
| Peak pair (H1 indices) | 1464 / 1473 |
| Gap | 3.1 pips (inside 4.5-pip tolerance) |
| RSI divergence | 56.2015 → 56.0208 (bearish) |
| Neckline | 3321.655 |
| First neckline break | index **1476** (peak2 + **3**) |
| Peak2 knowable at | index **1478** (peak2 + **5**) |
| Classification | **BREAK_BEFORE_KNOWABLE** (3/3 unique pairs) |

Source: [`neckline_probe.json`](file:///d:/Gold%20Scripts/MQL5/SMC/06_RESEARCH/results/branch_e_closeout_6m/neckline_probe.json),
[`branch_e_neckline_probe.py`](file:///d:/Gold%20Scripts/MQL5/SMC/06_RESEARCH/scripts/branch_e_neckline_probe.py).

The neckline breaks **2 bars before** the second peak is knowable. By the time
E can see the double top, the neckline break is already in the past, and the
"no earlier break" guard correctly (by the frozen rule) rejects it.

**This is structurally identical to the C1 defect.** C's validity window
started from a terminal swing that was not yet knowable, making the window
expire before detection. E's break-search starts from a peak swing that is not
yet knowable, making the first break invisible. Both are frozen "first event"
rules meeting the frozen §27 confirmation lag, and both are policy conflicts,
not bugs.

---

## 2. Intended flowchart story vs as-coded guard

### Intended story

The designer's intent (STORY_CARD §1): when two swings form a double top at a
POI with RSI divergence, the **first body close below the neckline** is the
trigger. "First" is the narrative meaning: the break is the trade signal, and
it must not be a re-break of a neckline already broken.

### As-coded

The `_detect` function implements "first" literally: scan every close from
`peak2 + 1` to `bar - 1`; if any was below the neckline, the break already
happened, so do not emit. The trigger only emits on the **exact bar** of the
first close below the neckline.

The guard's scan window starts at `h2.candle_index + 1` — the bar after the
second peak's **base candle** index. But on H1, that swing does not exist in
the swing list until `h2.candle_index + N_BAR_HTF` bars later. The guard
therefore scans a window of bars during which the trigger **cannot possibly
have been evaluated**, because the pair was invisible. If the break landed in
that invisible window, E will never fire.

The design intent of "first" was "the first break the trigger can observe."
The as-coded implementation is "the first break that physically occurs." The
gap is exactly `N_BAR_HTF` bars of observation blindness, and it is the gap
that kills the only qualifying pattern in six months.

---

## 3. Options

| # | Option | Earlier-break scan starts at | What becomes observable | Frozen artifact edited | Blast radius | Reachable after? |
|---|---|---|---|---|---|---|
| **E1A** | **Knowability-anchored break search** — the earlier-break guard scans from the bar the second peak is **knowable** (`h2.candle_index + N(tf)`) instead of from `h2.candle_index + 1`; the trigger can only fire on that bar or later | `h2.candle_index + N(confirm_tf)` | breaks at or after knowability | `LOCKED_DECISIONS` §24 E (anchor **semantics** — the number 15 is untouched) | 1 file: `trigger_e_rsi_divergence.py` (the `_detect` function, ~3 lines); tests | **Yes** |
| E1B | **Re-scan on knowability** — on the bar `h2.candle_index + N(tf)`, if a break occurred in `[peak2 + 1, peak2 + N)`, accept it retroactively as the "first break" and emit on the knowability bar | `h2.candle_index + 1` (unchanged), but break in lag window is accepted at knowability bar | breaks in lag window + at/after knowability | `LOCKED_DECISIONS` §24 E (break retroaction semantics) | 1 file + same lines | **Yes** |
| E1C | **Product-OFF** — remove E from `_DAY_TRIGGERS`; state "not offered" on the scorecard | n/a | nothing | `_DAY_TRIGGERS` tuple + master card | 1 tuple, 1 claim | **No** (by design) |

### Option analysis

**E1A — Knowability-anchored break search** (recommended)

The break search window changes from `range(h2.candle_index + 1, bar)` to
`range(knowable_at, bar)` where `knowable_at = h2.candle_index + N(confirm_tf)`.
On the bar the pair becomes knowable (`bar = knowable_at`), the range is empty
(`range(knowable_at, knowable_at)` = nothing), so no earlier break is detected.
The trigger then checks `candles[bar].close < neckline`: if the close at the
knowability bar is below the neckline, it fires. If not, subsequent bars check
`range(knowable_at, bar)` — only breaks the trigger could have observed.

This is the C1 principle applied to E: "a first-event check should not scan
bars during which the pattern was structurally unobservable." The number 15
(`TRIGGER_E_EXPIRY`) is untouched. The break is still required to be "first"
— but first among bars E could have seen, not first among all bars.

**E1B — Re-scan on knowability (retroactive acceptance)**

Instead of narrowing the scan, this option accepts a break that occurred during
the lag window. On the bar `knowable_at`, the trigger scans `[peak2 + 1, bar)`,
finds the break at peak2 + 3, and instead of rejecting, **emits with
`completion_index = knowable_at`** (not the break bar). The entry price is
still the neckline; the stop is still at peak2.

This is semantically richer than E1A: E1A says "pretend the lag window didn't
happen for the break search"; E1B says "acknowledge the break happened during
the lag, but date the signal to when the trigger could first know about it."

The difference matters only when the neckline is broken in the lag window
**and again at the knowability bar**: E1A would emit on the later break; E1B
would retroactively accept the earlier one. In practice, if the close is below
the neckline at the knowability bar, both options fire. If the close recovers
above the neckline by the knowability bar, E1B still fires (retro-accepting
the lag-window break) while E1A does not (no break visible in its scan).

**E1A is simpler and more conservative** — it only fires when the break is live
at or after knowability. E1B fires even when price has already recovered, which
may be undesirable.

**E1C — Product-OFF**

Remove E from `_DAY_TRIGGERS`. E has 0 completions and the EQH tolerance makes
the pattern genuinely rare. This is cheap and honest, but abandons a trigger
whose detector works (66 RSI-divergent zone-relevant bars in 6 months) and whose
only blocker is a knowability arithmetic — the same class as C1, which was
accepted.

---

## 4. RECOMMENDED: E1A — Knowability-anchored break search

**Statement.** E's "first neckline break" guard should not search bars during
which the second peak did not exist as data. The break search should start at
the bar the peak becomes knowable, keeping the "first break" semantics intact
for all bars E can actually evaluate.

**Why E1A and not the alternatives**

1. **It resolves the contradiction directly.** The defect is that the
   earlier-break guard scans bars before the pattern is observable. E1A starts
   the scan at observability. E1B retroactively accepts a pre-observability
   break — a more complex semantic.
2. **It changes no frozen number.** `TRIGGER_E_EXPIRY = 15`,
   `N_BAR_HTF = 5`, `EQH_EQL_TOLERANCE = 4.5`, `MENU_EXPIRY_BARS = 20`, the
   0.5×ATR zone band, RSI(14)/Wilder, and C3 are all untouched.
3. **It follows the C1 precedent.** C1 was accepted as "the knowability
   anchor is the same existing convention applied where it was missing"
   (`BRANCH_C_DESIGN_LOCK.md §3.3`). E1A applies the same principle to E's
   break search rather than C's validity window — the mechanism differs, but
   the concept is identical.
4. **It is conservative.** E1A never fires on a recovered-above-neckline bar
   (E1B does). It never retro-dates a break. The signal is always at or after
   the bar the pair is knowable.
5. **Blast radius is one trigger, one function.** The edit is in `_detect`,
   lines 188-189. No other trigger, no tier table, no risk path, no constants
   file.
6. **The expiry is naturally appropriate.** `TRIGGER_E_EXPIRY = 15` is counted
   from `completion_index` (the break bar). Under E1A, `completion_index ≥
   knowable_at = peak2 + 5`, so the 15-bar life starts no earlier than when the
   pair is first visible. The expiry was always correct — it was the break
   search that was anchored too early.

### Normative rules

**R1 — Knowability-anchored break search.** The earlier-break guard in
`_detect` scans from `knowable_at = h2.candle_index + N(confirm_tf)` instead of
from `h2.candle_index + 1`, where `N(confirm_tf)` is the frozen §27
confirmation window (`Timeframe.n_bar_confirmation(tf)`: 5 for D1/H4/H1, 3 for
M30 and below). This means the guard only rejects when a close below the
neckline occurred on a bar during which the pair was observable.

**R1a — N-source: confirmation timeframe, not execution timeframe.** Same trap
as C1: `TriggerContext.execution_timeframe` is always M5 (the router does not
populate it). `N` must be read from the confirmation series' timeframe:
`Timeframe.n_bar_confirmation(context.swings[-1].timeframe)` or equivalent. At
least two swings exist whenever `_detect` reaches this point (the function
returns early at line 151 if `len(highs) < 2`). A fail-loud assert covers
the impossible case.

**R2 — First-break semantics preserved.** The trigger still requires the break
to be the **first** close below the neckline among the visible bars. It still
emits on the **exact bar** of that first visible break. The neckline
calculation is unchanged (`min low between peaks`). The "earlier break" guard
is tightened, not removed.

**R3 — Admission unchanged.** E stays in `_DAY_TRIGGERS` and out of
`_TIER_ADF`; DAY stays D1 → H1; no new tier row, no new confirmation TF, no
router change. E is still chronological first-valid (§12) and subject to the
one-shot episode.

**R4 — Pattern gates unchanged.** `h2.level ≥ h1.level`, `within_pip_tolerance`,
`h2.candle_index ≥ context.from_bar`, zone band `± 0.5×ATR`, RSI divergence
`r2 < r1` — all byte-identical.

**R5 — Plan geometry unchanged.** Entry = neckline (LIMIT); stop =
`structural_sl(h2, +0.3×ATR)`; `expiry_bars = 15`.

**R6 — Completion semantics unchanged.** `completion_index` is the neckline-
break bar (always ≥ `knowable_at`). C3's `in_between` gate on the completion
close remains the product validity condition.

**R7 — Neckline calculation anchored to true peaks.** The neckline is
`min(c.low for c in candles[h1.candle_index + 1 : h2.candle_index + 1])`.
Both `h1` and `h2` are in the swing list, so their indices are known. The
neckline uses actual price data between the peaks, not future bars. No change.

**R8 — Nothing else moves.** A, B, C, D, F windows; `window_bars_for`;
`poi_give_up_bars()`; `MENU_EXPIRY_BARS`; §23 order expiry; the risk/session/
spread/ONE-STORY path; `PRODUCT_MENU_TIERS`; `_TIER_ADF`;
`locked_constants.py` values (including `TRIGGER_E_EXPIRY = 15`,
`N_BAR_HTF = 5`, `EQH_EQL_TOLERANCE = 4.5`); TP/SL/BE/age path. All frozen.

**R9 — Instrumentation.** The emitted signal carries `knowable_at` in `data`
next to `peak1_index` and `peak2_index`, so a later audit can reconstruct the
break window without re-deriving N.

---

## 5. Lookahead / as-of safety

**Prefix-safe by construction.** `_detect(context, candles, swings, bar, zone)`
receives the swing list built from `detect_swings(prefix)`, which cannot contain
a swing younger than `len(prefix) - 1 - N`. The function:

1. Reads swings with `candle_index < bar` (line 149) — causal.
2. Reads candles in `[h1 + 1, h2 + 1]` for the neckline (line 187) — both
   indices < bar, causal.
3. Under E1A, reads candles in `range(knowable_at, bar)` for the earlier-break
   guard — `knowable_at = h2 + N ≤ bar` (the swing exists in the list only if
   this is true), causal.
4. Reads `candles[bar].close` for the current break check (line 190) — the
   current bar, causal.

No `bar + k` read, no whole-series detection, no price from future bars.
`knowable_at` is a pure function of `(h2.candle_index, N(tf))` — two integers
at or before `bar`.

**E1A never admits a bar earlier than the current reality.** Under the
existing code, E can only see the pair at `bar ≥ h2 + N`. E1A's break search
starts at `h2 + N` — exactly the bar the pair enters the series. It neither
advances nor delays detection; it aligns the break guard with what the
detector already enforces.

**E1B would also be prefix-safe** (the retroactive break is in the past), but
it introduces a semantic where a signal is emitted on a bar whose price may
have already recovered above the neckline — which is not a lookahead issue but
a stale-break issue.

---

## 6. Blast radius

| File | Change | Nature |
|---|---|---|
| `04_SRC/smc/triggers/trigger_e_rsi_divergence.py` | In `_detect`: replace `range(h2.candle_index + 1, bar)` with `range(knowable_at, bar)` where `knowable_at = h2.candle_index + N(confirm_tf)`. Add `knowable_at` to `_DoublePattern.data`. ~3-5 lines. | logic (break-search anchor) |
| `04_SRC/tests/test_trigger_e*.py` | New tests: knowability-anchored break, no-fire-before-knowable, fire-at-knowable, dead-after-earlier-visible-break, N-source trap. | tests |
| `00_LOCKED/LOCKED_DECISIONS.md` | §24 E row: dated anchor clarification for the break-search semantics. §0 register row. | docs |

**Explicitly not edited:** `locked_constants.py`, `product_menu_mtf.py`,
`structural_swing_detector.py`, `trigger_expiry.py`, `swing.py`,
`compatibility_matrix.py`, any A/B/C/D/F trigger, any risk/execution module,
`_TIER_ADF`, `_DAY_TRIGGERS`, EQH tolerance, RSI period, the zone band.

**Revert:** one `range()` argument change in `_detect` restores today's exact
behaviour (0 completions). No data migration, no state, no config.

---

## 7. Success metrics (engineering only — no PF, no expectancy)

- **S1 (required):** E completions on the **same frozen 6m window** (exec
  2025-06-01 → 2025-11-30, warm-up 2025-05-01, same composition) **`> 0`**.
  Pre-registered expected range: **1 ≤ completions ≤ 3**, because the neckline
  probe found 3 unique qualifying (POI × pair) rows, all with
  `BREAK_BEFORE_KNOWABLE` and break lag 3 (knowable_at − break = 2 bars). Under
  E1A the break at index 1476 is **not** in the guard's scan range (the scan
  starts at 1478), and the trigger evaluates `candles[1478].close < neckline`:
  if the close at that bar is still below 3321.655, E fires. The superset's 66
  RSI-valid rows all share the same peak pair, so the upper bound is 3 (one per
  POI). `> 3` is **fail-loud** (the break anchor is wrong or a new pair appeared).
- **S2 (optional, reported not scored):** E routes / placed / fills on the same
  window. These pass through the unchanged menu window, risk, session, spread
  and C3 gates; a completion with 0 routes is a valid outcome and must not be
  "fixed."

---

## 8. Non-goals (explicit)

- **No EQH change.** `EQH_EQL_TOLERANCE` stays 4.5 pips; no ATR-relative
  equality, no pattern-specific tolerance, no "near-equal" band.
- **No RSI retune.** Period 14 and the Wilder fold are untouched; no divergence
  threshold, no slope requirement.
- **No TRIGGER_E_EXPIRY change.** The 15-bar window is frozen and its anchor
  (the break bar / `completion_index`) is unchanged — only the break-search
  guard's internal scan range is narrowed.
- **No tier change.** E stays DAY-only (D1 → H1); H4/H1/M15 never get E.
- **No C3 / session / ONE-STORY / R7 / spread / news softening.**
- **No other tag** (A/B/C/D/F) is analysed, fixed, opened or closed here.
- **No PF, expectancy, win-rate, edge.** Counts, geometry and death reasons
  only.
- **No F7 reopen.** F7 (session resubmit) is complete and accepted.
- **No threshold fishing:** the knowability anchor is N(tf), a frozen structural
  constant, not a fitted parameter.

---

## 9. Open questions for Architect

1. **Accept E1A (knowability-anchored break search)?** E1A narrows the
   earlier-break guard's scan to bars during which the pair was observable.
   Same principle as C1, same class of defect. If declined, E1C (product-OFF)
   is the fallback — E stays DARK with no code change.

2. **Generality: declare the knowability principle for all swing-anchored
   first-event gates?** C1 moved a validity **window** anchor; E1A moves a
   break-search **scan** anchor. Both are "do not check for events before the
   pattern was knowable." Should §24 carry a standing principle ("swing-derived
   first-event checks start at observability"), or is each trigger scoped
   individually? Recommendation: scope to E now, record the principle.

3. **Conservative bound (R1a).** Same §18 asymmetry as C1: a swing **high**'s
   base candle = fractal (knowable at exactly `+ N`); a swing **low**'s base
   candle may be one bar before the fractal (knowable at `+ N + 1` in the worst
   case). E1A uses `+ N`, which is exact for bearish E (double top → scan
   starts at the high's knowability) and conservative-by-one-bar for bullish E
   (double bottom → inverted highs are real lows). Accept, or require
   `max(h2.candle_index + N, h2.confirmed_index)` where `confirmed_index` is
   the swing validation bar? Recommendation: accept R1a — it can only shorten
   the blind window by one bar, never lengthen it.

4. **Card reading.** On acceptance, should the §24a E row say "routable and
   reachable; live = may fire on the DAY/H1 wiring" (the C wording), or stay
   DARK until the implementation measurement confirms completions > 0?

5. **Success criterion.** Confirm `1 ≤ E completions ≤ 3` on the frozen 6m
   window as the engineering acceptance criterion, with routes/fills reported
   but not required (S2). If the Architect wants a fill as the criterion, E
   must first pass the unchanged C3/risk/session gates — not guaranteed.

6. **Fallback.** If the break-search anchor is not to be amended, confirm
   **E1C (product-OFF)** as the recorded disposition.

---

## 10. DESIGN_LOCK_STATUS

```
DESIGN_LOCK_STATUS: PASS
```

---

## Governance

- This note is the deliverable; **no production code, no test, no constant and
  no tier table was changed** (`LOGIC_CHANGED: NO`, `CODE_CHANGED: NO`).
- `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` carry an
  E1 design-lock-pending entry after this note.
- **NEXT = Architect accept an option (E1A recommended, E1C fallback) → a
  separate IMPLEMENT task** with the §7 test plan and the same-window re-measure
  by the E close-out harness. No implementation is authorised by this note.
