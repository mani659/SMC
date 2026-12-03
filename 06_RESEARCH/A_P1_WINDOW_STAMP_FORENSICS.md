# A-P1 — WINDOW STAMP FORENSICS

**Status:** PASS (measurement only; no `04_SRC` behaviour change, no constant, no policy)
**Scope:** A isolation book, frozen 6m window (2025-06-01 → 2025-11-30 UTC M5), 47 routes
**Question:** A-P2 concluded that three product-path residuals (`poi-011682`, `poi-013832`, `poi-013339`)
died from a **wall-clock deadline stamp** rather than from the bar-counted F-5 window. That conclusion was
derived from the code path plus an independent rebuild of the detection series. This round asks the same
question of **artefacts**: what deadline did the engine actually write, what did the adapter actually store,
and was the confirmation actually inside the engine's own bar-counted window?

**Answer:** confirmed on all three, from the run's own exports. The engine stamped
`sweep_close + 20 × detection-TF minutes` (a projection that ignores market closure) on **47 of 47** routes;
on the three targets the adapter stored that same past instant as the F7 deadline; all three confirmations
were **inside** the bar-counted window (by 1 d 5 h, 1 d 2 h and 19 h 45 m). Two further routes
(`poi-001020`, `poi-002374`) expired the same way **while in session** — the defect class is wider than the
session-gap framing, and the population the baseline report calls "5 session blocks" is, at the artefact
level, **5 F7 deadline expiries**.

---

## 1. What was instrumented (harness only)

`06_RESEARCH/scripts/branch_a_closeout_6m.py` already read each winner's `product_menu` stamp into
`route_rows` — it simply did not export the field. Three additive columns, **no decision touched**:

| Column | Source (exact) | Why |
|---|---|---|
| `window_end_ts_stamped` | `candidate.signal_data_json["product_menu"]["window_end_ts"]`, verbatim | the deadline the engine actually wrote (`_win` → `_candidate`, `product_menu_mtf.py:1057`) |
| `window_end_ts_bar` | close of `menu._series[det][sweep_index + MENU_EXPIRY_BARS]`, read **after** the replay (empty in the analysed run — see the disclosure below; rebuilt offline instead) | the engine's own bar-counted bound (`_window_end_ts`, `product_menu_mtf.py:788-802`), measured without the "not yet closed" `None` |
| `t_deadline_adapter` | `PipelineAdapter._menu_deadline(candidate)` (pure read, `pipeline_adapter.py:569-600`) | the instant `_resubmit_menu_pending` compares `now` against |

`04_SRC` is untouched: zero production edits, no temporary probe, `locked_constants.py` unchanged. The
capture lives entirely in `ATap` (which restores its patches in `__exit__`).

**Disclosure — which column came from which source.** The analysed replay
(`results/a_p1_stamp_forensics/run1`) carries `window_end_ts_stamped` and `t_deadline_adapter` populated on
all 47 routes, but its `sweep_index` / `window_end_ts_bar` columns are **empty**: the episode join was keyed
on `route.route_id`, which is not the winner id (the bridge builds `<poi>:<trigger>@<bar>` later), so no
episode matched. That keying bug is **fixed** in the harness (keyed on the candidate object identity).
A first attempt to re-run with the fix (`run2`) was interrupted by a runner restart at bar 27,000 / 35,725
and wrote nothing; it was relaunched unchanged and **completed**. In that run the artefact carries the
engine-measured bar end for **46/47** routes (`artefact_engine_series: 46`); the remaining one
(`poi-012314`, already flagged as truncated by the series end) falls back to the rebuild
(`offline_resample_of_run_loader: 1`). `a_p1_stamp_forensics.py run2` fails loud on any disagreement
between artefact and rebuild, and asserts the funnel against the baseline again — it reports the **same**
47/47 stamps, 28/47 stamps short of the bar end, 0/47 confirmations outside the bar window and 5/5
expired-unplaced with the deadline already past at queue, i.e. **every figure in this report is
reproduced from the engine's own column**, not only from the rebuild.

