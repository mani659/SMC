# BRANCH D — FORMAL OFF NOTE (VOLUME GATE / A5)

**Status:** `OFF (volume)` — frozen decision, not a measurement result about the market.
**Date:** 2026-11-29
**Code changed:** NO (`04_SRC` untouched; `locked_constants.py` unchanged)
**Logic changed:** NO
**Scope:** documentation + evidence consolidation only. No D run, no D book, no D proxy.

---

## 1. One-paragraph statement

Trigger D (two-bar reversal + volume absorption) is **OFF because the frozen trigger rule and
the accepted dataset are arithmetically incompatible**, not because D was measured and failed.
The frozen confirmation requires the engulfing bar's volume to be **lower** than the engulfed
bar's (`engulfer.volume < engulfed.volume`). The canonical XAUUSD series carries **volume = 0.0
on every bar** (0 nonzero rows of 1,768,123), and the 12.9 GB MT5 tick export is all-zero in its
volume column as well. `0 < 0` is false, so the trigger returns `None` on every bar of every
tier. This is the A5 data-acceptance ruling of **2026-09-09** (option (a): accept the volume-less
dataset and run the Phase B/C baselines **without** Trigger D). D is therefore OFF **by data**,
recorded as `OFF (volume)` / `OFF_BY_DESIGN`.

---

## 2. The frozen rule (exact, with code pointer)

| Element | Frozen value | Source |
|---|---|---|
| Pattern | Bar 2 engulfs Bar 1 at the POI, same direction as the zone | `04_SRC/smc/triggers/trigger_d_two_bar.py` |
| Mandatory confirmation | `engulfer.volume < engulfed.volume` (absorption proof) | `trigger_d_two_bar.py:56-58` |
| Entry | Limit at 50 % of the engulfing body (**not** market) | `TRIGGER_D_ENGULFING_FILL = 0.5` (`locked_constants.py:185`) |
| Stop | 0.3 × ATR beyond the pattern extreme (shared `structural_sl`) | `trigger_d_two_bar.py` |
| Expiry | Fires on the bar immediately following the engulfing bar only | `TRIGGER_D_EXPIRY = 1` (`locked_constants.py:176`) |
| Admission | DAY = all triggers; H4/H1/M15 = A, D, F | `_DAY_TRIGGERS` / `_TIER_ADF` (`04_SRC/smc/orchestration/product_menu_mtf.py:238-249`) |

**The last row matters for the verdict.** D is not tier-starved and not matrix-blocked. It is
admitted on **all four** tiers, more broadly than A, B, C or E. Its zero is produced *inside the
trigger*, one gate before admission can do any work. So "D has no routes" cannot be repaired by
tier policy, router priority, C3, session, or ONE-STORY — none of them is ever reached.

---

## 3. Why OFF — the A5 data ruling

**A5 (2026-09-09), `06_RESEARCH/DATA_ACCEPTANCE_REPORT.md`:**

- Canonical `XAUUSD_M1.parquet`: **0 nonzero-volume rows of 1,768,123.** Every bar's volume is
  `0.0`.
- The 12.9 GB MT5 tick export (`XAUUSD_mt5_ticks.csv`, 281,514,283 rows) has an **all-zero volume
  column** — MT5 exports tick volume as 0 for this symbol. **Tick data does not rescue A5.**
- Ruling: the dataset is **accepted as volume-less**; Phase B/C baselines run **WITHOUT Trigger D
  as a tradeable path**; per-trigger breakdowns report 0; vendor re-sourcing **deferred** until
  Phase C fidelity justified it.

**Arithmetic, not inference:** with `volume ≡ 0.0`, the comparison `0 < 0` is false on
1,768,123 / 1,768,123 bars. D's confirmation can never pass. A 0 % fire rate here is a
**property of the feed**, and says nothing about whether two-bar reversals with absorption occur
in gold.

**Where the honest zero shows up (consistent across independent reports):**

| Report | D record | Reading |
|---|---|---|
| `DATA_ACCEPTANCE_REPORT.md` | A5 ruled option (a), 2026-09-09 | the binding decision |
| `PHASE_B_FIDELITY_REPORT.md` | **D = 0 ✓** (expected 0 per A5) | 0 confirmed structurally unfireable on the full window |
| `FOUNDATION_RESET_QA_PACK.md` | D **0 trades (0.0 %)** | recorded as structurally dead, not as a silent gap |
| `STAGE3_TRIGGER_VISIBILITY_REPORT.md` | D 0 — "**honest zero, not a scan failure**" | explicitly separated from measurement failure |
| `PRODUCT_BRANCH_LIVENESS_REPORT.md` | **D `OFF_BY_DESIGN`** | the product-path liveness read agrees |
| `PARALLEL_DEDICATED_PATH_DESIGN.md` | D **not proposed**; a D book would be **inert** | no parallel book was ever attempted |

---

## 4. What D's zero is NOT

1. **Not a silent bug.** The trigger is compiled, imported, registered in the router, reachable
   from every tier, and returns `None` for exactly the documented reason. `trigger_d_two_bar.py`
   even records the comparison in its `detail` string (`volume {x:.0f} < {y:.0f}`), so a
   non-firing D is inspectable rather than mysterious. The one documentation defect found
   (`PFE1_PRODUCT_VS_INTENDED_AUDIT.md`, item G) is that D fails **without a diagnostic on a
   zero-volume feed** — a *visibility* gap, not a logic error, and it is what the A5 note plus
   this note make explicit.
2. **Not a routing, tier or priority problem.** See §2: D is admitted on all four tiers. No
   downstream gate can be blamed or exonerated for D, because no completion exists.
