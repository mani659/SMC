# LOCKED DECISIONS — SMC POI & Flowchart Source of Truth

**Date Locked:** 2026-09-01
**Status:** FROZEN — Do not change without explicit session authorization
**Authoritative For:** All POI detection, validation, trigger routing, and execution logic

---

## 0. Expert master card amendment register (2026-11-12 — docs alignment)

**Authority:** `00_LOCKED/EXPERT_MASTER_CARD.md` + `00_LOCKED/EXPERT_AMENDMENT_LIST_2026-11-12.md` (rows A1–A10).
**Rule of record:** the original § bodies below are kept as history; where a dated
amendment block here conflicts with older text, **the dated block is normative**.

| ID | Requirement (one line) | Record |
|---|---|---|
| **A1** | CHOCH Rule 3 is research-only; live CHOCH = Rule 1 / Rule 2 (body close) | §17a, §20a |
| **A2** | OB / Demand-Supply identification is color-free; width = single origin candle, full OHLC + wicks | §21a, §22a |
| **A3** | Product TP = first valid swing only; ESSENCE 1:5 profile = benchmark | §21b |
| **A4** | Product SL = existing ATR-buffer path; 30-pip and 2–5 pip M1 SL = benchmarks | §21b |
| **A5** | Pillar 3 product name = Dealing Range (Premium/Discount is a note alias) | §16a |
| **A6** | M7 plane = FLIP; repeated tests exhaust supply before decisive mitigation / flip | §8a |
| **A7** | Permanent letter map A–F with Trigger C live in V1 | §24a |
| **A8** | POI inventory timeframes = M15, H1, H4, D1 (W1 optional; M1/M5 confirm only) | §4b |
| **A9** | No dual HTF→LTF confirmation chain; structure TFs give zones/bias, LTF gives the entry | §21c |
| **A10** | ESSENCE signed page stays a record, its TP/SL rows superseded for product intent | ESSENCE header notice (D0) — no LOCKED body conflict |
| **A11** | Trigger C's §24 clock starts when its terminal swing is observable (§27 N), keeping the frozen 3-bar life | §24b |
| **A12** | Trigger E's "first neckline break" guard only scans bars during which the second peak was observable (§27 N); the frozen 15-bar expiry is unchanged | §24c |

*No numeric constant is changed by any block in this register; `locked_constants.py`
stays untouched. A1–A10 introduce no runtime behaviour; **A11** and **A12** are
dated behavioural amendments to the §24 C and E anchors only (see §24b, §24c).*

---

## 1. Modular Multi-Model Confluence System (REPLACES old priority hierarchy)

**All 8 POI models are equal tags.** There is NO hard ranking or priority hierarchy. Multiple models can label the same price level simultaneously. The more independent models that align on one level, the higher the quality score.

### The 8 Equal POI Tags

| Tag | Model | What It Identifies |
|:---:|-------|-------------------|
| **M1** | Origin Demand/Supply Base | Simplest structural retest at origin level |
| **M2** | RBS/SBR Breaker | Generic broken level retest from opposite side |
| **M3** | CHOCH Retest | Sweep + trend shift + retest of broken level |
| **M4** | Quasimodo (QML) | Multi-swing asymmetric reversal with head/shoulder geometry |
| **M5** | Extreme Equal Highs / Supply Origin | Continuation setup at engineered liquidity extremes |
| **M6** | Neckline / Double Top-Bottom | Pattern-specific broken level retest |
| **M7** | Equal Resistance Shelf | Reactive shelf retest after expansion |
| **M8** | HTF Demand/Supply (D1/H4) | Multi-timeframe zone — OB/FVG/Demand/Supply on D1/H4 → M1 trigger |

### Confluence Scoring Rule
- Each model that independently tags a price level adds to the quality score
- **1 model tag** = base quality (tradeable)
- **2 model tags** = elevated quality (preferred)
- **3+ model tags** = highest quality (institutional-grade confluence)
- **No model is suppressed** because another model is also present
- **Model 8 is a full peer** — it can combine with any of Models 1–7

### When Multiple Models Tag the Same Level
- All tags are recorded
- Quality score = f(number of independent tags)
- Execution still uses chronological trigger selection (Section 12)
- No model "wins" or "overrides" another — they coexist as confluence

---

## 2. Master Liquidity Levels & Structural Sweep Architecture (Stage 0A Master Classification)

These are the ONLY valid liquidity levels for sweep detection in Stage 0A:

| Level Type | Structural Definition | Directional Pool | Timeframe |
|------------|-----------------------|------------------|-----------|
| **Session Highs/Lows** | Asia (00:00–07:00), London (07:00–13:00), NY (13:00–20:00 UTC) | BSL (High) / SSL (Low) | Session TF |
| **PDH/PDL** | Previous Day High/Low | BSL (High) / SSL (Low) | Daily |
| **PWH/PWL** | Previous Week High/Low | BSL (High) / SSL (Low) | Weekly |
| **EQH/EQL (Top & Bottom)** | Equal Highs (BSL) / Equal Lows (SSL) — double/triple tops/bottoms (≤ 4.5 pips tolerance on XAUUSD) | BSL & SSL Pools | Detection TF |
| **Structural Swing High/Low** | **Strictly structural swings** confirmed by Base Candle validity gate (ignoring minor non-structural noise) | Major Structural BSL / SSL | Detection TF |
| **POI Level Sweeps (OB & FVG)** | Wick sweep through POI Order Block or FVG boundary | POI Liquidity Pool | POI TF |
| **Demand & Supply Boundary Sweeps** | Fallback sweep when price does not offer an in-between mitigation entry inside the zone body | Extreme Zone Liquidity | D1 / H4 / H1 |
| **Order Block Boundary Sweeps** | Fallback sweep when price passes through OB body without internal mitigation entry | OB Extreme Liquidity | Detection TF |