The bar-counted window end quoted below is still produced by the **offline rebuild** the round brief
permits — `resample_ohlcv(load_m1(...), tf)` from the run's own loader, which is exactly how the engine
builds its detection series — and it agrees with the engine column on all 46 measurable routes. It is
independently cross-checked by `A_P2_WINDOW_GAP_DESIGN.md` §1.1, which measured the same three instants
(10-13 17:00 / 11-17 00:45 / 11-19 16:00, identical to the minute).

**Equivalence proof.** The replay's funnel is compared key-for-key against the committed baseline
(`results/a_isolation_baseline/run1`: 120 completions / 47 routes / 18 one-story / 24 placed / 23 fills /
458 episodes / 5 expired). `a_p1_stamp_forensics.py` fails loud on any difference; it found none. An
instrumented run that reproduces the baseline funnel cannot have changed a decision.

---

## 2. The three POIs (artefact values)

| POI | Tier | Sweep (UTC) | Confirm (UTC) | Stamped deadline | Bar-count window end | Confirm vs bar end | Stamp − bar end | Queue instant > deadline | Fate |
|---|---|---|---|---|---|---|---:|---|---|
| `poi-011682` | H1 | 10-10 19:00 | 10-12 22:15 | **10-11 16:00** | 10-13 17:00 | inside by 1 d 5 h 15 m | −49.0 h | **yes** | expired unplaced |
| `poi-013832` | M15 | 11-14 18:30 | 11-16 23:05 | **11-14 23:45** | 11-17 00:45 | inside by 1 d 1 h 40 m | −49.0 h | **yes** | expired unplaced |
| `poi-013339` | H4 | 11-14 08:00 | 11-18 20:15 | **11-17 20:00** | 11-19 16:00 | inside by 19 h 45 m | −44.0 h | **yes** | expired unplaced |

Asserted in code, not eyeballed (any failure stops the run):