3. **Not evidence that D is a bad strategy, or a good one.** D has **no measured outcome on this
   dataset at all** — no completions, no routes, no orders, no fills, no SL/TP distribution.
   `OFF` is a **data-state** classification, not a performance verdict, and it must never be
   quoted as "D does not work".
4. **Not a reason to relax the volume rule.** Lowering or deleting the absorption clause would
   silently redefine D into an untested price-only pattern wearing D's name.

---

## 5. Not probed for fills — explicitly

**D was never run as a book, and no fill probe exists.** Concretely:

- No D-only product scan was executed (unlike A/B/C/E, which each have a 6m close-out). A scan
  would have produced 0 completions on every bar, so it would measure the feed, not the branch.
- No parallel D book, no D superset, no counterfactual. `PARALLEL_DEDICATED_PATH_DESIGN.md`
  records D as "not proposed" precisely because such a book would be inert.
- Therefore **D has no fill count of any kind** — neither 0 nor any other number should be read as
  a fill measurement. The 0 in per-trigger tables is a **completion** count produced by the failed
  volume comparison, upstream of any placement.
- Nothing about D's stop, target, entry geometry or holding time has been exercised. Those parts
  of the rule are **unvalidated**, not validated-and-rejected.

This is stated so that no later reader mistakes an all-zero column for "measured and found
wanting".

---

## 6. What would be required to reopen D

Reopening is a **data + design** programme. It is not a config flip, and there is no acceptable
proxy shortcut.

### 6.1 Data requirement (the binding one)

Either of:

- **(D-1) A real volume feed.** Per-bar volume with documented provenance for XAUUSD over the
  full measurement window — exchange/venue volume, or broker *real* volume (not the current
  all-zero export). Acceptance criteria would be a fresh A5-class ruling: nonzero coverage,
  no long zero runs on active bars, stable session profile, and a stated definition of what the
  number means (contracts, lots, or tick count) because the absorption rule is a **relative**
  comparison and only needs a monotone, session-coherent measure.
- **(D-2) A documented tick-count derivation.** If a corrected tick file retains per-tick records
  but no volume, per-bar **tick counts** can be derived — but only as an explicitly named,
  separately accepted quantity (`volume_proxy = tick_count`), with its own acceptance report and
  its own statement of what it does *not* mean (it measures quote churn, not absorption). Silent
  substitution is not permitted: the constant, the doc and the per-trigger label must say
  `tick_count`, and D's measured results must be labelled as proxy-conditioned.

Until one of those lands, D's rule has no input and stays OFF. A5 remains the governing ruling.

### 6.2 Design requirement (if the data never arrives)

A volume-less "absorption" idea is a **new trigger definition**, not a repair:

- It must be designed and dated (its own design lock), with a pre-registered measurement contract
  and kill criterion, exactly as C1, B5 and E1 were handled.
- It must carry a **different name/tag** (e.g. `D'` / participation-distance two-bar reversal), so
  the historical D record stays interpretable and OFF stays honest.
- It must not be described as "D enabled". The frozen D rule stays frozen and stays OFF.

### 6.3 What is banned as a proxy hack

Explicitly rejected, because each silently rewrites the frozen rule on zero evidence:

- Deriving "volume" from **range, body size, wick length, or OHLC geometry** and calling it volume
  (a volatility measure is not participation).
- **Filling zeros** (forward-fill, interpolation, `1.0`, random jitter) to make `0 < 0` false.
- **Inverting or deleting** the comparison (`engulfer.volume <= engulfed.volume`, or dropping the
  clause) — that is a different trigger.
- **Borrowing another instrument's** volume profile, or a constant spread/liquidity surrogate.
- Any change to `TRIGGER_D_ENGULFING_FILL` / `TRIGGER_D_EXPIRY` "to compensate" for the missing
  gate.

No such change has been made, drafted, or measured.

---

## 7. Effect on programme claims

- **Scorecard tag:** `D — OFF (volume)`. See `06_RESEARCH/FULL_BOOK_ENGINEERING_SCORECARD.md`.
- **D is outside every "all branches fill" or "full book" claim.** A five-of-six-firing book is
  the ceiling on this dataset; D cannot contribute a route on any feed that reports volume as 0.
- **No substitution:** no other branch's fills stand in for D, and D's absence is not compensated
  by loosening anything else.
- **Reopen path is recorded and costed:** data re-sourcing (D-1/D-2) or a named new definition
  (§6.2). Either needs an Architect ruling and, for the design path, a design lock first.

---

## 8. References

| Item | Path |
|---|---|
| A5 data-acceptance ruling (binding) | `06_RESEARCH/DATA_ACCEPTANCE_REPORT.md` |
| Frozen D rule | `04_SRC/smc/triggers/trigger_d_two_bar.py:56-58` |
| Frozen constants | `04_SRC/smc/config/locked_constants.py:176,185` |
| Tier admission map | `04_SRC/smc/orchestration/product_menu_mtf.py:238-249` |
| Phase B per-trigger zero | `06_RESEARCH/PHASE_B_FIDELITY_REPORT.md` |
| Stage-3 visibility (honest zero) | `06_RESEARCH/STAGE3_TRIGGER_VISIBILITY_REPORT.md` |
| Product liveness (`OFF_BY_DESIGN`) | `06_RESEARCH/PRODUCT_BRANCH_LIVENESS_REPORT.md` |
| No parallel D book | `06_RESEARCH/PARALLEL_DEDICATED_PATH_DESIGN.md` |
| Full-book scorecard | `06_RESEARCH/FULL_BOOK_ENGINEERING_SCORECARD.md` |

**CODE_CHANGED: NO · LOGIC_CHANGED: NO · LOCKED_CONSTANTS: UNCHANGED.**
