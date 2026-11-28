# BRANCH A — STORY CARD (intended story vs as-coded path)

**Status:** COMPLETE 2026-11-28. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Scope:** Trigger A (CHOCH reversal) only — what the story is *supposed* to do, what
the product path actually does, and which suppressions sit between the two.
**Measurement companion:** `06_RESEARCH/BRANCH_A_CLOSEOUT_6M_REPORT.md`
(6-month A-only product scan) and `06_RESEARCH/BRANCH_A_E2E_REPORT.md` (3-month
mixed-book audit, the upstream evidence).
**No** expectancy, PF, win-rate or edge statement is made or implied anywhere here.

---

## 1. The intended story (as designed, not as coded)

One sentence: **price reaches a validated HTF POI, the POI is swept (R2), a lower
timeframe CHOCH reverses in the POI's direction, and the retest of the broken level
is traded with the stop beyond the sweep extreme.**

```
  HTF POI (D1/H4/H1/M15 detection)
        │  validated, armed (F5: arm instant known)
        ▼
  [1] INTERACTION — R2 sweep of the POI zone
        │  one-shot menu window opens (MENU_EXPIRY_BARS = 20 detection bars)
        ▼
  [2] LTF CHOCH — Trigger A completes ON THE CONFIRMATION TF
        │  body close beyond the last swing, in the POI's direction
        │  (Rule 1 / Rule 2 only — Rule 3 wick-only is research-only)
        ▼
  [3] CONFIRMATION IS VALID — C3: the completion close is inside the POI body
        ▼
  [4] PLAN — entry = retest LIMIT at the broken CHOCH level
        │        stop  = sweep extreme (the "Head") ∓ 0.3 × ATR
        │        TP    = §21b first structural swing before the completion bar,
        │                frozen 4 × ATR fallback when none
        ▼
  [5] RISK — one plan per story, one live order per plan
        │  session (LOCKED §2) · news · breaker · same-level · sweep · spread
        ▼
  [6] PLACE — pending LIMIT, R7 zone-distance place guard
        ▼
  [7] FILL — M2 touch on the execution TF, then SL/TP/BE/§23 expiry
```

The story is **reversal-at-a-POI**: A is the entry trigger, not the POI detector. Its
edge claim (never asserted here) would rest on the POI being the reason price turns,
and on the CHOCH being the first evidence of that turn on the execution timeframe.

---

## 2. As-coded path, in gate order (file citations)

The product path is the **sweep → LTF confirmation menu** (`ProductMenuEngine`), not
the research seek scan. Trigger A is reachable on **every** tier's trigger subset:
`_TIER_ADF` on H4/H1/M15 and `_DAY_TRIGGERS = tuple(TriggerType)` on the DAY tier
(`04_SRC/smc/orchestration/product_menu_mtf.py:238-249`).

