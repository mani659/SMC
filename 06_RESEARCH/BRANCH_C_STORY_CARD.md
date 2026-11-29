# BRANCH C — STORY CARD (intended ending-diagonal story vs the as-coded product path)

**Status:** COMPLETE 2026-11-29. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Scope:** Trigger C (Ending Diagonal) only — what the story is *supposed* to do,
what the product path actually does after amendment C1, where every residual
completion dies, and what the programme is therefore allowed to claim.
**Measurement companion:** `06_RESEARCH/BRANCH_C_CLOSEOUT_6M_REPORT.md`
(6-month C-only product scan) and `06_RESEARCH/BRANCH_C_C1_IMPLEMENT_NOTE.md`
(the C1 implementation + same-window re-measure, the upstream evidence).
**Design / root-cause authority:** `06_RESEARCH/BRANCH_C_DESIGN_LOCK.md`,
`06_RESEARCH/BRANCH_C_ROOT_CAUSE.md`, `06_RESEARCH/BRANCH_C_E2E_REPORT.md`.
**No** expectancy, PF, win-rate or edge statement is made or implied anywhere here.

---

## 1. The intended story (as designed, not as coded)

One sentence: **a trend ends at a validated HTF POI, a contracting five-wave
diagonal travels *into* the POI with the old trend, Wave 5 throws under/over the
boundary trendline, and the first close back across that boundary is the trade —
stop beyond the Wave-5 extreme.**

```
  HTF POI (D1/H4/H1/M15 detection)
        │  validated, armed (F5: arm instant known)
        ▼
  [1] INTERACTION — R2 sweep of the POI zone
        │  one-shot menu window opens (MENU_EXPIRY_BARS = 20 detection bars)
        ▼
  [2] EXHAUSTION STRUCTURE — a 5-swing diagonal forms INTO the POI
        │  deterministic V1 extraction: alternating swings, contracting range
        │  the diagonal's direction is OPPOSITE the trade direction
        │  (down into demand = buy; up into supply = sell)
        ▼
  [3] THROW — Wave 5 pierces the boundary trendline (under/over)
        │  terminal index = the §18 base candle of Wave 5
        ▼
  [4] RECLAIM — the FIRST close back across the boundary; that bar is the
        │  completion (a reversal commitment, not a touch)
        ▼
  [5] WINDOW — §24: the pattern is actionable for 3 bars; C1 starts that
        │  clock when the terminal is OBSERVABLE, i.e. terminal + N(confirm_tf)
        ▼
  [6] CONFIRMATION IS VALID — C3: the completion close is inside the POI body
        ▼
  [7] PLAN — entry = boundary_touch_level (LIMIT); stop = terminal_level;
        │        TP = §21b first structural swing before the completion bar,
        │             frozen 4 × ATR fallback when none
        ▼
  [8] RISK — one plan per story, one live order per plan
        │  session (LOCKED §2) · news · breaker · same-level · sweep · spread
        ▼
  [9] PLACE — pending LIMIT, R7 zone-distance place guard
        ▼
  [10] FILL — M2 touch on the execution TF, then SL/TP/BE/§23 expiry
```

The story is **exhaustion-at-a-POI**: unlike Trigger A (the POI turns price and
a CHOCH confirms) and Trigger B (an impulse leaves the POI and its fib pullback
is bought), C's premise is that the POI is where the *old* trend dies. The
diagonal is the evidence of exhaustion; the throw is the liquidity grab through
the trendline; the reclaim is the first proof that the old trend no longer
holds. Entry, stop and target are all owned by the diagonal, not by the zone —
the zone only supplies direction, arming, the post-arm requirement and the C3
containment test.

**The POI thesis, stated explicitly.** Any edge claim (never asserted here)
would rest on three links: (i) the POI is where the trend's liquidity is finally
taken; (ii) a five-wave contraction into it is genuine exhaustion rather than
noise; (iii) the first reclaim of the throw is where the new direction commits.
If (ii) is false the diagonal is an arbitrary swing chain, and the trade is a
counter-trend entry at a line. That is why C's *reachability* question (can the
detector ever see its own pattern in time?) had to be settled before any
liveness question could be asked — and why the branch was reported
`DEFER_RECOMMENDED` / `BLOCKED` for a whole cycle rather than measured as
"scarce".

---

## 2. As-coded path, in gate order (file citations)

The product path is the **sweep → LTF confirmation menu** (`ProductMenuEngine`),
not the research seek scan. Trigger C is reachable on **one** tier only:

- `_DAY_TRIGGERS = tuple(TriggerType)` includes C (`product_menu_mtf.py:243`),
- `_TIER_ADF = (A, D, F)` excludes C (`product_menu_mtf.py:238-242`),
- so the frozen `PRODUCT_MENU_TIERS` admits C on **DAY (D1 → H1)** only
  (`product_menu_mtf.py:245-250`).

