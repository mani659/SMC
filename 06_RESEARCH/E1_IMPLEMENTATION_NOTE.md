# E1 IMPLEMENT — Knowability-Anchored Break Search (Trigger E)

**Status:** IMPLEMENTED — **`S1: FAIL`** (0 completions on the frozen 6m product path).
**`CODE_CHANGED: YES`** (one trigger function + tests + harness instrumentation) ·
**`LOGIC_CHANGED: YES`** (Trigger E's break-search anchor only; amendment E1A, `LOCKED_DECISIONS` §24c).
**Authority:** Lead Architect acceptance of **E1A** in
`06_RESEARCH/E1_NECKLINE_KNOWABILITY_DESIGN.md` (§4 R1/R1a, §7 S1).
**Rulings enforced:** E1A only · R1a N from the confirmation TF · no EQH / RSI /
expiry change · S1 acceptance `1 ≤ completions ≤ 3` on the frozen 6m E path.

```
E1_IMPL_STATUS: FAIL
SUITE: 1577 passed, 7 skipped
COMPLETIONS_6M: 0
ROUTES: 0  PLACES: 0  FILLS: 0
S1: FAIL
```

**S1 failed for a reason outside E1A's scope**, and the failure is measured, not
assumed: the knowability anchor works (the superset's first-break stage goes
**0 → 3** and the real trigger fires 3 times), but every one of those
completions lies **20–200 H1 bars before the arm bar of its own D1 POI
episode**, so no product episode exists that could own it. §6.

---

## 1. What changed (one function, one anchor)

`04_SRC/smc/triggers/trigger_e_rsi_divergence.py`

| Item | Before | After |
|---|---|---|
| Earlier-break guard scan | `range(h2.candle_index + 1, bar)` | `range(knowable_at, bar)` |
| `knowable_at` | — | `h2.candle_index + Timeframe.n_bar_confirmation(h2.timeframe)` |
| Bar gate | none | `if bar < knowable_at: return None` |
| Signal `data` | `peak1_index`, `peak2_index` | + `knowable_at` (R9 instrumentation) |
| `_DoublePattern` | — | + `knowable_at: int` |

Everything else is byte-identical: neckline = `min(low)` between the peaks, the
break is still the **first** body close below the neckline among observable
bars, `completion_index` is still that break bar (now necessarily
`≥ knowable_at`), entry = neckline, stop = `structural_sl(h2, +0.3×ATR)`,
`expiry_bars = 15`, bearish/bullish mirroring, zone band `±0.5×ATR`,
RSI(14)/Wilder, EQH 4.5 pips, `h2.level ≥ h1.level`, `h2.candle_index ≥
from_bar`, DAY admission.

**R1a — N source.** `Timeframe.n_bar_confirmation(h2.timeframe)`: the
confirmation series the swings were detected on (`Swing.timeframe`), **not**
`context.execution_timeframe`, which `trigger_router.evaluate_at` leaves at its
`M5` default even on an H1 series (the recorded C1 trap,
`SESSION_HANDOFF.md:139`). The mirrored (bullish) path is unaffected because
`_invert_swings` preserves `timeframe`. Two highs exist at this point by
construction (`len(highs) < 2` returns earlier), so the impossible
"no swing timeframe" case cannot arise.

**Lookahead safety.** `knowable_at` is index arithmetic on `h2.candle_index`
(both < `bar`); the guard only reads `candles[i]` for `knowable_at ≤ i < bar`;
the break check reads `candles[bar]`. No `bar + k` read, and no bar is admitted
that `detect_swings` has not already published.

## 2. Tests — `04_SRC/tests/test_trigger_e_rsi_divergence.py` (10)

| Test | What it pins |
|---|---|
| `test_bearish_double_top_with_divergence` | fires at `KNOWABLE` (= break bar), entry/stop/expiry 15, `data["knowable_at"] == KNOWABLE` |
| `test_bullish_double_bottom_with_divergence` | mirror path fires, `knowable_at` stamped |
| `test_pre_knowable_break_does_not_kill_a_live_break_at_knowable` | **the E1A semantic**: break at `peak2+1` (blind window) + recovered, break again at `peak2+3` → **fires** (pre-E1A: vetoed) |
| `test_visible_earlier_break_after_knowable_still_rejects` | first visible break fires once (`KNOWABLE+1`), a later bar is rejected |
| `test_no_signal_before_knowable` | break live at `peak2+1`, bars `peak2+1` and `peak2+2` silent; **no retro-acceptance** at `KNOWABLE` if the break is gone (E1A ≠ E1B) |
| `test_n_source_is_confirmation_timeframe_not_execution_timeframe` | H1 swings + M5 execution context: fires at `peak2+5`, **not** `peak2+3` |
| `test_no_signal_without_divergence` | second top lower → no pattern |
| `test_no_signal_without_rsi_divergence` | equal highs, at the zone, live break, `r2 == r1` → no signal |
| `test_no_signal_when_second_peak_outside_zone_band` | zone regression |
| `test_no_signal_at_knowable_without_a_break` | observability ≠ break |

Suite: **1577 passed, 7 skipped in 145 s** (`cd 04_SRC && PYTHONPATH=. python -m pytest -q`).

## 3. Measurement — same frozen 6m window, same harness

`06_RESEARCH/scripts/branch_e_closeout_6m.py` re-run unchanged apart from two
read-only adjustments that mirror the amendment (the completion rows carry the
stamped `knowable_at`, and the superset's staged S7 replica uses the same
knowable-anchored window — otherwise it would attribute E1A fires to a stale
guard). Artifacts: `06_RESEARCH/results/e1_implement/` (gitignored).

```
BRANCH_E_HINTS=1 BRANCH_E_OUT=06_RESEARCH/results/e1_implement \
  python 06_RESEARCH/scripts/branch_e_closeout_6m.py
```

| Item | Value |
|---|---|
| Window | warm-up 2025-05-01, exec 2025-06-01 → 2025-11-30 UTC (M5) |
| Exec bars / batches | 35,725 / 249, batch errors 0, menu errors 0 |
| Elapsed | 21.8 min (incl. superset) |
| Scope | E-only tier subset (DAY `(E,)`, H4/H1/M15 `()`); **no tier injection** |
| Armed / episodes | 286 (D1 96 / H4 47 / H1 64 / M15 79) / 652 (DAY 41) |
| Product-path E evaluations | 14,161, signals **0** |
| **Completions** | **0** |
| C3 rejects / routes / placed / fills | 0 / 0 / 0 / 0 |
| Hints fail-loud checks | 16,932 + 949, 0 mismatches |

**Superset (`from_bar = 0`, 285,984 bar × POI rows) — the E1A effect:**

| Stage | Before E1A (close-out) | After E1A |
|---|---|---|
| S3 EQH tolerance | 352 | 352 |
| S4 second peak at zone | 66 | 66 |
| S6 RSI divergence | 66 | 66 |
| **S7 first neckline break** | **0** | **3** |
| Real trigger signals | 0 | **3** (`STAGED_EQUALS_REAL: true`) |

The one qualifying pair is unchanged from the close-out: H1 peaks **1,464 /
1,473**, gap **3.1 pips**, RSI **56.2015 → 56.0208**, neckline 3321.655,
knowable at **1,478**. The first break is at 1,476 (peak2 + 3, inside the
observation-blind window, now correctly ignored); the close at **1,478 is still
below the neckline**, so E completes on the knowability bar — exactly the
condition §4 of the design pre-registered. Three D1 SHORT POIs contain the
pair, hence 3 completions, which is inside the pre-registered `1…3`.

## 4. S1 verdict

**S1: FAIL** — 0 completions on the product path (acceptance required 1–3).
Per the instruction this is FAIL-LOUD, and it is investigated in §5–§6 rather
than "fixed" by widening anything. The pre-registered expectation was derived
from the superset, which evaluates with `from_bar = 0` and therefore cannot see
the POI-episode gate.

## 5. Why the product path is still 0 (measured, one gate)

`06_RESEARCH/scripts/e1_implement_probe.py` places the completions and the arm
bars on the same H1 timeline
(`results/e1_implement/e1_probe_completion_vs_arm.json`):

| POI | peak1 | peak2 | knowable | **completion** | expiry last bar | **arm bar** | completion → arm |
|---|---|---|---|---|---|---|---|
| `poi-005306` | 1464 | 1473 | 1478 | **1478** | 1493 | **1498** | +20 bars |
| `poi-005373` | 1464 | 1473 | 1478 | **1478** | 1493 | **1510** | +32 bars |
| `poi-006302` | 1464 | 1473 | 1478 | **1478** | 1493 | **1678** | +200 bars |

Completion close **2025-07-30 15:00 UTC**; the owning DAY episodes arm on
2025-07-31 11:45, 2025-08-01 00:45 and 2025-08-12 07:45 (sweeps 2025-08-11 and
2025-08-13).

**Erratum (E2 probe, 2026-11-30).** The gap above is measured against the
**arm bar**. On the product path the menu does not evaluate there:
`ProductMenuEngine._route_for` passes `from_bar` = the first H1 close at/after
the **sweep** close, so the real gap is **192 / 192 / 238** H1 bars (anchors
1,670 / 1,670 / 1,716), and E's window ended 177–223 bars early, not 5–205.
The class of the residual and the verdict are unchanged; see
`06_RESEARCH/E2_EPISODE_CHRONOLOGY_DESIGN.md` §1.

Two frozen gates reject, and neither is part of E1A:

1. **POI-episode ownership** — `_detect` requires
   `h2.candle_index ≥ context.from_bar`; peak2 = 1,473 is 25–205 bars before the
   arm bar, so the pair does not belong to any live episode. The pattern
   completes *before* the D1 POI that geometrically contains it is swept and
   armed.
2. **The §24 window** — `TRIGGER_E_EXPIRY = 15` from the completion closes at
   bar **1,493**, still 5 bars before the earliest arm bar (1,498).

So the only E-shaped pattern in six months is chronologically *outside* every
episode that could own it. That is a **third** class of defect (after C1's
validity window and E1A's break scan): not a gap between two clocks, but a
pattern that belongs to a POI which does not yet exist as a product thesis.
Closing it would require either a new POI/episode rule (a pattern may belong to
a POI armed later) or a data-window change — both are policy, neither is
authorized, and neither is a proxy tweak of E.

**Consequence for the design's §9 Q6 / fallback:** E's `DARK_IN_WINDOW` reading
survives E1A. E1A is not *wrong* — it removes a real, measured contradiction and
the superset proves it — but it is **not sufficient** to make E reachable on the
product path in this window.

## 6. Non-goals honoured

No `locked_constants` value edited (`TRIGGER_E_EXPIRY = 15`,
`N_BAR_HTF = 5`, `N_BAR_LTF = 3`, `EQH_EQL_TOLERANCE = 4.5`,
`ZONE_REFINEMENT_ATR` all untouched). No EQH/RSI/tier/C3/F7/session/ONE-STORY/
risk/execution change. No other trigger touched. No FP/A/`from_bar` change to
make a completion appear. No threshold fishing: `knowable_at` uses only the
frozen §27 `N`.

**Working-tree note:** the F7 session-resubmit deltas (`runner.py`,
`pipeline_adapter.py`, their tests) were already uncommitted when this task
started; they were not touched, and this measurement ran with them present
(F7 affects route→place, not E's completion).

## 7. Options (Architect only — none started)

| # | Option |
|---|---|
| **E1-KEEP** | Accept E1A as a correct amendment; keep E `DARK_IN_WINDOW`; record the residual as **episode chronology**, not a break-clock defect. |
| **E2 DESIGN** | Design lock for the episode-chronology defect ("a completed E pattern may attach to a POI armed after it", or explicitly refuse). Needs its own dated ruling + pre-registered window/acceptance. |
| **E1C** | Product-OFF for E (the design's fallback): remove E from `_DAY_TRIGGERS`, state "not offered". |
| **E-REVERT** | Revert the E1A `_detect` change (one `range()` argument + the bar gate); restores 0/0 exactly. |

`SCORECARD`: **no update proposed** — the E row (`DARK_IN_WINDOW`, 0/0/0/0/0)
remains accurate; S1 passed nothing that would change it.

## 8. Governance

`00_LOCKED/LOCKED_DECISIONS.md` §24c (dated amendment, normative) + register row
A12; `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` carry the
2026-11-30 E1 implement entry.