### Institutional Sweep Principles & Stop-Loss Hunting Mechanics (Stage 0A Master Law)
1. **Structural Liquidity Missing at 0A Restored:** Prior models lacked explicit structural swing gating. In Stage 0A, liquidity pools are now explicitly structural, directly tied to confirmed base candles. (Expert-confirmed 2026-09-05: the 0A stage must explicitly identify structural liquidity — generic fractal levels do not qualify until Base-Candle-confirmed.)
2. **Equal Highs / Equal Lows Both Top & Bottom:** Retail stop orders cluster heavily above resistance shelves and below support floors. Both sides are tracked concurrently.
3. **Only Structural Swings Considered:** Minor internal fractals are discarded. A swing high/low only exists if the Base Candle opposite extreme was broken with a body close.
4. **POI Sweeps Count as Liquidity Sweeps:** An OB or FVG being pierced and rejected at a POI is itself classified as an institutional liquidity sweep.
5. **Demand & Supply Fallback Sweeps (No In-Between Entry):** If price approaches an HTF Demand/Supply zone and does not give a clean mitigation entry in between the zone limits, the setup is **not invalidated**. The engine shifts focus to a **boundary sweep** of the zone extreme to capture institutional reversal.
6. **Order Block Fallback Sweeps:** If price blows through the upper/lower boundary of an OB without an in-between entry, the engine monitors for the **OB sweep** (wick sweep of the extreme base candle wick).
7. **Smart Money Stop-Loss Hunting Edge:** Smart money intentionally targets retailer stops placed tightly outside obvious technical levels (EQH/EQL, OB edges, D/S zones). Once the market has "eaten all retailers," smart money has filled its institutional orders and begins the true move. Because the retail stop pool is exhausted, market will not return to hunt previously swept levels, providing high structural protection for the trade.

**EQH/EQL Tolerance:** ≤ 4.5 pips on XAUUSD (FROZEN)

### Visual Evidence (Expert Charts — 2026-09-05)
| Chart | What It Shows |
|-------|---------------|
| `liquidity_sweep_eq_high_swing_low_h1.png` | EQH sweep at top (BSL) + consecutive structural swing low sweeps at bottom (SSL) — H1 |
| `liquidity_sweep_equal_highs_h1.png` | Equal High sweep — retail stop trap above a resistance shelf — H1 |
| `liquidity_sweep_swing_highs_h1.png` | Successive structural swing high sweeps during a downtrend — H1 |
| `liquidity_sweep_major_high_h1.png` | Major structural high sweep with rejection wick — H1 |
| `liquidity_sweep_high_and_low_range_h1.png` | Top AND bottom sweeps within a range (full liquidity cleansing) — H1 |
| `liquidity_sweep_structural_swing_low_m15.png` | Structural swing low sweep — LTF validation — M15 |

All charts are in `Knowledge Base/` and cataloged in `Knowledge Base/README.md` Section 7.

---

## 3. Displacement Requirements

- **Minimum displacement:** 1× ATR
- **Required confirmations:** BOS (close beyond prior swing) + FVG (3-candle imbalance gap)
- **Hard fail threshold:** Displacement < 0.5× ATR
- **Preferred threshold:** Displacement > 1.5× ATR (strong institutional sponsorship)

---

## 4. Detection Timeframe Architecture

| Timeframe | Role | Models Detected |
|-----------|------|----------------|
| **Daily** | Macro context | Models 1, 3, 4 (major reversals) |
| **H4** | Primary workhorse | Models 1, 3, 5 (medium-term) |
| **H1** | All models | All 8 models (most events, balances granularity) |
| **M30** | Intraday | Models 2, 5, 6, 7 (faster detection, more noise) |

### 4a. Product Detection-Timeframe Policy (amended 2026-10-06 — unified GLM + Co-pilot audit ruling; supersedes §4/§21/§27 where they conflict)

> **Amendment record:** the product-mode detection-timeframe policy was locked
> 2026-10-06 on the unified ruling of the GLM project-wide audit and the
> Co-pilot audit (`06_RESEARCH/PROJECT_WIDE_AUDIT_2026-10-06.md`,
> COMMIT_READY: YES_WITH_CAVEATS). Implementation:
> `04_SRC/smc/orchestration/multi_tf_runtime.py` (construction-time check in
> `MultiTFProductRuntime.__init__`; tests
> `04_SRC/tests/test_product_mode_detection_policy.py`). Product contract:
> `00_LOCKED/PRODUCT_RUNTIME_CONTRACT.md` — that document remains the runtime
> seam contract; this amendment records the **detection-set minimum** it
> enforces. Where §4 (Detection Timeframe Architecture) and §21 (Model 8
> HTF D1/H4 zones) assign timeframe roles, this amendment is **normative for
> the product runtime**; the model/TF mapping tables below remain the
> detection-model reference and are unchanged in substance. **No numeric
> threshold or locked constant is changed by this amendment**
> (`smc/config/locked_constants.py` diff must be empty).

**Normative rules (as implemented in `smc/orchestration/multi_tf_runtime.py`):**

1. **Required detection minimum = H4 + H1.** A product runtime
   (`allow_single_tf_degraded=False`, the default) cannot be constructed
   whose `detection_timeframes` omits **either** H4 or H1. This is enforced
   **at construction** (loud `ValueError` naming every missing timeframe,
   citing the `allow_single_tf_degraded` opt-in) and again at batch time
   (`MissingHtfSeriesError` when a required series is missing/empty —
   nothing arms).
2. **W1 + D1 are optional context, never required.** They are provisioned
   as `optional_timeframes` (W1 weekly context tier — `Timeframe.W1` value
   `32769`; D1 forwarded to Model 8 when present). A missing W1/D1 series is
   tolerated and simply yields fewer context zones. Adding either to
   `detection_timeframes` via operator config makes it **required** and the
   loud-fail applies to it too.
3. **Execution timeframe = M5** (the product default; §21's M1 entry-trigger
   table is unchanged as the model reference, but the shipped product runtime
   executes on M5 — LTF trigger geometry on the execution series).
4. **Degraded single-TF detection is opt-in only.**
   `allow_single_tf_degraded=True` (tests/legacy) is the ONLY path to a
   detection set below the H4+H1 minimum; it stamps the report
   `degraded=True` with a reason. There is **no automatic fallback**.
5. **§27 swing N-bar parameters are unchanged** (Daily/H4/H1 = 5;
   M30/M15/M5/M1 = 3) — W1 is an additional context series and does not
   alter the N-bar table.

---

### 4b. Amended 2026-11-12 — POI inventory timeframes include M15 (amendment A8)

> **Supersedes §4 and §21 wherever they omit M15 from the POI inventory.**

- **Structural POI inventory (bias + zones) = M15, H1, H4, D1.** W1 is optional
  context when provisioned and is never required.
- **M1 / M5 never create POIs** — confirmation / entry only, and only inside the
  routed zone (§25, card §3.4).
- §4a's construction floor (H4 + H1 required; degraded single-TF opt-in only) is
  unchanged; the shipped product default detection set is `(D1, H4, H1, M15)`
  (`PRODUCT_RUNTIME_CONTRACT.md` §1, D0).