| # | Stage | Module / symbol | Line | What decides C here |
|---|---|---|---|---:|
| 0 | Tier membership | `product_menu_mtf.py` `_TIER_ADF`, `_DAY_TRIGGERS`, `PRODUCT_MENU_TIERS` | 238-250 | C is in the DAY tier only; H4/H1/M15 never evaluate C |
| 1 | Arming | `ProductMenuEngine.register_armed` | 460-496 | POI armed by the detection batch, `armed_ts` = batch instant (F5) |
| 2 | Window open | `ProductMenuEngine._open_episodes` → `_is_zone_sweep` | 618-703, 126-137 | a POI only gets a confirm window after an **R2 zone sweep** that closed after the arm instant; the window is one-shot |
| 3 | Window length | `MENU_EXPIRY_BARS` | 97 | 20 **detection** bars from the sweep index (D1 ⇒ 20 days) |
| 4 | Diagonal extraction | `wave_structure.find_ending_diagonal` | 248-303 | most recent alternating 5-chain against the trade direction + throw past the boundary; `terminal_index` = §18 **base candle** of Wave 5 |
| 5 | Pre-pattern gates | `trigger_c_ending_diagonal.py` | 58-62 | `bar ≥ from_bar`; `terminal_index ≥ from_bar` (a diagonal predating the sweep cannot route) |
| 6 | **C1 clock** | `trigger_c_ending_diagonal.py` + `trigger_expiry.ending_diagonal_anchor` | 66-78; expiry 81-98 | `anchor = terminal_index + N(confirm_tf)`; `bar < anchor` ⇒ None; `signal_expired(anchor, 3, bar)` ⇒ dead from `anchor + 4`. **H1 legal terminal ages 5–8** |
| 7 | Zone context | `trigger_c_ending_diagonal.py` | 80-88 | terminal extreme within `zone ± 0.5 × ATR` (`ZONE_REFINEMENT_ATR`, §13 multiplier) |
| 8 | Reclaim | `trigger_c_ending_diagonal.py` | 90-108 | the **first** close back across `boundary_touch_level` after the terminal; an earlier reclaim kills the signal |
| 9 | C3 in-between | `product_menu_mtf._candidate` → `pipeline_bridge.candidate_from_route(..., completion_price=…)` → `trigger_in_between` | 984-1032; bridge 180-251; `in_between.py:40` | the **completion bar's close** must sit inside the POI body, exact, inclusive, no tolerance |
| 10 | Plan geometry | `trigger_c_ending_diagonal.py` (signal) + `pipeline_bridge` | 110-125; bridge | entry = `boundary_touch_level`; stop = `terminal_level`; TP = §21b structural or 4 × ATR |
| 11 | ONE STORY | `pipeline_adapter.queue_menu_candidate` → `_duplicate_story` → `risk/story_guard.same_story` | 506-553; 445-489; guard 1-130 | identical plan (direction, trigger, exact entry/SL/TP, overlapping zone) already live ⇒ dropped, POI retired |
| 12 | Submission | `pipeline_adapter.queue_menu_candidate` | 506-553 | **one** submit per winner on the backtest path (`BacktestRunner` does not advertise `supports_candidate_outcomes`) |
| 13 | Risk gates | `risk/risk_engine.py` `evaluate_entry` | 203-239 | news → **session** → breaker → same-level → sweep → spread; first block wins |
| 14 | Place guard | `risk/fill_regime_policy.zone_place_allowed` (R7) | 111-126 | entry/close far from the zone ⇒ `skip_place_far_from_zone` + R9 intent (retryable, not a death) |
| 15 | Place / fill | `PendingOrderBook.place`, `PositionStore.open` | — | LIMIT rests until M2 touch; §23/§24 expiry otherwise |

**Unit tests did not catch the original defect, and why.** The pre-C1 fixtures in
`test_trigger_c_ending_diagonal.py` inject hand-built swings whose
`candle_index` is one bar before the evaluated bar — a state `detect_swings`
cannot produce on H1. The branch looked covered while being arithmetically
unreachable; C1's tests are built on real `detect_swings` output.

---

## 3. The C1 clock (what moved, what it bought, what it did not)

