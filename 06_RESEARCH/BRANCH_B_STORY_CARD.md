# BRANCH B — STORY CARD (intended leading-diagonal story vs the POI thesis)

**Status:** COMPLETE 2026-11-29. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Scope:** Trigger B (Leading Diagonal) only — what the story is *supposed* to do,
what the product path actually does, why the three repair options (B1–B3) cannot
work, and why B4 and B5 are different kinds of answer.
**Measurement companion:** `06_RESEARCH/BRANCH_B_CLOSEOUT_6M_REPORT.md`
(6-month B-only product scan) and `06_RESEARCH/BRANCH_B_E2E_REPORT.md`
(3-month mixed-book audit, the upstream evidence).
**Design authority:** `06_RESEARCH/BRANCH_B_DESIGN_LOCK.md` (B1–B5).
**No** expectancy, PF, win-rate or edge statement is made or implied anywhere here.

---

## 1. The intended story (as designed, not as coded)

One sentence: **price sweeps liquidity at a validated HTF POI, a five-wave impulse
forms *out of* that POI, and the first pullback into the 50 %–61.8 % Fibonacci
retracement of that impulse is bought (or sold) with the stop beyond the Wave-1
origin.**

```
  HTF POI (D1/H4/H1/M15 detection)
        │  validated, armed (F5: arm instant known)
        ▼
  [1] INTERACTION — R2 sweep of the POI zone
        │  one-shot menu window opens (MENU_EXPIRY_BARS = 20 detection bars)
        ▼
  [2] IMPULSE — a five-wave initiation forms OUT OF the POI
        │  deterministic V1 chain: alternating swings, rising highs/lows
        ▼
  [3] PULLBACK — first close into the 50 %–61.8 % retracement band
        │  entry LIMIT at the 50 % edge (V1); the 61.8 % edge is the deep edge
        ▼
  [4] CONFIRMATION IS VALID — C3: the completion close is inside the POI body
        ▼
  [5] PLAN — entry = 50 % fib level; stop = Wave-1 origin;
        │        TP = §21b first structural swing before the completion bar,
        │             frozen 4 × ATR fallback when none
        ▼
  [6] RISK — one plan per story, one live order per plan
        │  session (LOCKED §2) · news · breaker · same-level · sweep · spread
        ▼
  [7] PLACE — pending LIMIT, R7 zone-distance place guard
        ▼
  [8] FILL — M2 touch on the execution TF, then SL/TP/BE/§23 expiry
```

The story is **initiation-from-a-POI**: the POI is the reason the impulse starts,
the impulse is the reason the fib band exists, and the fib pullback is the entry.
B is not a POI-retest trigger; it is a *continuation* trigger whose anchor is the
impulse, not the zone.

**The POI thesis, stated explicitly.** The intended edge claim (never asserted here)
would rest on three links: (i) the POI is where liquidity was swept; (ii) the
five-wave impulse out of that POI is genuine initiation; (iii) the 50–61.8 %
retracement is where the initiation reloads. If any link is false, the fib band is
just a retracement of an arbitrary swing chain. That is why the code's impulse
selection and the POI-containment contract have to agree — and why, when they do
not, the disagreement is a **definition** problem, not a tuning problem.

---

## 2. As-coded path, in gate order (file citations)

The product path is the **sweep → LTF confirmation menu** (`ProductMenuEngine`),
not the research seek scan. Trigger B is reachable on **one** tier only:

- `_DAY_TRIGGERS = tuple(TriggerType)` includes B (`product_menu_mtf.py:243`),
- `_TIER_ADF = (A, D, F)` excludes B (`product_menu_mtf.py:238-242`),
- so the frozen `PRODUCT_MENU_TIERS` admits B on **DAY (D1 → H1)** only
  (`product_menu_mtf.py:245-250`).