- §4's per-model table remains the **model reference**; its M30 row is not part
  of the product POI inventory.

---

## 5. Freshness Rules

- **Strict 1-touch only:** STATE_FRESH → STATE_TESTED (deactivated forever)
- **No second-touch trades:** Once price touches a POI zone, it is deactivated for new entries
- **State machine:**
  ```
  STATE_CREATED → STATE_FRESH → STATE_TESTED → (no return)
  STATE_CREATED → STATE_FRESH → STATE_VIOLATED (if closed beyond without touching)
  ```
- **Unfilled limit orders:** Expire after N bars AND mark POI as STATE_TESTED
  - **M5 timeframe:** 12 bars (1 hour)
  - **M1 timeframe:** 30 bars (30 minutes)

### 5a. Seek/Scan Contract (amended 2026-10-05 — Lead Architect Option B; supersedes the one-touch+1 seek behaviour)

> **Amendment record:** the seek/scan contract redesign was accepted 2026-10-05
> (DESIGN_LOCK: `06_RESEARCH/SEEK_SCAN_CONTRACT_REDESIGN_DESIGN.md`,
> DESIGN_LOCK_STATUS: PASS; implementation:
> `06_RESEARCH/SEEK_SCAN_CONTRACT_IMPLEMENTATION_NOTE.md`, IMPL_STATUS: PASS,
> suite 805, metrics M1–M5 accepted — M1 78.33% residual accepted as fully
> attributed). The prior **one-touch +1** seek behaviour (a first §5 touch
> ended the trigger scan on the touch bar +1, and an arm-bar violation
> pre-empted the scan entirely) is **superseded**. The §5 state machine above
> (states, atomic transitions, terminal semantics, §23 unfilled expiry) is
> UNCHANGED — this amendment governs only when the Stage 3 trigger scan is
> allowed to listen and what it may route.

**Normative rules (as implemented in `smc/orchestration/engine.py` +
`smc/backtest/pipeline_adapter.py`):**

1. **Arming unchanged** — a POI arms on HTF structure close; `arm_bar` =
   first M5 bar at/after the close (weekend gap → first tradable bar).
2. **Initial posture** — the arm bar is classified (against the POI zone,
   no new tolerance) into exactly one posture:
   - `CLEAN_ARM` — arm bar neither touches the zone nor closes beyond it
     adversely; behaviour identical to the pre-amendment contract.
   - `IN_ZONE_AT_ARM` — the arm bar's range intersects the zone (inclusive
     `touches_zone` semantics): that contact is **initial presence, NOT a
     §5 first-touch terminator** — the scan opens at arm and stays open
     (no re-entry gate; the completed LTF trigger geometry is the
     surgical gate).
   - `VIOLATION_AT_ARM` — the arm bar closes beyond the zone on the
     adverse side: the §5-VIOLATED transition is **deferred** (the arming
     candle belongs to the HTF structure, not to fresh LTF price action);
     the episode is in REVALIDATION.
3. **Scan opens at arm for every posture** — there is no posture in which
   the scan does not open.
4. **REVALIDATION routing** — a `VIOLATION_AT_ARM` episode routes only
   after a later close back within the zone band via the existing named
   rule `market_reentered_zone` (R7 band: `ZONE_REFINEMENT_ATR × ATR`,
   fail-closed on warm-up ATR; limit-touch path inapplicable pre-route).
   While awaiting re-entry, an adverse close is the arm-bar condition
   continued (the episode dies at give-up if it never re-enters); a wick
   contact is still recorded through the §5 machine. After re-entry, the
   standard §5 feed applies — an adverse close is terminal.
5. **Span** — the seek span remains the locked window
   `[arm, arm + poi_give_up_bars()]` (= 20 M5 bars; §24 unchanged). A §5
   TESTED state inside the span no longer ends the scan; Trigger D's
   next-bar contract is preserved by its own frozen `TRIGGER_D_EXPIRY`.
6. **Terminators** — the seek ends only on: **give-up** (past the locked
   deadline), **violation after a live seek** (a post-arm adverse close
   outside the REVALIDATION continuation rule — terminal, workflow
   dropped, resting limits cancelled, unchanged), or a **one-shot route**
   (§11 identity).
7. **One-shot / episode identity unchanged** — one validated POI + one
   trigger + one execution; at most one route per episode (machine-checked).
8. **No numeric threshold or constant is changed by this amendment** —
   every value above cites an existing locked constant or the existing
   named rule.

---

## 6. Dealing Range / Premium-Discount

- **Coupled to POI detection TF:** If POI detected on H1, use H1 dealing range
- **Bullish POIs:** Must be in Discount zone (< 45% of dealing range)
- **Bearish POIs:** Must be in Premium zone (> 55% of dealing range)
- **Equilibrium exclusion:** 45%–55% = REJECT (consolidation trap)
- **Buys < 45%, Sells > 55%** — strictly enforced

---

## 7. Inducement Scoring

- **Soft score only** — never hard reject
- **With inducement present:** 100% score
- **Without inducement:** 70% score (still tradeable, ranked below 100%)
- **Inducement types:** EQH/EQL, trendline, or minor swing directly in front of POI

---

## 8. Model 5 Definition

- **Type:** Continuation setup (NOT reversal)
- **Entry:** At the broken equal level
- **Distinguished from Model 7:** Model 5 is proactive (extreme equal highs/lows formed first, then broken); Model 7 is reactive (bounce creates resistance shelf, then broken)
- **Model 5 = equal peaks within an extreme zone (EQH/EQL, ≤ 4.5 pips tolerance); Model 7 = equal peaks from reactive shelf formation (H2 ≈ H1, variable tolerance)**

---

### 8a. Amended 2026-11-12 — Model 7 plane = FLIP (amendment A6)

**M7 (Equal Resistance Shelf)** is a **FLIP** plane: repeated tests exhaust supply
before the decisive mitigation / flip. This adds the plane definition only — the
M5 vs M7 distinction in §8 (proactive continuation vs reactive shelf) stands, and
the two models are not collapsed.

---

## 9. CHOCH Entry Rules

- **Entry placement:** At the broken structural level (NOT the origin OB)
- **CHOCH confirmation:** Requires candle body close beyond the structural level (wick pierce alone is insufficient)
- **SL placement:** Above/below the liquidity sweep extreme (Head)

---

## 10. Two-Bar Reversal Entry

- **Order type:** Limit order at 50% of the engulfing body
- **NOT market order** — deterministic and testable

---

## 11. News Protocol

