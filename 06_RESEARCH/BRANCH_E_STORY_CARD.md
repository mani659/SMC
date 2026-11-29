# BRANCH E — STORY CARD (intended RSI-divergence story vs the as-coded product path)

**Status:** COMPLETE 2026-11-29. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Scope:** Trigger E (double top/bottom + RSI divergence) only — what the story
is *supposed* to do, what the frozen product path actually does, why it
produces **0 completions**, and what the programme is therefore allowed to
claim.
**Measurement companion:** `06_RESEARCH/BRANCH_E_CLOSEOUT_6M_REPORT.md`
(6-month E-only product scan + EQH regime evidence) and
`06_RESEARCH/BRANCH_E_ROOT_CAUSE.md` / `06_RESEARCH/BRANCH_E_E2E_REPORT.md`
(the upstream 3-month audit and its Architect options).
**Harness:** `06_RESEARCH/scripts/branch_e_closeout_6m.py`.
**No** expectancy, PF, win-rate or edge statement is made or implied anywhere
here.

---

## 1. The intended story (as designed, not as coded)

One sentence: **price reaches a validated POI, prints a double top (or bottom)
whose second peak/trough sits *at* the zone, RSI makes a lower high (higher
low) than at the first peak, and the first body close through the neckline
between the two peaks is the trade — limit at the neckline, stop beyond the
second peak.**

```
  HTF POI (D1/H4/H1/M15 detection)
        │  validated, armed (F5: arm instant known)
        ▼
  [1] INTERACTION — R2 sweep of the POI zone
        │  one-shot menu window opens (MENU_EXPIRY_BARS = 20 detection bars)
        ▼
  [2] DOUBLE TOP — two structural swings of the same polarity, second at the POI
        │  the two most recent swing highs; h2 ≥ h1
        │  |h2 − h1| must be "equal" within the frozen §2 EQH tolerance
        ▼
  [3] DIVERGENCE — RSI(14) at h2 is lower than at h1 (bearish)
        │  price makes the equal/higher high, momentum does not
        ▼
  [4] NECKLINE — lowest low between the two peaks
        │  the break must be the FIRST body close beyond it
        ▼
  [5] PLAN — entry = neckline (LIMIT); stop = h2 ± 0.3 × ATR;
        │        expiry = TRIGGER_E_EXPIRY (15 bars) on the signal
        ▼
  [6] CONFIRMATION IS VALID — C3: the completion close is inside the POI body
        ▼
  [7] ONE STORY · [8] RISK (session/news/breaker/same-level/sweep/spread)
        ▼
  [9] PLACE — pending LIMIT      [10] FILL — M2 touch, then SL/TP/BE/§23
```

The story is **momentum failure at a POI**: unlike A (the POI turns price and a
CHOCH confirms) and B (an impulse leaves the POI and its fib pullback is
bought), E's premise is that the *second* test of the level fails to carry
momentum. The zone supplies where the second peak must land; the peak pair
supplies the pattern; RSI supplies the divergence; the neckline supplies the
entry and the invalidation of the pattern.

**The EQH role, stated explicitly.** E's "equal high" is not a new number. The
trigger reuses the frozen §2 **EQH/EQL liquidity-cluster tolerance**
(`EQH_EQL_TOLERANCE = 4.5` pips = **0.45 price units**, `locked_constants.py:98`;
pip convention `utils/pips.py:37,67`), and says so in its own header. That reuse
is the load-bearing assumption of the whole branch: **two swing highs are the
same level only if they are within 4.5 pips.** If that is true, E's double top is
a liquidity-cluster double test. If it is not, E's pattern definition is
narrower than the classical double top, and no amount of parameter tuning can
change that — only a dated ruling on what "equal" means for a pattern could
(§5, non-goals).

---

## 2. As-coded path, in gate order (file citations)

The product path is the **sweep → LTF confirmation menu** (`ProductMenuEngine`),
not the research seek scan. Trigger E is reachable on **one** tier only:

- `_TIER_ADF = (A, D, F)` (`product_menu_mtf.py:238-242`) excludes E,
- `_DAY_TRIGGERS = tuple(TriggerType)` (`product_menu_mtf.py:243`) includes E,
- so the frozen `PRODUCT_MENU_TIERS` admits E on **DAY (D1 → H1)** only
  (`product_menu_mtf.py:245-250`).