1. `confirm_ts <= bar_count_window_end` — **true** for all three (so `_route_for`'s bisect over the engine's
   own window admitted them; F-5's bar count had not closed);
2. `stamped_deadline < bar_count_window_end` — true by 49.0 h / 49.0 h / 44.0 h;
3. `stamped_deadline == sweep_close + 20 × detection-TF minutes` — true exactly (10-10 20:00 + 20 h;
   11-14 19:30 + 5 h; 11-14 12:00 + 80 h);
4. `t_deadline_adapter == window_end_ts_stamped` — true (the adapter took the stamp, not a second guess);
5. `queue_instant > deadline` — true for all three, i.e. the deadline was **already past when the pending
   entry was created**; the expiry is the *first* bar after queueing, not a later erosion.

`poi-013339`'s duplicate `poi-013537` (`dropped_one_story`, owner `poi-013339`) carries the identical stamp
and window — the ONE-STORY drop did not change the diagnosis.

---

## 3. Frame-wide corroboration (all 47 A routes)

| Measure | Value |
|---|---|
| Routes with a stamped window end | **47 / 47** |
| Stamp equals the nominal projection (`sweep_close + 20 × det minutes`) | **47 / 47** |
| Stamp precedes the bar-counted window end (a closure/hole inside the window) | **28 / 47** |
| — by gap size | 49 h × 7 · 44 h × 5 · 48 h × 1 · 1 h × 15 |
| Stamp equals the bar-counted end exactly (no closure in the window) | **18 / 47** |
| Confirmations outside the bar-counted window | **0 / 47** |
| Windows whose 21st detection bar lies past the loaded series | **1** (`poi-012314`, H4, sweep 11-26 08:00 — filled inside the stamp) |
| `menu_expired_unplaced` counter vs classified queued-never-placed rows | 5 = 5 |

Two properties are therefore measured, not assumed: the stamp is **always** the wall-clock projection in
this book, and it never *extends* past the engine's own bound — it only ends early, by up to 49 h (H1) or
44 h (H4). The 1 h gaps are the single missing detection bars already documented in
`MENU_WINDOW_STAMP_RECONCILIATION.md` (§3); the 44–49 h gaps are weekend closures.

---

## 4. The expiry population is five, and two of them are not session cases

`A_ISOLATION_BASELINE_REPORT.md` §5.1 lists five rows as `blocked_session`: `poi-006833`, `poi-012314`
(both **filled**), plus the three expired. At the artefact level that label is wrong on both counts:

| POI | Tier | Confirm (UTC) | Session at submit | Stamped deadline | Bar-count end | Fate |
|---|---|---|---|---|---:|---|
| `poi-001020` | H1 | 06-30 01:20 | **asia** | 06-28 10:00 | (gap 49 h) | **expired unplaced** |
| `poi-002374` | H4 | 08-12 06:05 | **asia** | 08-10 20:00 | (gap 44 h) | **expired unplaced** |
| `poi-011682` | H1 | 10-12 22:15 | none | 10-11 16:00 | 10-13 17:00 | expired unplaced |
| `poi-013832` | M15 | 11-16 23:05 | none | 11-14 23:45 | 11-17 00:45 | expired unplaced |
| `poi-013339` | H4 | 11-18 20:15 | none | 11-17 20:00 | 11-19 16:00 | expired unplaced |

- `summary.json` records `session_blocks: 0` — because F7 never *blocks* on session; it **skips**
  resubmission (`pipeline_adapter.py:652-660`), so the only visible outcome is `menu_expired_unplaced: 5`.
  `routes.csv` agrees: `block_reason` is empty on all five.
- The two rows the report shows as filled are the same rows: they were released by the F7 expiry and then
  placed by the **normal scan / R9 intent** (`poi-012314` also carries `skip_place_far_from_zone`), not by
  a session deferral. Their fills are real; their description is not.
- **`poi-001020` and `poi-002374` were confirmed inside an allowed session** and still expired on the next
  bar, because `now > deadline` is checked *before* the session gate and the deadline was already past.
  So 2 of the 5 expiries have nothing to do with the session gap; the defect class is "wall-clock deadline
  inside a closure-spanning window", of which the session case is a subset.

Exposure: **5 / 47 routes (10.6 %)** of this book, ~**183 / 592 fills** in the parallel-books frame carry a
gap-spanning window (`MENU_WINDOW_STAMP_RECONCILIATION.md` §5), so the latent exposure is far larger than
the five observed expiries.

---

## 5. Mechanism, as measured (sequence, not inference)

1. `_window_end_ts` (`product_menu_mtf.py:788-802`) answers `None` while the detection bar at
   `sweep_index + 20` has not closed. Inside a weekend that is the normal state for days.
2. `_win`/`_candidate` then writes the **nominal projection** into the stamp
   (`product_menu_mtf.py:1057`): `sweep_close + 20 × detection-TF minutes`. Measured 47/47.
3. `queue_menu_candidate` (`pipeline_adapter.py:535-548`) stores `_menu_deadline(candidate)`, which reads
   that stamp first (`:579`). Measured equal to the stamp on all three targets.
4. `_resubmit_menu_pending` (`:642-660`) tests `now > deadline` **before** the session gate. The next bar
   therefore drops the pending entry, increments `menu_expired_unplaced`, and releases the story claim —
   while `_route_for`'s bar-counted bound was still open. Measured: queue instant already past the
   deadline on 5/5, confirmation inside the bar window on 5/5.

The session gap is the occasion; the mismatch is between the window's **bar index** (F-5, frozen,
authoritative) and a **wall-clock timestamp** manufactured only because the index clock had not yet
materialised.

---

## 6. What this round does not decide

- **No O0/O3 ruling is made here.** The diagnosis is now artefact-proven; the question "defect or policy"
  remains the Architect's (`A_P2_WINDOW_GAP_DESIGN.md` §3, §5).
- **No implementation, no constant, no config, no `04_SRC`.** `MENU_EXPIRY_BARS`, session hours, C3 and the
  ONE-STORY rule are untouched.
- **No R7 outcome claim for the three.** Whether each would pass `zone_place_allowed` needs the zone band,
  which `routes.csv` still does not carry (A-P2 §1.3 reaffirmed). The contiguous-window staleness A-P2
  measured (−48.4 % / −139.3 % / −0.2 % of SL) is unchanged by this round.
- **No expectancy, PF or edge statement.** Funnels remain gross (`spread_price = 0.0`).
- **No cross-tag generalisation.** B and C were not re-run; the mechanism is tag-agnostic but the counts
  here are A-only.

---

## 7. Errata this round creates