- **Hard cancel** all pending POI limit orders 15 minutes before high-impact news
- **High-impact events:** US CPI, NFP, FOMC
- **Re-evaluate:** After news dust settles (typically 30 minutes post-release)

---

## 12. Trigger Selection

- **Chronological:** First valid LTF trigger wins
- **NOT priority-based:** Whatever trigger pattern completes first in time is the one that fires
- **Event identity:** One validated POI (may have multiple model tags) + one LTF trigger + one execution

---

## 13. Zone Refinement Tolerance

- **±0.5× ATR** (adaptive, not fixed points)
- Applied to Pillar 1 of the POI Validation Pipeline

---

## 14. QML Left Shoulder Anchor

- **Full wick range:** [left_shoulder_low, left_shoulder_high]
- This captures the entire institutional zone

---

## 15. POI × Trigger Compatibility Matrix

```
              CHOCH(A)  Leading(B)  Ending(C)  2-Bar(D)  RSI(E)  BOS(OB)(F)
Model 1         ✓          ✓          ✓          ✓         ✓        ✓
Model 2         ✓          ○          ○          ✓         ✓        ✓
Model 3         ✓          ○          ○          ✓         ✓        ✓
Model 4         ✓          ○          ✓          ✓         ✓        ○
Model 5         ✓          ○          ○          ✓         ✓        ✓
Model 6         ✓          ○          ○          ✓         ✓        ✓
Model 7         ✓          ○          ○          ✓         ✓        ✓
Model 8         ✓          ✓          ✓★         ✓         ✓        ✓

KEY:
  ✓ = structurally compatible
  ○ = possible but uncommon / less natural pairing
  ✓★ = PREFERRED trigger for this model (Model 8 + Ending Diagonal = expert's primary setup)
```

---

## 16. The 5-Stage Master Flowchart Pipeline

```
STAGE 0: Liquidity Sweep Detection → Displacement Check
    ↓
STAGE 0b: SWING VALIDATION GATE (NEW — Base Candle rule)
    ↓
STAGE 1: POI Model Classification (modular tags: M1–M8, all equal, confluence scored)
    ↓
STAGE 1b: CHOCH Type Classification (Rule 1/2/3)
    ↓
STAGE 2: POI Validation (5 Pillars: Zone Refinement, Displacement, Premium/Discount, Freshness, Inducement)
    ↓
STAGE 3: Trigger Routing (chronological first-valid trigger on M1/M5)
    ↓
STAGE 4: Execution Engine (news check → lot sizing → limit order → PureRunner management)
```

---

### 16a. Amended 2026-11-12 — Pillar 3 product name = Dealing Range (amendment A5)

Pillar 3's product name is **Dealing Range**; "Premium/Discount" remains an
accepted alias in notes. **Naming only** — the five-pillar count, the pillar order
and every pillar rule are unchanged (no sixth pillar).

---

## 17. Three Types of CHOCH (Expert — NEW)

The expert teaches three distinct CHOCH types. Two are "Inside CHOCH" variants where price does NOT break the last structural swing.

### CHOCH Rule 1: Standard CHOCH (Body Close Break)
- Price breaks and **candle body closes** beyond the **last swing** of the main trend
- Bearish: Uptrend → HH sweep → body close below last HL
- Bullish: Downtrend → LL sweep → body close above last LH
- **Strength: Highest** — clean structural break of main trend level
- **Visual:** `choch_rule_1_standard_m15.png`

### CHOCH Rule 2: Inside CHOCH — Body Close (No Last Swing Break)
- Price enters POI, forms an **intermediate structure** inside the correction
- Price breaks and **candle body closes** beyond an **intermediate level** — but the **last swing of the main trend is NOT broken**
- **Strength: Medium** — structural break happens inside the correction
- **Visual:** `choch_rule_2_inside_choch_m1.png`

### CHOCH Rule 3: Inside CHOCH — Wick Only (Weakest)
- Price enters POI, intermediate structure forms
- Price **wicks beyond** a structural level but **candle body does NOT close** beyond
- Only wicks penetrate — no structural commitment
- **Strength: Lowest — KEPT in the system.** Valid signal at lowest strength. Will be validated or invalidated later with tick-data testing.
- **Visual:** `choch_rule_3_wick_only_m1.png`

### CHOCH Strength Ranking
| Rule | Type | Breaks | Confirmation | Strength |
|:----:|------|--------|-------------|:--------:|
| 1 | Standard | Last swing | Body close | Highest |
| 2 | Inside (Body) | Intermediate level | Body close | Medium |
| 3 | Inside (Wick) | Intermediate level | Wick only | Lowest |

### Model 3 Sub-Variants (CHOCH Type Classification)
| Sub-Variant | Strength | Extra Requirements |
|:-----------:|:--------:|-------------------|
| 3a (Rule 1 — Standard) | Highest | None — standard entry |
| 3b (Rule 2 — Inside Body) | Medium | None — standard entry |
| 3c (Rule 3 — Inside Wick) | Lowest — KEPT | Valid signal at lowest strength. No extra confluence gate. Tick-data validation pending. |

---

### 17a. Amended 2026-11-12 — CHOCH Rule 3 is research-only (amendment A1)

> **Supersedes** the Rule 3 bullets "**Strength: Lowest — KEPT in the system. Valid
> signal at lowest strength.**" (this §) and sub-variant 3c "**Valid signal at
> lowest strength**".

- **Live CHOCH = Rule 1 (standard body close) + Rule 2 (inside body close).**
- **Rule 3 (wick-only) is research/audit only**: it may still be classified and
  logged, and it must never become a routable entry or a tradeable POI.
- Implemented as C2a (`is_live_choch` in `smc/poi/choch_classifier.py`, gating
  Trigger A and the M3 POI); the classifier geometry is kept intact.
- No strength ranking, threshold or constant is changed — only live eligibility.

---

## 18. Base Candle Definition (Expert — NEW)

A **Base Candle** is the candle that creates the structural extreme (high or low) at a swing point.

### Bullish Trend
- Base Candle = candle whose **HIGH** is the swing high
- NOT the candle before or after — the ONE candle whose high IS the extreme

### Bearish Trend
- Base Candle = candle whose **LOW** is the swing low
- **Special rule:** A bearish candle does NOT need to create the low itself. If the next candle's wick creates the lower low, we still consider the **bearish candle** as the Base Candle (institutional selling intent)