| # | Stage | Module / symbol | Line | What decides E here |
|---|---|---|---|---:|
| 0 | Tier membership | `product_menu_mtf.py` `_TIER_ADF`, `_DAY_TRIGGERS`, `PRODUCT_MENU_TIERS` | 238-250 | E is in DAY only; H4/H1/M15 never evaluate E |
| 1 | Arming | `ProductMenuEngine.register_armed` | 460-496 | POI armed by the detection batch, `armed_ts` = batch instant (F5) |
| 2 | Window open | `ProductMenuEngine._open_episodes` → `_is_zone_sweep` | 618-703, 126-137 | a POI gets a confirmation window only after an **R2 zone sweep** that closed after the arm instant; one-shot |
| 3 | Window length | `MENU_EXPIRY_BARS` | 97 | 20 **detection** bars (D1 ⇒ 20 days) |
| 4 | Confirmation range | `ProductMenuEngine._route_for` | 804-856 | every H1 bar closing **at/after the sweep close** inside the window, ascending; `from_bar = from_index` |
| 5 | Pattern selection | `trigger_e_rsi_divergence._detect` | 149-151 | the **two most recent** swing highs with `candle_index < bar`; a V1 simplification, not "any two" |
| 6 | Second high ≥ first | `trigger_e_rsi_divergence.py` | 153-155 | `h2.level < h1.level` ⇒ no pattern |
| 7 | **§2 EQH equality** | `within_pip_tolerance` → `EQH_EQL_TOLERANCE` | 157; `locked_constants.py:98` | `|h2 − h1| ≤ 0.45` price units (4.5 pips) |
| 8 | Episode ownership | `trigger_e_rsi_divergence.py` | 160-161 | `h2.candle_index < from_bar` ⇒ the second peak must post-date the sweep |
| 9 | Second peak at the zone | `atr_band_half_width` (§13 multiplier) | 163-172 | `zone.bottom − 0.5·ATR ≤ h2.level ≤ zone.top + 0.5·ATR` |
| 10 | RSI divergence | Wilder RSI(14), same price space | 174-185 | `r2 < r1`; mirrors price/swings/zone for bullish symmetry |
| 11 | Neckline break | `trigger_e_rsi_divergence.py` | 187-191 | neckline = min low between peaks; **first** body close beyond it; an earlier break kills the signal |
| 12 | Plan geometry | `RsiDivergenceTrigger.evaluate` | 66-140, 193-199 | entry = neckline; stop = `structural_sl(h2, +0.3·ATR)`; `expiry_bars = 15` |
| 13 | C3 in-between | `product_menu_mtf._candidate` → `pipeline_bridge.candidate_from_route` → `trigger_in_between` | 984-1032; bridge 180-251 | the completion bar's close must sit inside the POI body, exact, inclusive |
| 14 | ONE STORY | `pipeline_adapter.queue_menu_candidate` → `_duplicate_story` | 506-553; 445-489 | identical plan already live ⇒ dropped, POI retired |
| 15 | Risk gates | `risk/risk_engine.evaluate_entry` | 203-239 | news → session → breaker → same-level → sweep → spread |
| 16 | Place / fill | `PendingOrderBook.place`, `PositionStore.open` | — | LIMIT rests at the neckline until M2 touch |

**Two as-coded details that matter for an honest reading.**

1. **The pattern uses the two most recent highs, not any pair.** The upstream
   audit checked this: in the 3-month window two high pairs *were* inside the
   tolerance but were **not adjacent**, so the recency simplification is not the
   binding constraint — the equality tolerance is (§4).
2. **`completion_index = bar` and the 15-bar expiry is carried, not enforced.**
   E reports the neckline-break bar and never self-limits against
   `expiry_bars`; the router only ever sees the break bar, so `TRIGGER_E_EXPIRY`
   is inert on this path. Recorded for completeness; not the cause, and not
   changed here.

---

## 3. Why 0 completions — the single binding gate

> **E requires two structural H1 swing highs to be "equal" within the frozen §2
> EQH tolerance (0.45 price units), and then the FIRST body close beyond their
> neckline — a bar the detector can only evaluate once the second peak is
> knowable, `N_BAR_HTF = 5` bars after it prints. In three months no adjacent H1
> pair is within tolerance at all (nearest 6.7 pips). In six months two pairs
> are; on the one that also sits at a POI with RSI divergence, the neckline
> breaks 3 bars after the peak — 2 bars before it is knowable — so the frozen
> first-break gate can never see it.**

The 3-month audit established the first layer decisively (101,252 bar × POI
opportunities, **0** at the equality gate, **179** near-miss rows where the
second peak is at the zone, **37** of which already show the required RSI
divergence, closest near-miss **13.93 pips** = 3.1× tolerance). The 6-month
E-scoped scan in the companion report **does not merely reproduce that null** —
it finds the window's one qualifying double top and shows that the pattern is
stopped by the observation clock even when the tolerance is satisfied. E is
dark for **pattern absence under two frozen rules**, not for wiring, admission
or a detector bug.