Two statements in committed artefacts are now measurably wrong and are flagged, not edited here (they are
outside this round's stage list — the docs-only correction round remains pending):

| Artefact | Statement | Status |
|---|---|---|
| `A_ISOLATION_BASELINE_REPORT.md` §5.2 | "their one-shot window closed inside the off-session gap" | **superseded** (A-P2 §1.2; confirmed here §5) |
| `A_ISOLATION_BASELINE_REPORT.md` §5.1 | five rows labelled `blocked_session`, two of them listed as such while filled, and the two in-session expiries absent | **superseded** (§4 above) |
| `ISOLATION_SYNTHESIS_A_B_C.md` §4 | same mechanism sentence | **superseded** |

The **3/6** figure itself is unaffected: three of the six session-gap instants expired unplaced on the
product path — that count is measured and stands. What changes is its *explanation*, and the fact that the
defect also occurs without any session involvement (2 further routes).

---

## 8. Reproduction

```
# 1. the analysed run (stamp + adapter deadline; bar end rebuilt offline by the script)
BRANCH_A_PROFILE=6m BRANCH_A_HINTS=1 \
  BRANCH_A_OUT=06_RESEARCH/results/a_p1_stamp_forensics/run1 \
  python 06_RESEARCH/scripts/branch_a_closeout_6m.py
python 06_RESEARCH/scripts/a_p1_stamp_forensics.py run1

# 2. optional engine-side cross-check of the rebuilt bar ends (fixed keying)
BRANCH_A_PROFILE=6m BRANCH_A_HINTS=1 BRANCH_A_MEMO=1 \
  BRANCH_A_OUT=06_RESEARCH/results/a_p1_stamp_forensics/run2 \
  python 06_RESEARCH/scripts/branch_a_closeout_6m.py
python 06_RESEARCH/scripts/a_p1_stamp_forensics.py run2   # fails loud if artefact != rebuild
```

Artifacts (gitignored): `results/a_p1_stamp_forensics/run1|run2/{routes,completions,orders,fills}.csv`,
`summary.json`; `results/a_p1_stamp_forensics/{routes_stamp_forensics.csv,summary.json}`.
The analysis script asserts the funnel against `results/a_isolation_baseline/run1`, the five expiry
identities, and every target claim above; any violation stops it — including a disagreement between an
artefact bar end and the rebuild (`run2`).

---

## RETURN BLOCK

```
AP1_STATUS: PASS            (measurement only; no 04_SRC behaviour change, no constant)
DIAGNOSIS_CONFIRMED: YES
THREE_POIS:
  poi-011682 H1  confirm 10-12 22:15 | stamp 10-11 16:00 | bar end 10-13 17:00 | gap -49.0 h | inside YES
  poi-013832 M15 confirm 11-16 23:05 | stamp 11-14 23:45 | bar end 11-17 00:45 | gap -49.0 h | inside YES
  poi-013339 H4  confirm 11-18 20:15 | stamp 11-17 20:00 | bar end 11-19 16:00 | gap -44.0 h | inside YES
FRAME: 47 routes | stamp == nominal 47/47 | stamp < bar end 28/47 | confirmations outside bar window 0/47
EXPIRY POPULATION: 5 (poi-001020, poi-002374 in-session; poi-011682, poi-013832, poi-013339 session-gap)
                   queue instant already past deadline 5/5 | confirm inside bar window 5/5
HARNESS: 06_RESEARCH/scripts/branch_a_closeout_6m.py — 3 additive export columns (no decision reads them)
BAR_END_SOURCE: engine column where exportable — run2 46/47 engine-measured, 1 rebuilt (truncated route);
                  offline rebuild agrees on all 46; run1's engine columns were empty (join-key bug, fixed)
ANALYSIS: 06_RESEARCH/scripts/a_p1_stamp_forensics.py (fail-loud assertions)
DOC: 06_RESEARCH/A_P1_WINDOW_STAMP_FORENSICS.md
CODE_CHANGED: NO — 04_SRC untouched, locked_constants untouched, no temporary production probe
FUNNEL EQUIVALENCE: identical to results/a_isolation_baseline/run1 on all 12 compared summary keys
ERRATA FLAGGED: baseline §5.1 population + §5.2 mechanism; synthesis §4 mechanism (docs-only fix pending)
LOGIC_CHANGED: NO
NEXT_READY: O3 implement prompt if the Architect rules the stamp a defect; re-open A-P2 if ruled policy
```