### Base Candle Identification Algorithm
```
BULLISH: Find candle whose HIGH = swing high → that is the Base Candle
BEARISH: Find candle whose LOW = swing low → Base Candle
         (exception: if next candle wick is lower but current is bearish,
          the bearish candle is still the Base Candle)
```

### Visual References
- `base_candle_bullish_valid_invalid_h1.png` — Bullish base candles with valid/invalid labels
- `base_candle_bearish_valid_invalid_h1.png` — Bearish base candles with valid/invalid labels

---

## 19. Valid Swing vs Invalid Swing (Expert — NEW)

> **CORE RULE: A swing is ONLY valid if price breaks the Base Candle's OPPOSITE extreme and CLOSES beyond it. If market does not break the Base Candle's extreme and close — it is NOT a valid swing and does NOT qualify for entry.**

### Bullish Swing Validity
- **VALID:** Price later retraces → breaks below Base Candle's LOW → candle CLOSES below that low → swing confirmed
- **INVALID:** Price only wicks below Base Candle's low (no close), OR never reaches it, OR two-bar reversal happens but Base Candle's low is NOT broken and closed below

### Bearish Swing Validity
- **VALID:** Price later retraces → breaks above Base Candle's HIGH → candle CLOSES above that high → swing confirmed
- **INVALID:** Price only wicks above Base Candle's high (no close), OR never reaches it, OR two-bar reversal happens but Base Candle's high is NOT broken and closed above

### The "Two-Bar Reversal" Trap (Expert Explicitly Addresses This)
> "Some experts say that if two-bar reversal happens then it is valid swing. But as per my observation, until market did not break low [or high] of base candle and close with bearish [or bullish] candle it is not valid swing and does not qualify for entry."

**Locked Rule:** Two-bar reversal alone does NOT confirm swing validity. Base Candle extreme MUST be broken and closed beyond.

### Swing Validity Decision Gate
```
[SWING POINT IDENTIFIED (Base Candle found)]
         │
         ▼
[Did price later break Base Candle's OPPOSITE extreme?]
         │
    ┌────┴────┐
   YES       NO → SWING = INVALID (no POI)
    │
    ▼
[Did candle CLOSE beyond that extreme?]
         │
    ┌────┴────┐
   YES       NO (wick only) → SWING = INVALID (no POI)
    │
    ▼
[SWING = VALID → POI can form]
```

---

## 20. CHOCH Entry Adjustment for Inside CHOCH (Rule 2 & 3)

For Inside CHOCH variants (Rule 2 and Rule 3), the entry placement adjusts:

- **Rule 1 (Standard):** Entry at the broken last HL/LH level (existing spec — unchanged)
- **Rule 2 (Inside Body):** Entry at the broken INTERMEDIATE level (not the last swing, since it wasn't broken)
- **Rule 3 (Inside Wick):** Entry at the wick-pierced level. Lowest strength but KEPT. Validated later with tick-data testing.

---

### 20a. Amended 2026-11-12 — Rule 3 entry placement is not a product entry (amendment A1)

Rule 1 and Rule 2 entry placement (broken last swing / broken intermediate level)
are unchanged. **Rule 3's "entry at the wick-pierced level" is superseded**: a
wick-only CHOCH produces no live entry (§17a). The level may still be recorded for
research.

---

## 21. Model 8: HTF Demand/Supply Zones (D1/H4) — NEW

### Core Concept
Model 8 is a **Multi-Timeframe Confluence Model**. Unlike Models 1–7 (which identify POI via structural geometry on a single detection TF), Model 8 identifies POI as **raw zones on HTF (D1/H4)** and uses **LTF (M5/M1) structure** as the entry confirmation trigger.

### HTF POI Types
| Type | Timeframe | Identification |
|------|-----------|---------------|
| Order Block (OB) | D1, H4 | Last opposing candle before strong impulse |
| Fair Value Gap (FVG) | D1, H4 | 3-candle imbalance gap |
| **Demand Zone** | **D1, H4** | **The single last bearish candle before a strong bullish impulse.** Zone = full high-to-low range of that single opposing candle. (Expert — Frozen) |
| **Supply Zone** | **D1, H4** | **The single last bullish candle before a strong bearish impulse.** Zone = full high-to-low range of that single opposing candle. (Expert — Frozen) |

**Key Rule:** Demand/Supply zones are the **last opposing candles** before the impulse — NOT the impulse candles themselves. This is where institutional orders were placed.

### 3-Step Execution
```
STEP 1: HTF SCAN (D1/H4) — Identify OB, FVG, Demand/Supply zones
STEP 2: LTF APPROACH (M5) — Wait for price to enter zone, watch structural approach
STEP 3: EXECUTION TF (M1) — Entry trigger (Ending Diagonal preferred, BOS, Two-Bar, CHOCH)
```

### Timeframe Responsibilities
| Timeframe | Role |
|-----------|------|
| D1 / H4 | POI Discovery (zones only, no entry signals) |
| M5 | Approach Monitoring (price enters zone, structural signs) |
| M1 | Entry Trigger (actual signal, tight SL placement) |

### Entry Rules
- **Entry:** Limit order at M1 trigger level (within HTF zone)
- **SL:** Below/above M1 structure (2–5 pips typical)
- **RR Target:** Minimum 1:5 (tight SL → naturally high RR)
- **Freshness:** 1-touch rule applies (same as Models 1–7) — see §5a for the
  seek/scan contract amendment (a §5 touch no longer ends the Stage 3 trigger
  seek; the §5 state machine itself is unchanged)
- **Zone boundaries:** Top/bottom of OB, FVG, or Demand/Supply area

### Scoring
- Same 5 pillars as Models 1–7 with HTF zone weighting
- **Bonus (quality-score only):** +0.10 added to confluence quality score if D1 and H4 Demand/Supply zones overlap at the same level (flag `htf_overlap = true`). This does NOT change position size.
- All 6 triggers compatible (Ending Diagonal preferred at M1)

### Model 8 vs Models 1–7
| Aspect | Models 1–7 | Model 8 |
|--------|-----------|---------|
| POI Source | Structural geometry on detection TF | Raw zones on HTF |
| POI Types | CHOCH, QML, EQH, Neckline, Breaker, Origin | OB, FVG, Demand/Supply |
| Detection TF | H4/H1/M30 | D1, H4 |
| Entry TF | Same or 1 TF lower | M1 (2–4 TFs lower) |
| SL Width | 10–30 pips | 2–5 pips |
| RR Profile | 1:2 to 1:4 | 1:5 to 1:10+ |

### Confluence Role
Model 8 is a **full peer** in the modular system. It can combine with any of Models 1–7 on the same price level. For example, a D1 Demand Zone (M8) overlapping with a CHOCH Retest (M3) at the same level = 2-model confluence = elevated quality score.

### Key Distinction
> Models 1–7 = "What is the structure?" (Pattern recognition on detection TF)
> Model 8 = "Where is the zone?" (Zone identification on HTF + LTF trigger)
> **All are equal tags. Confluence of multiple tags = higher quality.**

---

### 21a. Amended 2026-11-12 — Model 8 zones are color-free (amendment A2)

The OB / Demand / Supply rows of §21 ("last opposing candle", "single last
bearish/bullish candle") are superseded **as selection predicates** by §22a:
identification is color-free. Zone width is unchanged (single origin candle, full
OHLC + wicks), and the OB-from-FVG path was already color-free.

### 21b. Amended 2026-11-12 — TP and SL product rules (amendments A3, A4)

- **TP (product) = first valid swing only** (the shipped structural feed on the
  §19-confirmed place-time prefix), with the existing ATR fallback when no
  structural target qualifies. The ESSENCE Model-8 **1:5** profile is a
  **benchmark**, not a product gate or a new ratio.
- **SL (product) = the existing ATR-buffer path** (structural extreme ± buffer).
  The **2–5 pip M1 SL** and the **30-pip** operator note are **benchmarks only**
  (MAE / review), not product stops.
- "RR Target: Minimum 1:5" and "SL: … (2–5 pips typical)" above are therefore
  **superseded for product intent**.

### 21c. Amended 2026-11-12 — no dual confirmation chain (amendment A9)

Structure timeframes (M15 / H1 / H4 / D1) supply **bias and zones**; M1 / M5
confirm and enter **inside the zone only**. The 3-step wording above (§21) is a
zone → approach → entry sequence, **not** an HTF confirmation followed by a second
LTF confirmation. The runtime timeframe choice is unchanged.

---

## 22. Formal Demand & Supply Zone Definition (Expert — Frozen)

> **This definition supersedes any previous Demand/Supply zone descriptions. Use this for all Model 8 zone identification.**

### Valid Demand Zone (Daily / H4)
- **Definition:** The **single last bearish candle** that appears just before a strong bullish impulsive move.
- **Zone Boundaries:** Drawn from the **high** to the **low** of that single opposing candle (full body + wicks).
- **NOT the bullish candles** — the demand zone is the last opposing (bearish) candle before the impulse.
- **Freshness Rule:** 1-touch only (same as all models; seek/scan amendment in §5a). 
- **Evidence:** 650 pip and 2400 pip buy moves from Daily demand zones.

### Valid Supply Zone (Daily / H4)
- **Definition:** The **single last bullish candle** that appears just before a strong bearish impulsive move.
- **Zone Boundaries:** Drawn from the **high** to the **low** of that single opposing candle (full body + wicks).
- **NOT the bearish candles** — the supply zone is the last opposing (bullish) candle before the impulse.
- **Freshness Rule:** 1-touch only (same as all models; seek/scan amendment in §5a).

### Algorithmic Identification
```
DEMAND ZONE (Bullish):
  1. Find a strong bullish impulse move (displacement > 1× ATR)
  2. Look backward from the impulse start
  3. Identify the SINGLE last bearish candle before the impulse (not a group)
  4. Zone = [low of that single bearish candle, high of that single bearish candle]
  5. This is the institutional buy zone

SUPPLY ZONE (Bearish):
  1. Find a strong bearish impulse move (displacement > 1× ATR)
  2. Look backward from the impulse start
  3. Identify the SINGLE last bullish candle before the impulse (not a group)
  4. Zone = [low of that single bullish candle, high of that single bullish candle]
  5. This is the institutional sell zone
```

### Visual Evidence — Demand Zones
- `Expert_Demand_Zone_D1_650pips.png` — Daily demand zone → 650 pip buy move
- `Expert_Demand_Zone_D1_2400pips.png` — Daily demand zone → 2400 pip buy move
- `Expert_Demand_Zone_D1_Wide.png` — Daily demand zone (wider view)

### Visual Evidence — Supply Zones
- `Expert_Supply_Zone_H4_Single.png` — H4 supply zone with clear "supply candle" annotation
- `Expert_Supply_Zone_H4_Multiple.png` — H4 chart with 3 separate supply zones at different levels
- `Expert_Supply_Zone_H4_Retracement.png` — H4 supply zone with price retracement into zone

---

### 22a. Amended 2026-11-12 — Demand/Supply identification is color-free (amendment A2)

> **Supersedes the color predicates in §22 and §21.** The frozen §22 definitions
> stay the historical record; this block is normative where they conflict.

- **No candle color is a selection predicate.** The origin is chosen by **position
  in the displacement spine** (candle index), and direction comes from which impulse
  leg moved — a bullish-bodied candle can anchor demand and a bearish-bodied one can
  anchor supply.
- **Width unchanged:** the **single origin candle**, full high-to-low range,
  wicks included. No multi-candle envelope, no width cap, no ATR width filter.
- §22 algorithmic steps 1, 2, 4, 5 stand; **step 3 ("identify the single last
  bearish/bullish candle") is superseded** by the positional origin rule.
- Implemented as C2b (`smc/poi/models/m8_htf_demand_supply.py::_zones`), with the
  frozen `DISPLACEMENT_MIN_ATR` / `N_BAR_LTF` thresholds unchanged.

---

## 23. Unfilled Order Expiry (V1)

When a limit order expires unfilled, the POI is marked STATE_TESTED and deactivated.

| Timeframe | Expiry (bars) | Expiry (wall-clock) |
|-----------|---------------|---------------------|
| **M5** | 12 bars | ~1 hour |
| **M1** | 30 bars | ~30 minutes |

**Rule:** Order placed → if not filled within N bars → cancel order → POI → STATE_TESTED (no return).

---

## 24. Trigger Expiry Windows (V1 Defaults)

Each trigger has a maximum validity window. If the trigger does not fire within this window, the POI → STATE_TESTED.

| Trigger | Expiry Rule |
|---------|-------------|
| **A – CHOCH Reversal** | 20 M5 bars |
| **B – Leading Diagonal** | 30 bars after Wave 5 completion |
| **C – Ending Diagonal** | Sweep candle + 3 bars |
| **D – Two-Bar Reversal** | Bar immediately following only |
| **E – RSI Divergence** | 15 bars after pattern completion |
| **F – BOS + OB Continuation** | First touch only |

**Rule:** No trigger fires within expiry window → POI → STATE_TESTED. If trigger fires → proceed to execution.

---

### 24a. Amended 2026-11-12 — permanent entry letter map (amendment A7)

| Letter | Pattern | Live |
|---|---|---|
| **A** | CHOCH Rule 1 / Rule 2 (body close) | YES |
| **B** | Leading diagonal (W2 / golden-zone family) | YES |
| **C** | Ending diagonal (W5 throw-under sniper) | **YES — measurement in V1** |
| **D** | Two-bar reversal | YES |
| **E** | Double top/bottom + RSI divergence | YES |
| **F** | BOS + OB / continuation (color-free OB path) | YES |
| — | CHOCH Rule 3 (wick-only) | **NO — research only** (§17a) |

Trigger C is a **live** trigger in V1 (it was missing from some earlier v1 views);
the §24 expiry table above already carries its window. Routing remains
**chronological first-valid** (§12) — no priority hierarchy is introduced.

> **Clarified 2026-11-28 (amendment C1, §24b):** "live" for C means
> **implemented, routable and reachable** — it may fire on the DAY/H1 wiring
> once its terminal swing is observable. It is **not** a fill guarantee: on the
> frozen 2025-09-01→2025-11-30 window C completes but every completion dies at a
> frozen downstream gate (C3 `not_in_between`, a one-shot episode already won by
> F, or no sweep window). See `06_RESEARCH/BRANCH_C_C1_IMPLEMENT_NOTE.md`.

---

### 24b. Amended 2026-11-28 — Trigger C expiry anchor (amendment C1)

The §24 C row ("Sweep candle + 3 bars") is unchanged in **number**. Only the
instant the clock starts is clarified: the "sweep candle" C counts from is a
§27 structural swing, and a swing does not exist as data until `N` bars after
its fractal. Counting 3 bars from the terminal on an H1 confirmation series was
arithmetically unsatisfiable (`bar ≤ terminal + 3` vs `bar ≥ terminal + 5`), so
C could never fire on the only tier it is admitted to.

| Item | Normative value |
|---|---|
| Anchor | `anchor = terminal_index + N(confirm_tf)` — the first bar the terminal swing is observable (`Timeframe.n_bar_confirmation`: 5 for D1/H4/H1/W1, 3 for M30…M1) |
| Legal bars | `anchor … anchor + TRIGGER_C_EXPIRY_EXTRA` (= 3), inclusive; dead from `anchor + 4` |
| Before the anchor | C must not fire (the swing is not knowable yet) |
| Product DAY tier (D1 → H1) | legal terminal ages **5, 6, 7, 8** |
| Conservative bound | for a swing low the §18 base candle may precede the fractal by one bar, so the anchor can be up to one bar early — it can only shorten C's life, never lengthen it |

**Unchanged:** `TRIGGER_C_EXPIRY_EXTRA = 3`, `N_BAR_HTF = 5`, `N_BAR_LTF = 3`,
the A–F windows, the DAY/H4/H1/M15 tier table, C3 (`in_between`), sessions,
EQH, the zone ATR band, and every other trigger. **Lookahead-safe:** the anchor
is index arithmetic on data at or before the evaluation bar; it only delays
expiry and never admits a bar the swing series does not contain.
Design: `06_RESEARCH/BRANCH_C_DESIGN_LOCK.md`. Implementation:
`06_RESEARCH/BRANCH_C_C1_IMPLEMENT_NOTE.md`.

---

### 24c. Amended 2026-11-30 — Trigger E break-search anchor (amendment E1A)

The §24 E row ("15 bars after pattern completion") is unchanged in **number and
anchor**. Only the *earlier-break guard's scan* is clarified: the double
top/bottom pair is a §27 structural swing pair, and the second peak does not
exist as data until `N` bars after its fractal. Scanning for an "earlier"
neckline break from `peak2 + 1` therefore inspected bars during which the pair
was structurally unobservable, and rejected E on a break it could never have
seen (measured: the only qualifying 6m pattern breaks 2 bars before the pair
becomes detectable).

| Item | Normative value |
|---|---|
| Knowability anchor | `knowable_at = peak2.candle_index + N(confirm_tf)` — `Timeframe.n_bar_confirmation`: 5 for D1/H4/H1/W1, 3 for M30…M1 |
| Earlier-break guard | scans `[knowable_at, bar)` — bars the pair was observable on |
| Before the anchor | E must not fire (the pair is not knowable yet) |
| Retro-acceptance | **none** — a break inside the blind window neither fires nor vetoes a break that is live at/after `knowable_at` (this is E1A, not E1B) |
| `completion_index` | the first visible break bar, necessarily `≥ knowable_at`; the 15-bar window runs from there, unchanged |
| Signal data | carries `knowable_at` next to `peak1_index`/`peak2_index` (audit instrumentation) |

**Unchanged:** `TRIGGER_E_EXPIRY = 15`, `N_BAR_HTF = 5`, `N_BAR_LTF = 3`,
`EQH_EQL_TOLERANCE = 4.5`, RSI(14)/Wilder, the `0.5×ATR` zone band, the
neckline formula (`min low` between peaks), DAY admission, C3, sessions,
ONE-STORY and the POI-episode gate (`peak2 ≥ from_bar`). **Lookahead-safe:** the
anchor is index arithmetic on data at or before the evaluation bar; it only
narrows what the guard may reject and never admits a bar `detect_swings` has
not published.
Design: `06_RESEARCH/E1_NECKLINE_KNOWABILITY_DESIGN.md`. Implementation and
measurement: `06_RESEARCH/E1_IMPLEMENTATION_NOTE.md` (S1 FAIL — the anchor
works, but the 6m product path still completes nothing because every completion
precedes its POI's arm bar; the E row stays `DARK_IN_WINDOW`).

---

## 25. In-Between Entry Definition (Default — pending possible expert revision)

An **in-between entry** exists only when BOTH conditions are met:

1. Price enters the zone body (between zone high and zone low), **AND**
2. A valid LTF trigger (any of A–F) fires while price is still inside the zone.

If price only wicks the boundary or closes beyond the zone without a trigger firing inside → treat as **no in-between entry** → activate Fallback Boundary Sweep logic (Section 2, Rule 5).

**Status:** Default — pending possible expert revision.

> **Clarified 2026-11-12 (C3 implementation; master card §3.4):** the in-between
> condition is **REQUIRED product entry validity**, not an option — a trigger
> completion outside the zone body is not a valid entry. The shipped gate uses
> the **completion bar's CLOSE** inside the zone's inclusive high/low
> (`smc/triggers/in_between.py`, reject token `not_in_between`). The
> median-of-zone remains a placement preference only. The Fallback Boundary Sweep
> above stays **design-only** — no product emitter exists in the codebase.

---

## 26. Model 8 +10% Overlap Bonus (Clarified)

- Apply as a **quality-score bonus only** — add +0.10 to the confluence quality score.
- Do NOT change position size.
- If D1 and H4 Demand/Supply zones overlap at the same level → set flag `htf_overlap = true` and add +0.10 to score.

---

## 27. Structural Swing N-bar Parameters (Frozen)

These N-bar parameters define how many bars must confirm a swing on each timeframe class:

| Timeframe Class | N |
|-----------------|---|
| Daily / H4 / H1 | 5 |
| M30 / M15 / M5 / M1 | 3 |

**Rule:** A swing is only confirmed when N bars after the swing bar have been observed and validated per the Base Candle gate (Section 19).

---

## 28. Risk Layer Thresholds (Phase 5) — LOCKED 2026-09-07

Locked by the Lead Architect on 2026-09-07 (Risk Constants Lock decision,
based on the v25_DIAG constant proposal). Source of values: proven inputs in
`03_REFERENCE_CODE/GOLD_SMC_v25_DIAG.mq5`. These are the frozen thresholds
for the Phase 5 risk layer (`smc/risk/`); they are transcribed verbatim into
`04_SRC/smc/config/locked_constants.py` §28.

### 28.1 PureRunner / Break-Even

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `PURE_RUNNER_BE_ATR` | 1.0 | `InpBEActivRR = 1.0` | Move SL to break-even at 1.0× ATR movement. |
| `PURE_RUNNER_BE_BUFFER_ATR` | 0.10 | `InpBEBuffer = 0.10` | BE price = entry + dir × ATR × buffer (slight positive edge, not exact scratch). |

### 28.2 Circuit Breaker

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `CIRCUIT_BREAKER_LOSS_COUNT` | 3 | `InpCBLossCount = 3` | Consecutive losses to trigger the pause (Z-score validated −2.27). |
| `CIRCUIT_BREAKER_PAUSE_HOURS` | 4 | `InpCBPauseHours = 4` | Hours to pause; counter resets on any win or on a new day. |

### 28.3 Same-Level SL Re-Entry Guard

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `SAME_LEVEL_GUARD_ATR` | **0.15** | `InpSameSLZone = 0.15` (running default) | **DECISION RECORDED:** the actual running v25 default is 0.15; the older header comment (0.1) and DEVELOPMENT_PLAN (0.1) are superseded. New SL within 0.15× ATR of the last SL level = blocked. |
| `SAME_LEVEL_GUARD_COOLDOWN_BARS` | 4 | `InpSameSLCooldown = 4` | Bars to block re-entry after a close near the same SL. |

### 28.4 Friday EOD

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `FRIDAY_EOD_CLOSE_HOUR_UTC` | 20 | `InpFridayCloseHour = 20` | Force-close all positions at 20:00 UTC on Friday. |

### 28.5 Spread Grading (ATR-relative, score-tiered)

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `SPREAD_MAX_ATR` | 0.15 | `InpMaxSpreadATR = 0.15` | Max spread as a fraction of ATR, in points. |
| `SPREAD_GRADE_MULTIPLIERS` | A+: 1.5, A: 1.0, B: 0.7, C: 0.5 | v19.7 header | Spread tolerance multiplier by grade over the base `SPREAD_MAX_ATR`. **Semantics are score-tier multipliers, NOT the point bands once listed in DEVELOPMENT_PLAN (to be corrected there).** |
| `SPREAD_GRADE_SCORE_THRESHOLDS` | A+: ≥3, A: ≥2, B: ≥1, C: <1 | v19.7 header as scale origin; **amended 2026-10-11 (Architect ruling, Option MAP)** | Minimum **confluence tag-count** per grade; C = below 1. **Superseded map (0–10 style): A+: ≥8, A: ≥5, B: ≥3, C: <3** — recorded here so the old scale is never restored by accident. Rationale: `score_poi` returns tag counts (~1..n), under which A/A+ were unreachable and every spread-sensitivity conclusion sat a tier too strict. No new 0–10 scorer was built (banned in this ruling). |

### 28.6 Sweep / Failed-Sweep Re-Entry Guard

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `SWEEP_GUARD_ZONE_ATR` | 0.5 | `InpFailedSweepZone = 0.5` | ATR radius within which a new sweep counts as the same failed level. |
| `SWEEP_GUARD_COOLDOWN_BARS` | 4 | `InpPostLossCooldown = 4` | Bars to block re-entry after an SL on the same sweep level. |

### 28.7 Risk % Band and Lot Cap

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `RISK_PCT_MIN` / `RISK_PCT_MAX` | 0.5 / 1.0 | Documented band (v25 ships `InpRiskPct = 1.0`) | **DECISION RECORDED:** keep the documented 0.5–1.0% band; the caller/risk engine chooses a value within it. |
| `LOT_MAX_SAFETY` | 0.10 | `InpMaxLotSafety = 0.10` | Absolute cap on computed lots regardless of formula. |

### 28.8 Optional / Conditional Gates (locked, port only if still needed)

| Constant | Value | Source (v25_DIAG) | Notes |
|----------|-------|-------------------|-------|
| `ADX_MIN_ENTRY` | 25.0 | Production value (`InpMinADXEntry`; v22 test default was 15.0) | ADX trend gate — block ALL entries when ADX < 25. Port only if still required after the core detection stack is proven. |
| `ATR_FLOOR_MIN_SL` | 1.0 | Production value (`InpMinSLDATR`; v22 test default was 0.6) | SLD/ATR floor — block entries when the stop distance is below 1.0× ATR. Port only if still required. |

### 28.9 Explicitly Deferred (do NOT lock yet)

- Immediate Trail parameters (`InpImmTrailATR` etc.) — out of scope for now.
- Fixed-dollar risk mode (`InpFixedRiskDollars`).
- Fixed-lot fallback (`InpFixedLot`).
- Dynamic SL buffers (`InpSLBufTrend` / `InpSLBufRange`).
- PureRunner TP in R-multiples (`InpPureRunnerRR`).

**Primary Phase 5 exit model:** PureRunner (BE at 1.0× ATR + buffer) + FVG Invalidation. Immediate Trail is out of scope for now.

---

*This document is the single source of truth. All other files must align with these locked decisions.*