**The defect.** C expired from `diagonal.terminal_index` with a 3-bar window
(`TRIGGER_C_EXPIRY_EXTRA = 3`), while `detect_swings` cannot report a fractal
until `N_BAR_HTF = 5` bars to its right exist. Required `bar ≤ terminal + 3`,
achievable `bar ≥ terminal + 5`: false on **every** bar of **every** window, for
**every** POI, with **any** price path. 361 ending diagonals were observable in
the 3-month liveness window, minimum terminal age 5, **0** inside the window, and
the real `evaluate()` returned **0** signals over 1,489 H1 bars × 68 armed D1
POIs. The frozen number 3 was implemented exactly; the two frozen rules (§24's
3 bars, §27's N=5) were jointly unsatisfiable.

**The amendment (C1, accepted 2026-11-28).** The clock starts when the terminal
becomes **knowable**, not when its candle printed:

| | Before C1 | After C1 |
|---|---|---|
| Clock start | `terminal_index` | `terminal_index + N(confirm_tf)` |
| Frozen number | 3 bars | **3 bars (unchanged)** |
| Legal H1 terminal age | `≤ 3` — unreachable | **5 … 8** |
| 3m completions (superset scan) | 0 | **3** |
| 3m C routes / fills | 0 / 0 | **0 / 0** |

`TRIGGER_C_EXPIRY_EXTRA = 3`, `N_BAR_HTF = 5`, `N_BAR_LTF = 3`,
`MENU_EXPIRY_BARS = 20`, C3, sessions, the ATR band and every other trigger's
window are unchanged; N is read from the confirmation swings' own
`Swing.timeframe`, never from `TriggerContext.execution_timeframe` (the router
leaves that at its M5 default even on an H1 series — the trap that would have
silently re-broken C with N=3).

**What C1 bought:** C is now **reachable** — the detector can emit on the
DAY/H1 wiring whenever a terminal is observable and the first reclaim falls
inside its three-bar life. The 3m re-measure found the three expected
completions and the expiry-ignored counterfactual is now a strict superset of
the real scan, exactly as C1 requires.

**What C1 did not buy:** a route. C1 repaired C's own arithmetic; it did not and
could not touch the gates downstream of a completion. In the 3-month mixed book
all three completions still died — see §4.

**Why the alternatives were not taken.** C2 (confirm-TF change) edits the frozen
tier table and changes what the trade is; C3 (product-OFF) abandons a
card-recorded branch without evidence that the pattern is absent; C4 (formula
expiry `N(tf)+3`) is arithmetically identical to C1 but edits a locked numeric
expression instead of an anchor meaning. Raising the expiry to manufacture
fills, lowering global `N_BAR_HTF`, widening EQH, a C-only C3/ATR exemption and
force-routing were refused on principle.

---

## 4. Residual deaths — why "reachable" is not "live"

### 4.1 The 3-month mixed book (C1 re-measure, the upstream evidence)

One diagonal on **2025-11-25 09:00 UTC** (H1 bar 1891, terminal 1885, age 6): a
SHORT up-diagonal throw-over into D1 supply; entry 4121.840, stop 4155.585,
completion close 4115.709. The C1 **superset scan** produced **3** completions
(three armed POIs, `from_bar = 0`, no episode window); the **product path**
evaluates only **2** of them, because the third POI never had a sweep episode and
so never opened a confirmation window. Each of the three died at a different
**frozen** gate:

| POI | Zone | What stopped the route |
|---|---|---|
| `poi-004989` | 4161.165–4218.505 | **C3 `not_in_between`** — close 4115.709 is ~1.2 % **below** the zone body. The completion close is a market fact the trigger cannot choose, and C3 samples exactly that close. |
| `poi-005144` | 4043.618–4154.435 | **One-shot episode lost to F** — F won the episode at H1 bar 1746, **145 bars before** C's pattern existed. Chronological first-valid (§12) behaving as designed. C3 itself would have passed. |
| `poi-007302` | 4055.248–4211.495 | **No episode** — armed but never swept, so no confirmation window was ever opened (§24 / F5 / R2 sweep gate). |

So the three residual death classes are: **C3 geometry**, **F competition for the
one-shot episode**, and **sweep availability**. None is a C defect, and none may
be loosened to manufacture a route.

**The decisive detail.** The C3-valid POI (`poi-005144`) is precisely the one F
owned. C therefore did not lose a marginal argument with C3 on that POI — it
never got to evaluate it. And the POI C *did* evaluate closed 2.77 ATR outside
the body, so it was never a boundary case either.

### 4.2 The 6-month C-only scan (this close-out)

The 6m scan (`BRANCH_C_CLOSEOUT_6M_REPORT.md`) re-runs the same product
composition for six months with the tier trigger subset narrowed to C — which
removes B and F from the book and therefore **frees every episode F previously
won**. The question it answers is the one the 3m audit could not: with F's
competition removed, does C route on its own?

| Stage | 6m C-only |
|---|---:|
| POIs armed (registered) | **286** |
| C completions (product path) | **2** on **2** POIs |
| C3 `not_in_between` rejects | **1** |
| C routes | **1** |
| ONE-STORY drops | **0** |
| Session blocks | **0** |
| Placed | **1** |
| Filled | **1** |

Both completions are the same signal on the same bar (2025-11-25 09:00 UTC, H1
bar 3,401, terminal 3,395, age 6, **one bar after the anchor**, i.e. at the start
of the legal window with two bars of life left — not on a window edge). They
differ only in the POI body they are judged against:

| POI | Zone | Completion close | C3 |
|---|---|---|---|
| `poi-015013` | 4019.405 – 4158.685 | 4115.709 | **passes** (96.30 inside) |
| `poi-013346` | 4161.165 – 4218.505 | 4115.709 | **rejects**, 45.456 (2.77 ATR) below the body |

The pass is a single POI, not a nested cluster, so ONE-STORY has nothing to
collapse; the route goes through intake, the risk seam and the session gate
untouched and places a SHORT LIMIT at 4121.840 (SL 4155.585, TP 4056.120) that
fills at **2025-11-25 09:00 UTC** in London.

**Reading the two books together.** The 3-month and 6-month C-only books agree
exactly (2 completions / 1 C3 / 1 route / 1 place / 1 fill, same bar, same plan),
and the 6-month window adds **no** C completion anywhere in June–October. The
mixed book shows 1 product completion and 0 routes — **derived** from its own
episode ledger in the C1 note, not re-measured here — because its one C3-valid
POI was an episode **F had already won** (H1 bar 1746, 145 bars before C's
pattern existed) while the completion C still receives is 2.77 ATR outside the
body.

So the correct statement of C's residual is not "C3 blocks C" and not "C is
scarce", but: **in the mixed product book, one-shot allocation gives C's only
C3-valid POI to F, and leaves C the one POI where C3 must reject.** That is an
allocation fact about one event (N = 1), not a systematic anti-correlation, and
not something to fix by moving C ahead of F.

---

## 5. The claim: reachable vs live fills

**Reachable — yes.** C is implemented, registered, admitted on the DAY tier,
matrix-eligible, and (post-C1) able to emit on the real DAY/H1 wiring. A
completion inside the three-bar window with a first reclaim is produced by the
frozen detector, not by a fixture.

**Live (fills) — yes, when C owns the episode; no, in the mixed book.** The two
readings are different questions and must be quoted together:

| Book | Completions | C3 | Routes | Placed | Fills |
|---|---:|---:|---:|---:|---:|
| **C-only** (6m, this close-out) | 2 | 1 | **1** | **1** | **1** |
| C-only (3m, parity) | 2 | 1 | **1** | **1** | **1** |
| **Mixed** (3m, product path — derived, not re-measured) | 1 | 1 | **0** | 0 | 0 |

`TRIGGER_C_LIVE: YES` therefore reads "implemented, routable, **reachable**, and
filling when it owns its episode" — never "fills in the product book". The
mixed-book zero is a one-shot allocation result (§4.1), not a reachability
failure, and no gate was loosened and no window extended to obtain either
number.

**What a fill still requires — stated so it cannot be implied.** A C completion
whose close lands inside the POI body (C3), on an episode that neither F nor B
has already consumed (one-shot), on a POI that was actually swept after arming,
in-session, and then touched at its limit. Every one of those is a separate
frozen rule; C1 conferred only the first of them.

**Scorecard line.** `C -> ROUTED_WITH_FILLS` **for C-owned menu episodes**
(1 route / 1 placement / 1 fill over six months, one event) and `C ->
SIGNAL_ONLY` **in the mixed product book** — the same two-line convention A and
B were closed under. `REACHABLE_NOT_LIVE` is superseded as the headline status;
it remains accurate for the mixed book only.

---

## 6. Non-goals (explicit)

- **No PF, expectancy, win-rate, edge.** Counts, geometry and death reasons only.
- **No C1 redo.** The anchor stays `terminal_index + N(confirm_tf)`; no second
  constant, no per-trigger N override, no re-derivation of N from
  `execution_timeframe`.
- **No C3 widening** (`in_between.py`), no C-only C3 exemption, no
  "completion = entry" substitution, no boundary case.
- **No EQH / N change.** `N_BAR_HTF`, `N_BAR_LTF`, the §2 EQH tolerance and the
  `0.5 × ATR` zone band are frozen.
- **No session rewrite** (§2 20:00–24:00 gap untouched) and no spread/news/risk
  change.
- **No tier change and no tier injection.** C stays on DAY only; H4/H1/M15 are
  never given C here (that is C2, not chosen).
- **No ONE-STORY softening, no R7 change, no TP/SL/age/rank change, no F7
  retry.**
- **No other tag** (A/B/D/E/F) is analysed, fixed, opened or closed here.
- **No implementation authorised by this card.** It states what is and what is
  not true. C is now measurably routable; changing the F/C allocation, C3, the
  tier map or C's window is a design decision the Architect owns.