| # | Stage | Module / symbol | Line | What decides A here |
|---|---|---|---:|---|
| 0 | Tier membership | `product_menu_mtf.py` `PRODUCT_MENU_TIERS`, `_TIER_ADF` | 238-249 | A is in **all four** tiers — never excluded |
| 1 | Arming | `ProductMenuEngine.register_armed` | 460 | POI armed by the detection batch, `armed_ts` = batch instant (F5) |
| 2 | Window open | `ProductMenuEngine._open_episodes` → `_is_zone_sweep` | 618-700, 126 | a POI only gets a confirm window after an **R2 zone sweep** that closed after the arm instant; the window is one-shot |
| 3 | Window length | `MENU_EXPIRY_BARS` | 97 | 20 **detection** bars from the sweep index (H4 ⇒ 20 × 4 h; DAY ⇒ 20 × 1 d) |
| 4 | Confirmation | `ChochReversalTrigger.evaluate` | 1-106 | body-close CHOCH (`classify_choch_at`), Rule 3 rejected, direction must match the zone, break/sweep must post-date `from_bar` |
| 5 | C3 in-between | `product_menu_mtf.py` `_candidate` → `pipeline_bridge.candidate_from_route(..., completion_price=…)` | 984-1032; bridge 184-210 | the **completion bar's close** must be inside the POI body, else `None` (menu records `rejected_<tf>_not_in_between`) |
| 6 | Plan geometry | `trigger_a_choch.py` (signal) + `pipeline_bridge` | 76-95; bridge | entry = broken CHOCH level, stop = sweep extreme ∓ `FR2_SL_BUFFER_ATR` (0.3) × ATR, TP = §21b structural or 4 × ATR |
| 7 | ONE STORY | `pipeline_adapter.queue_menu_candidate` → `_duplicate_story` → `risk/story_guard.same_story` | 506-540; 445-489; guard 1-130 | identical plan (direction, trigger, entry, SL, TP, overlapping zone) already live ⇒ dropped, POI retired |
| 8 | Submission | `pipeline_adapter.queue_menu_candidate` | 506-556 | **one** submit per winner on the backtest path (see #10) |
| 9 | Risk gates | `risk/risk_engine.py` `evaluate_entry` | 203-239 | news → **session** → breaker → same-level → sweep → spread; first block wins (`BLOCK_SESSION` at 218) |
| 10 | One-submit composition | `pipeline_adapter.py` `_runner_reports_outcomes` | 563-567 | F7 resubmission is armed **only** when the runner advertises `supports_candidate_outcomes`; `BacktestRunner` does not, so a blocked confirmation is **not retried** |
| 11 | Place guard | `risk/fill_regime_policy.zone_place_allowed` (R7) | 111-126 | entry/close far from the zone ⇒ `skip_place_far_from_zone` + R9 intent (retryable, not a death) |
| 12 | Place / fill | `PendingOrderBook.place`, `PositionStore.open` | — | LIMIT rests until M2 touch; §23/§24 expiry otherwise |

**Session definition used by gate 9:** `utils/timestamps.detect_session:51-64` over
`locked_constants.ASIA_START_HOUR_UTC …NY_END_HOUR_UTC` (`locked_constants.py:104-109`)
— Asia 00–07, London 07–13, NY 13–20 UTC, **end-exclusive**; 20:00–24:00 UTC belongs to
**no** session, so `is_allowed_session` (`execution/session_filter.py:22-32`) returns
False even though the harness allows all three sessions.

---

## 3. Every suppression between "A confirmed" and "A trades"

"Effect under S2" = under the ruling that **sessions are a risk overlay for product
trading hours, not part of the definition of a valid A confirmation**.

| Suppression | Intended purpose | As-coded effect on A | Effect under S2 |
|---|---|---|---|
| **R2 sweep requirement** (gate 2) | a POI is only interesting after liquidity is taken | A cannot fire on an untouched POI; the confirm window is 20 detection bars wide | unchanged — it is part of the *setup*, not the trading calendar |
| **C3 in-between** (gate 5) | a confirmation whose close is outside the body did not confirm *at the POI* | a completion that closes outside the zone is discarded before a plan exists | unchanged — geometry, not time |
| **Direction / Rule-3 filter** (gate 4) | only live-eligible CHOCH, same direction as the zone | halves the raw signal set; wick-only never routes | unchanged |
| **ONE STORY** (gate 7) | one story → one plan → at most one live order | a second, identical A plan is retired at intake; the losing POI is dead for the window | unchanged — plan identity, not calendar |
| **Session gate** (gate 9) | do not open trades outside the product's trading hours | a confirmation that resolves at 20:00–24:00 UTC is **blocked once and never re-attempted** (gate 10) | **this is the only suppression S2 reclassifies**: the block is a *risk overlay* event, and because it is final it converts a valid confirmation into a non-event for validation |
| **One-submit** (gate 10) | as-coded backtest semantics; F7 retry is the live/paper lifecycle (`F5_F7_LIFECYCLE_NOTE.md:74-77`, `R0_TRIGGER_ADMISSION_MAP.md:73-76`) | a session/news/breaker block destroys the confirmation for that route, permanently | **the composition gap**: the same A confirmation retried one bar later, inside Asia, is the honest test of "A confirmed" — and it never happens |
| **R7 place guard** (gate 11) | do not place a limit far from the zone | A's entry is the broken CHOCH level, which can sit outside the body; R7 defers the placement (retryable) | unchanged (deferral ≠ death) |
| **§23 / §24 expiry** (gate 12) | do not leave stale limits resting | a placed-but-unfilled A order dies on the clock | unchanged |

**Read this table as the whole answer:** every non-session suppression is *structural*
(a statement about the setup or the plan) and is untouched by S2. Exactly one
suppression — the session gate, made final by the one-submit composition — can turn a
valid A confirmation into "nothing happened" without any statement about whether the
CHOCH was valid.

---

## 4. The S2 statement (explicit)

> **A session block is a trading-hours event, not evidence about the CHOCH.**
> The trigger's definition ends at the confirmation (gates 1–6). Whether the product
> chooses to *trade* at that instant is a separate, configurable overlay (gate 9).
> Therefore, on the backtest path, a session block at the **first and only** submission
> of a confirmation is a **COMPOSITION gap relative to "A confirmed"** — the
> confirmation was never given a second chance inside the product's own trading hours.
> It is **not** proof that A's CHOCH is rare, and it is **not** proof that the CHOCH
> definition is too tight. Those would be claims about gates 4–6, which produced the
> confirmation in the first place.

Corollary for measurement: the honest A denominator is **A completions (gate 4) and
A plans that pass C3 (gate 6)**, with the session block reported as a *post-confirmation*
outcome. Reporting "A fills = 0" as an A-quality statement would be reading the
calendar as a signal.

---

## 5. Non-goals (explicit)

- **No PF, expectancy, win-rate, edge.** Counts and death reasons only.
- **No widening of the CHOCH definition** (no Rule 3, no lower swing size, no
  direction relaxation, no `ZONE_REFINEMENT_ATR` change).
- **No §2 hour rewrite** in this task, no session-list change, no ONE-STORY softening,
  no C3 bypass, no TP/SL/age/rank change.
- **No other tag** (B/C/D/E/F) is analysed, fixed, opened or closed here.
- **No F7 implementation.** If the composition gap matters, the fix is a dated,
  Architect-ruled lifecycle change (global to every trigger), not an engineer's flip.
- **No claim about live/paper behaviour** beyond the documents cited in §2 gate 10.