**Why it is class (a) and not (b)/(c):**

| Candidate | Verdict | Basis |
|---|---|---|
| (a) no pattern under a frozen rule | **ACCEPTED** | evaluated on every legal opportunity; the equality gate removes every candidate |
| (b) RSI / path bug | **Rejected** | production Wilder RSI; near-miss rows already satisfy `r2 < r1`; staged funnel == real trigger |
| (c) tier/matrix excludes E | **Rejected** | E ∈ `_DAY_TRIGGERS`, all six registered, matrix forbids no cell, D1 arms reproduce |
| (d) window too short | **Not the explanation in 6m** | six months *does* bring adjacent highs within 4.5 pips (2 pairs); the blocker is the first-break/lag interaction, not the calendar |

**The secondary comparison, kept out of the verdict.** The R1 pure-tag research
books filled E heavily on **M5/M15/M1 confirmations** (183 fills, 116 M15-based)
while the D1 tier completed B/C/E in 0 of 270 windows. Those are different trade
definitions on other tiers — evidence that the detector works where the
confirmation timeframe is dense enough for two lows/highs to land within 0.45,
**not** product-liveness evidence, and not a licence to move E's tier here.

---

## 4. The claim: dark, rare, or broken

**Wired and eligible — yes.** E is registered on the DAY router, matrix-legal at
every model, evaluated on every confirmation bar of every swept DAY episode, and
on a superset of the menu's coverage (every H1 bar × every armed D1 POI). The
trigger code path executed without error; the staged funnel and the real trigger
agree to the signal.

**Completions — zero, in two layers.** E is not "rare" in the sense of a
low-hit-rate pattern that occasionally fires. In three months the equality gate
is never reached at all. In six months it is reached (352 bar × POI rows, 2
adjacent high pairs, one zone-relevant with RSI divergence) and the trigger is
still silent, because the only qualifying pair breaks its neckline 3 bars after
the second peak while the peak is not knowable until 5 bars after it. So the
darkness is **§2's 4.5-pip tolerance meeting H1 swing spacing**, and then
**§24's first-break requirement meeting the §27 confirmation lag** — two frozen
pairs of rules, neither of them a bug.

| Reading | Value | Why |
|---|---|---|
| Liveness (2025-11-25) | 0 completions / 68 D1 arms | product path, 3 months |
| 3m geometry audit | 0 completions, 0 at EQH of 101,252 | superset scan + staged funnel |
| **6m E-scoped product scan** | **0 completions / 0 routes / 0 fills** (14,161 evaluations) | E-only book, six months |
| **6m superset (from_bar = 0)** | 0 signals of 285,984; **S3 352 → S4 66 → S6 66 → S7 0** | staged == real |

**Scorecard line.** `E → DARK_IN_WINDOW` (class (a): pattern + data), with
`DEFER` as the programme disposition until an Architect ruling changes what E
requires. `REACHABLE_NOT_LIVE` would overstate E: reachability is not the
question, the pattern never forms.

**What a fill would require — stated so it cannot be implied.** Two adjacent H1
swing highs within 4.5 pips, the second at a swept D1 POI after the sweep, RSI
divergence at the second peak, the first neckline break **at a bar on which the
pair is already knowable**, a completion close inside the POI body (C3), an
unconsumed episode, and an in-session touch at the limit. In six months the first
three occur once; the fourth is where the chain dies. No link was loosened here.

---

## 5. Non-goals (explicit)

- **No EQH change.** `EQH_EQL_TOLERANCE` stays 4.5 pips; no ATR-relative
  equality, no pattern-specific tolerance, no "near-equal" band.
- **No RSI retune.** Period 14 and the Wilder fold are untouched; no divergence
  threshold, no slope requirement.
- **No threshold, zone-band or expiry change.** The 0.5 × ATR band,
  `TRIGGER_E_EXPIRY = 15` and `MENU_EXPIRY_BARS = 20` are frozen.
- **No tier change and no tier injection.** E stays DAY-only; H4/H1/M15 are
  never given E here.
- **No C3 / session / ONE-STORY / R7 / spread / news softening** to force a
  route.
- **No other tag** (A/B/C/D/F) is analysed, fixed, opened or closed here.
- **No PF, expectancy, win-rate, edge.** Counts, geometry and death reasons
  only.
- **No implementation authorised by this card.** It states what is and what is
  not true. Changing what E requires is a design decision the Architect owns.