| # | Stage | Module / symbol | Line | What decides B here |
|---|---|---|---|---:|
| 0 | Tier membership | `product_menu_mtf.py` `_TIER_ADF`, `_DAY_TRIGGERS`, `PRODUCT_MENU_TIERS` | 238-250 | B is in the DAY tier only; H4/H1/M15 never evaluate B |
| 1 | Arming | `ProductMenuEngine.register_armed` | 460-496 | POI armed by the detection batch, `armed_ts` = batch instant (F5) |
| 2 | Window open | `ProductMenuEngine._open_episodes` → `_is_zone_sweep` | 618-703, 126-137 | a POI only gets a confirm window after an **R2 zone sweep** that closed after the arm instant; the window is one-shot |
| 3 | Window length | `MENU_EXPIRY_BARS` | 97 | 20 **detection** bars from the sweep index (D1 ⇒ 20 days) |
| 4 | Confirmation | `LeadingDiagonalTrigger.evaluate` | `trigger_b_leading_diagonal.py:47-101` | first close into the 50–61.8 % band after a completed impulse; `FIB_MIN = 0.50`, `FIB_MAX = 0.618` (UNFROZEN, header 32-38); expiry 30 bars |
| 5 | Impulse selection | `wave_structure.find_impulse` → `_find_up_impulse` → `_alternating_chain` | `wave_structure.py:107-191` | most recent alternating 5-swing chain in the POI's **direction**; the only POI links are direction and `wave5_index ≥ from_bar` |
| 6 | C3 in-between | `product_menu_mtf._candidate` → `pipeline_bridge.candidate_from_route(..., completion_price=…)` → `trigger_in_between` | `product_menu_mtf.py:984-1032`; bridge 180-251; `in_between.py:40` | the **completion bar's close** must sit inside the POI body, exact, inclusive, no tolerance |
| 7 | Plan geometry | `trigger_b_leading_diagonal.py` (signal) + `pipeline_bridge` | 66-101; bridge | entry = `wave5 ∓ 0.5 × height`; stop = `impulse.origin_level`; TP = §21b structural or 4 × ATR |
| 8 | ONE STORY | `pipeline_adapter.queue_menu_candidate` → `_duplicate_story` → `risk/story_guard.same_story` | 506-553; 445-489; guard 1-130 | identical plan (direction, trigger, exact entry/SL/TP, overlapping zone) already live ⇒ dropped, POI retired |
| 9 | Submission | `pipeline_adapter.queue_menu_candidate` | 506-553 | **one** submit per winner on the backtest path (`BacktestRunner` does not advertise `supports_candidate_outcomes`) |
| 10 | Risk gates | `risk/risk_engine.py` `evaluate_entry` | 203-239 | news → **session** → breaker → same-level → sweep → spread; first block wins |
| 11 | Place guard | `risk/fill_regime_policy.zone_place_allowed` (R7) | 111-126 | entry/close far from the zone ⇒ `skip_place_far_from_zone` + R9 intent (retryable, not a death) |
| 12 | Place / fill | `PendingOrderBook.place`, `PositionStore.open` | — | LIMIT rests until M2 touch; §23/§24 expiry otherwise |

**The two anchors that disagree.** B's entry anchor is the **impulse**
(`entry = wave5 ∓ 0.5 × height`), while C3's validity anchor is the **POI body**
(the completion close must be inside it). The POI contributes direction, arming and
the post-arm requirement that the impulse be new; it does not own entry, stop or
the completion test. For an impulse that travels *away* from the zone, the
retracement band sits away from the zone too — and the closer the fib band is to
the zone, the more likely the completion close is inside it. That is the entire
interaction, and it is geometric, not a bug.

---

## 3. Why B1, B2 and B3 fail (measured, not argued)

The 3-month mixed-book audit (`BRANCH_B_E2E_REPORT.md` §2, §4) measured the B
funnel on the frozen liveness window: **5 completions, 5 C3 `not_in_between`
rejects, 0 routes, 0 fills.** All five completions were one shared B signal (same
direction, same Wave-5, same origin, same entry/stop) over five D1 POIs. The
design lock (`BRANCH_B_DESIGN_LOCK.md` §2-§3) turned that geometry into three
facts:

**F1 — moving the entry cannot satisfy C3.** C3 samples the **completion bar's
close** (`candidate_from_route(completion_price=…)`, `in_between.py:trigger_in_between`).
B's completion is the first close into the fib band, a market fact the trigger
cannot choose. Re-anchoring `entry_price` to the zone changes the *limit*, not the
*close*: the close stays 4157.639 / outside, so C3 still rejects 5/5. **B1
(entry re-anchor alone) is not a fix.**

**F2 — moving the sampled price does not help either.** The failing prices are not
marginal: the **planned entry** is outside the body in **5/5** cases (+175.110,
+175.110, +175.110, +33.437, +15.810). A gate that compared entry instead of close
would still reject every completion. **B2 (planned-entry containment) has no
evidence base on this window**, and as a *global* rule it would weaken C3 for
A/C/E/F — banned by the task and by engineering.

**F3 — re-anchoring the entry would additionally invert the stop for 3 of 5
POIs.** The stop is `impulse.origin_level = 4096.845`, above three of the five
LONG zones' tops (3995.775). A LONG entry at those zone tops would sit **101.07
points below its own stop**. B1 is not merely ineffective — for
`poi-004029/-004092/-004154` it produces an undefined-risk plan. Entry and stop are
a single impulse-owned pair; you cannot move one without the other.

**B3 — an admission filter cannot create a route.** Requiring the fib band to
intersect the POI body keeps only `poi-004032` (a 1.663-unit / 0.08-ATR overlap
sliver), whose actual close was 4157.639 — **+2.564 above the zone top** — so C3
rejects it too. B3 is a valid admission filter (it would suppress four plans that
could never satisfy C3 at no cost), but it is **not a routability fix**.

**The measured consequence:** the five completions are one plan, not five. Same
direction, same Wave-5, same origin, same entry/stop: B's geometry is
POI-independent. Had they routed, the locked ONE-STORY rule would have collapsed
the three identical-zone POIs at intake (same direction + same trigger + exact
same entry/SL/TP + overlapping zone).

**F4 — a separate spec-vs-code finding (recorded, not fixed).** R1 §7 B is "a
5-wave impulse forms **OUT OF the POI**". `find_impulse` takes the most recent
alternating chain anywhere in the series; the only POI links in the trigger are
*direction* plus `wave5_index ≥ from_bar`. On the audited window the impulse
origin (4096.845) was **inside** only one of the five zones (`poi-004759`,
4024.295–4137.448) and outside the other four — i.e. four B signals described an
impulse that never started at the POI. Fixing this **reduces** signals and cannot
create a route; it is the first rule any routable form of B must carry (B5 R1).

### 3.1 The 6-month correction: B is signal-only *in the mixed book*, not by geometry in general

The 6-month B-only scan (`BRANCH_B_CLOSEOUT_6M_REPORT.md` §6) adds one fact the
3-month audit could not see, because F was competing in that book:

| Book | B completions | C3 rejects | B routes | ONE-STORY | placed | fills |
|---|---:|---:|---:|---:|---:|---:|
| B-only (this scan) | **16** | **13** | **3** | 2 | **1** | **1** |
| 3m mixed book (B E2E) | 5 | 5 | 0 | 0 | 0 | 0 |

In the B-only book the three C3 passes are the **`poi-004305`-class zone**
(4153.465–4217.995, close 4157.639 inside, 17.42-unit overlap), appearing as three
nested/duplicate D1 POIs; ONE-STORY keeps one, which places and fills at
2025-11-13 19:00 UTC (NY). In the mixed book that zone's POI was **won earlier by
F** (`BRANCH_B_ROOT_CAUSE.md` §2 lists `poi-004305` among the six F-won D1 POIs),
so B never gets the episode; the five completions B *does* get in the mixed book
are all out-of-body.

**Corrected statement (this is the point of the story card):**

> B is **signal-only in the mixed product book** because F (and the one-shot
> consumption it causes) takes the only C3-valid POI class before B completes.
> B is **not signal-only by construction**: when B owns the episode, its completion
> can sit inside the POI body, and the B-only upper bound routes, places and fills
> (3 routes → 2 ONE-STORY drops → 1 placement → 1 fill over 6m). The earlier
> "arithmetically outside the body" claim is true of the completions B actually
> receives in the mixed book, not of B's trigger geometry in general.

This correction is documentary. It does not change C3, the fib numbers, the tier
map, ONE-STORY or the risk path. It changes what the programme is allowed to
*claim* about B, and it surfaces the competition/allocation question the Architect
must rule on.

---

## 4. B4 vs B5 — a definition change, not a hotfix

**B4 — DEFER product B, no code.** B stays implemented, registered and evaluated
exactly as today (removing B from the DAY tier is **not** part of B4). The
programme stops treating B as a live product branch and corrects the claim: on the
mixed book's B-owned episodes, the completion is out-of-body and C3 rejects it for
the reason the card requires. A future completion whose close genuinely lands in
the body may still route; that remains correct behaviour. No gate is loosened, no
constant is edited, F is untouched, and "un-deferring" B is a documentation act,
not a code revert.

**B5 — zone-owned B plan (a new trade definition, not a repair).** B5 changes
*what B trades*:

| Rule | B5 content | Reuses |
|---|---|---|
| R1 premise gate | `impulse.origin_level` must lie within `[zone.bottom − band, zone.top + band]`, `band = ZONE_REFINEMENT_ATR × ATR` — enforces "impulse forms out of the POI" (F4); on the audited window it keeps **1 of 5** (`poi-004759`) | `atr_band_half_width` |
| R2 entry ownership | entry = POI proximal edge (`zone_anchored_entry`): LONG → `zone.top`, SHORT → `zone.bottom` | frozen FR-3.1 helper |
| R3 completion | first close **inside the POI body** after Wave 5 (replaces "first close into the fib band") — makes C3 satisfiable by construction while leaving C3 itself untouched | `trigger_in_between` semantics |
| R4 stop | `structural_sl(impulse.origin_level)` when the origin is beyond the entry in the trade's direction; otherwise the POI distal edge with `FR2_SL_BUFFER_ATR = 0.3 × ATR` | existing helpers |
| R5 fib band | context only (already exported in `signal.data`) | — |
| R6 expiry | `TRIGGER_B_EXPIRY = 30` from Wave 5, unchanged | §24 |

B5 moves entry from the 50 % retracement to the zone edge (up to 175.11 points
deeper on the audited window), changes the stop's reference for 4 of 5 POIs, and
makes the fib band no longer place the order. That is an **edge decision**, not an
engineering repair. It needs its own design lock, its own pre-registered window and
its own success metric (`B routes ≥ 1 on the frozen window with C3, the tier map
and F untouched`, fills reported only — no PF/expectancy). It may still measure 0
routes, which is why it needs a go/no-go ruling before any code.

**Why B1–B3 are not B5.** B1/B2/B3 try to keep B's trade and move one gate; the
measurements above show each one leaves the completion close outside the body (or
the stop inverted). B5 changes the trade itself — entry, stop, completion and
premise — which is the only class of change that can make the POI and the
confirmation agree. The 6-month scan does not authorize B5; it corrects B4's
wording and records the competition finding.

---

## 5. Non-goals (explicit)

- **No PF, expectancy, win-rate, edge.** Counts, geometry and death reasons only.
- **No widening of C3** (`in_between.py`), no B-only C3 exemption, no
  "completion = entry" substitution.
- **No fib retune.** `FIB_MIN`/`FIB_MAX` stay 0.50/0.618 (already marked UNFROZEN);
  no band widening, no origin re-selection, no swing-count change.
- **No tier change and no tier injection.** B stays on DAY only; H4/H1/M15 are
  never given B in this task. The R1 mid-tier injection is a counterfactual, not
  the product path.
- **No ONE-STORY softening, no session rewrite, no R7 change, no TP/SL/age/rank
  change.**
- **No other tag** (A/C/D/E/F) is analysed, fixed, opened or closed here. F is
  untouched.
- **No B5 implementation.** If a routable B is wanted, it is a dated,
  Architect-ruled new strategy definition with its own acceptance run.
- **No claim about live/paper behaviour** beyond the documents cited in §2.
