# BRANCH B — 6-MONTH B-ONLY PRODUCT SCAN + VERDICT

**Status:** COMPLETE 2026-11-29. **`LOGIC_CHANGED: NO`** · **`CODE_CHANGED: NO`**
**Companion:** `06_RESEARCH/BRANCH_B_STORY_CARD.md` (intended story vs as-coded path)
**Upstream:** `06_RESEARCH/BRANCH_B_DESIGN_LOCK.md`,
`06_RESEARCH/BRANCH_B_ROOT_CAUSE.md`, `06_RESEARCH/BRANCH_B_E2E_REPORT.md`
(3m mixed-book audit: 5 completions / 5 C3 rejects / 0 routes)
**Harness:** `06_RESEARCH/scripts/branch_b_closeout_6m.py`
**Artifacts (gitignored):** `06_RESEARCH/results/branch_b_closeout_6m/`
(`summary.json`, `completions.csv`, `c3_rejects.csv`, `routes.csv`,
`episodes.csv`, `orders.csv`, `fills.csv`, `run.log`)

No expectancy, PF, win-rate or edge statement is made anywhere in this report.

---

## 1. Question

Does Trigger B — Leading Diagonal — complete, pass C3, route, submit, survive
session / ONE-STORY, place and fill on the **product menu path** over the frozen
**6-month** window, and if it does not, **which gate killed it**? Report counts,
geometry and death reasons only. The pre-registered decision rule is stated in §8
before the counts are read.

---

## 2. Window (declared before any count was read)

| Field | Value |
|---|---|
| M1 load / warm-up | **2025-05-01 00:00 UTC** |
| Exec bounds | **2025-06-01 → 2025-11-30 23:59 UTC** (M5) |
| Exec TF | M5 |
| Detection TFs | D1, H4, H1, M15 |
| Detection batches | every 48th M15 close (12 h) — **249** instants |
| Loop start (first available M5 bar) | **2025-06-01 22:00 UTC** (2025-06-01 is a Sunday; no bar is synthesised) |

This is the **same frozen 6m product calendar** used by
`06_RESEARCH/scripts/frozen_funnel_6m_new_contract.py` and by the A close-out
(`LOCKED_LOAD 2025-05-01`, `LOCKED_FROM 2025-06-01`, `LOCKED_TO 2025-11-30`),
tilted onto the menu composition of `product_branch_liveness.py`. Nothing was
re-picked after counts were seen.

The 3m parity profile is the LOCKED Phase-4 calendar used by the branch liveness
audit and by `BRANCH_B_E2E_REPORT.md`: M1 load 2025-08-01, exec
2025-09-01 → 2025-11-30 UTC.

---

## 3. Composition (imported, not forked)

Identical to the branch-liveness / A close-out product path, with one
**measurement-scope** change:

```
MultiTFProductRuntime.run_batch            detection batches -> armed POIs
  -> ProductMenuEngine.register_armed      F5 arm instant = batch decision instant
  -> ProductMenuEngine.on_execution_bar    R2 sweep -> one-shot window -> confirm
  -> PipelineAdapter.queue_menu_candidate  ONE STORY intake -> risk seam
  -> BacktestRunner                        risk -> pending LIMIT -> M2 touch -> SL/TP/BE
```

* The per-bar driver is **`menu_trade_funnel.MenuCycle`, imported verbatim** (the
  same reuse as `product_branch_liveness.py` and `branch_a_closeout_6m.py`), so the
  batch cadence, feed visibility (`as_of` = M5 bar close), one-submit call site and
  runner wiring are the frozen ones.
* Risk/session configuration is the frozen FR-4 one: `allowed_sessions = (ASIA,
  LONDON, NEW_YORK)`, `news_events = []`, `spread_price = 0.0`, default
  `CostConfig`.

### 3.1 B-only scoping — admission preserved, competition removed

`ProductMenuEngine(tiers=B_TIERS)` where `B_TIERS` is the frozen
`PRODUCT_MENU_TIERS` with each tier's `trigger_types` narrowed to the triggers it
**already admits** that are Trigger B:

| Tier | Detection | Confirmation | Frozen trigger set | B-only set |
|---|---|---|---|---|
| DAY | D1 | H1 | `_DAY_TRIGGERS = tuple(TriggerType)` | **`(B,)`** |
| H4 | H4 | M5, M15 | `_TIER_ADF = (A, D, F)` | `()` |
| H1 | H1 | M5, M1 | `_TIER_ADF = (A, D, F)` | `()` |
| M15 | M15 | M1 | `_TIER_ADF = (A, D, F)` | `()` |

As coded, B is in `_DAY_TRIGGERS` but **not** in `_TIER_ADF`
(`product_menu_mtf.py:238-250`), so B is admissible on the **DAY tier only**. The
narrowing keeps B where it is admitted and removes every other trigger from every
tier. It does **not** inject B onto H4/H1/M15: that is R1's counterfactual
(`r1_pure_tag_books.py`), not the product path, and would be a tier-map change —
banned here. Detection TFs, confirmation TFs, `MENU_EXPIRY_BARS = 20`, the
sweep/arm/§5 rules and the tier table are otherwise untouched. No `04_SRC` file is
edited.

**Honesty about that scoping (material).** B-only is not a neutral filter: with no
other branch competing for a POI's one-shot menu episode, B wins episodes it loses
in the mixed book. So:

* this scan measures **B's own funnel** — "if B's confirmation is what the menu
  trades, what happens?" — and is an **upper bound** on B's product contribution;
* the mixed-book measurement of B's *contribution* is the recorded 3m liveness run
  (`BRANCH_B_E2E_REPORT.md`: 5 completions, 5 C3 rejects, 0 routes), where F owned
  the episodes that B can win here.

Both numbers are reported; neither is presented as the other. The 3m profile is run
as a parity check against the recorded mixed-book B funnel (§6.6).

---

## 4. Instrumentation (read-only, restored in `finally`)

| Tap | What it records |
|---|---|
| `LeadingDiagonalTrigger.evaluate` wrap | every non-`None` B completion: POI, detection TF, confirmation TF, bar index, bar-close UTC, session, signal entry/stop, impulse origin/Wave-5 index, and the full C3 geometry (zone bounds, fib band, overlap, close/entry outside, ATR) |
| `ProductMenuEngine._candidate` wrap | C3 `not_in_between` rejects (the choke point that turns a completion into "no plan"), with the completion close and zone bounds |
| `ProductMenuEngine.register_armed` wrap | armed POIs by detection TF |
| `ProductMenuEngine.on_execution_bar` wrap | the `as_of` instant (submit clock) |
| `PipelineAdapter.queue_menu_candidate` wrap | submit instant + session at submit + intake verdict |
| `PipelineAdapter._duplicate_story` wrap | ONE-STORY drops counted **directly** per trigger (not by elimination) |
| `CountingOrderBook` / `PositionStore` subclasses | placement and fill rows with the production `trigger` field |
| `menu.episodes()` export | per-tier episode ledger (`episodes.csv`), so mid-tier expiries are not read as B deaths |

No return value is altered by any tap; no strategy module, tier, threshold, constant
or risk rule is edited; `locked_constants.py` is untouched.

**Session classification** uses the frozen §2 hours through
`smc.utils.timestamps.detect_session` (Asia 00–07, London 07–13, NY 13–20 UTC;
**20:00–24:00 UTC belongs to no session**).

**Fail-loud trigger mix.** The harness aborts if any route, order or fill is not
`B` (`TRIGGER_MIX_VIOLATION`). The 6m run recorded 3/3 routes, 1/1 orders and 1/1
fills with `trigger = B`; 0 violations.

---

## 5. Cost, and the harness-level optimisation

The frozen menu path is super-linear: `_route_for` calls `_swings_for(ctf)` on every
new confirmation bar while an episode is live, and the frozen `_swings_for`
rebuilds `detect_swings` from scratch when the series length changes. Over 6 months
that is prohibitive for a measurement run.

The harness therefore installs the **same incremental `SeriesState` hints** used by
the A close-out (`branch_a_closeout_6m.py` §5), through the documented
`TriggerRouter.evaluate_at(..., evaluation_candles=, evaluation_swings=, hints=)`
contract. It is harness-only, instance-scoped, restored in `finally`; production
files are not modified.

**Decision-identity evidence.** Two independent checks, and one stated limit:

1. **A/B on the 6m first 2,500 M5 bars, hints OFF vs ON** — *counter-identity
   only.* The slice contains **no B completion**, so the funnel CSVs are empty
   (their SHA-256 is the empty-file hash on both sides). What it does prove is
   that every arming/menu counter is identical:

   | | OFF | ON |
   |---|---:|---:|
   | B completions / C3 rejects / routes | 0 / 0 / 0 | 0 / 0 / 0 |
   | armed POIs (D1/H1/H4/M15) | 12 (4/3/3/2) | 12 (4/3/3/2) |
   | episodes opened / expired / active | 8 / 7 / 1 | 8 / 7 / 1 |
   | `confirm_bars_evaluated` | 3,143 | 3,143 |
   | `MENU_COUNTERS` | — | **identical** |
   | elapsed | 1.7 min | 0.2 min |

2. **Fail-loud value checks on the completion path (the decisive check).** The
   full 6m run performed **16,902** router swing checks and **945** `_swings_for`
   checks against the frozen `detect_swings`; a mismatch raises `HintMismatch`
   and aborts. Result: **0 mismatches**. The 3m run performed 3,728 + 229 checks,
   also 0 mismatches. The checks sample the actual B evaluation path (every 25th
   router call, every 200th `_swings_for` call), so a systematic hint error would
   raise rather than pass silently.

3. **Limit, stated:** a *full* un-hinted 3m A/B was attempted and **abandoned as
   infeasible** — the un-hinted path is super-linear (≈3,000 of 17,840 bars in
   ~2 min, then no progress for >20 min), so it would run for hours. The
   partial OFF artifacts were removed. The A/B is therefore counter-identity,
   and the completion-path guarantee is the fail-loud check (2), not a second
   full funnel.

---

## 6. Results — 6-month window

**Run:** single continuous pass, `EXEC_BARS_RUN = 35,725`, `BATCHES = 249`,
`BATCH_ERRORS = 0`, `MENU_ERRORS = 0`, elapsed **1,118 s (18.6 min)**;
`SECTION_SECONDS`: `menu_on_execution_bar` **652.4 s** (58.3 %),
`detection_batch` 448.2 s (40.1 %), `runner_on_bar` 12.2 s (1.1 %).

### 6.1 The funnel, exactly

| Stage | Count | Note |
|---|---:|---|
| Armed POIs | **286** | D1 96 · H1 64 · H4 47 · M15 79 (280 still in the armed map at window end — see the arming-book note below) |
| B completions (non-`None`) | **16** | 16 distinct POIs; all **D1/H1**; all at **2025-11-13 19:00 UTC** (one shared B signal) |
| — C3 `not_in_between` rejects | **13** | completion close outside the POI body |
| **B routes** (menu winners) | **3** | all DAY D1/H1; all the same zone/plan |
| — ONE-STORY intake drops | **2** | duplicate plan already live |
| Submitted to the risk seam | **1** | `menu_submitted` |
| — session blocks | **0** | all three routes are NY 19:00 |
| — other blocks (news/breaker/same-level/sweep/spread/R7) | **0** | — |
| **Placed** | **1** | in-session |
| **Fills** | **1** | opened position |
| Unfilled placements | **0** | price touched the limit |

**Arming-book note (accounting precision).** Only two writers remove an entry from
`ProductMenuEngine._armed`: `_win` (`_consumed.add` + `_armed.pop`) and
`retire` (`product_menu_mtf.py:516-523`). `PipelineAdapter._drop_duplicate_poi`
does **not** call either — it only clears the adapter's workflow/pending state — so
the 2 ONE-STORY losers leave the armed map through the adapter's F6
`prune_terminal` sweep (`pipeline_adapter.py:968`), which retires terminal POIs in
a batch. The measured 286 → 280 is therefore **3 wins (`_win`) + 3 `menu.retire`
calls (that F6 sweep, which includes the 2 ONE-STORY losers)**; it is not 3 + 3
"retired at intake".

**Arithmetic closes on every seam:** `16 = 13 C3 + 3 routes`;
`3 = 2 ONE-STORY + 1 submitted`; `1 = 0 session + 1 placed`;
`1 = 1 filled + 0 unfilled`. No route is unaccounted for.

**Episode (one-shot) deaths, per tier** — this is the correction that keeps the
633 headline honest:

| Tier | Episodes | Won | Expired without a plan | Active at window end |
|---|---:|---:|---:|---:|
| **DAY (B-admissible)** | **41** | **3** | **29** | **9** |
| H4 (no B trigger) | 71 | 0 | 68 | 3 |
| H1 (no B trigger) | 146 | 0 | 145 | 1 |
| M15 (no B trigger) | 394 | 0 | 391 | 3 |
| **Total** | **652** | **3** | **633** | **16** |

The B-relevant denominator is the **DAY tier: 41 episodes, 3 won, 29 expired
without a plan, 9 still active at window end**. Of the 29 DAY expiries, **10** ended
after a C3-rejected completion and **19** never produced a B completion inside their
window. The other **3** C3 rejects sit on windows still **active** at the window end
(the 2025-11-13 completion is 17 days before the end and the D1 window is 20
detection bars), so the 13 rejects split **10 expired + 3 still open**. The 611
mid-tier episodes cannot produce a B plan by construction (B is not in `_TIER_ADF`);
their 604 expiries are **not** B deaths and are excluded from any B-rate statement.

So the dominant B death is **pre-plan on its own tier**: 29 of 41 DAY windows
(70.7 %) close without a B plan. That is a statement about the trigger's frequency
and C3 geometry, not about any gate downstream of the plan.

### 6.2 Death reasons (the only thing that matters for the verdict)

| Reason | Count | Share | Class |
|---|---:|---:|---|
| Filled | 1 | 33.3 % of routes | completion |
| **ONE-STORY duplicate** | **2** | **66.7 % of routes** | plan identity (not a lost trade — see 6.4) |
| Session (single submission, no retry) | 0 | 0 % | — |
| C3 reject (pre-route, from the 16 completions) | 13 | 81.3 % of completions | geometry (**10 on expired windows, 3 on still-active windows**) |
| DAY window expired without a plan | 29 of 41 DAY windows | 70.7 % | **10 after a C3 reject + 19 with no completion** |
| DAY window still active at window end | 9 of 41 DAY windows | 22.0 % | 3 after a C3 reject + 6 with no completion |
| Mid-tier episode expired (no B trigger admitted) | 604 of 611 | — | **not a B death** |

No other blocker fires for B in this window: **zero** news, breaker, same-level,
sweep, spread or R7 `skip_place_far_from_zone` blocks; `menu_retry_blocked = 0`,
`menu_resubmitted = 0`, `menu_pending = 0`.

### 6.3 C3 geometry — the 16 completions are one signal

All 16 completions are the **same B signal**: same direction (LONG), same Wave-5,
same origin (4096.845), same entry (4170.885), same stop (4096.845), same
completion instant (2025-11-13 19:00 UTC). Only the POI body differs. The geometry
(ATR14 = 21.084):

| Band vs POI body | Completions | What it means |
|---|---:|---|
| Band **entirely outside** the body (overlap 0) | **11** | no close satisfying B can satisfy C3 |
| Band **intersects**, close **outside** | **2** | a sliver exists, but the first close missed it |
| Band **intersects**, close **inside** | **3** | C3 passes; all three are the same zone/plan |

The two sliver misses are not marginal:

| POI | Zone | Band overlap | Close − zone top | Close − zone top in ATR |
|---|---|---:|---:|---:|
| `poi-012308` | 4127.555–4155.075 | 1.663 | **+2.564** | 0.12 ATR |
| `poi-012378` | 4131.748–4153.465 | 0.053 | **+4.174** | 0.20 ATR |

The 13 rejects span `close_outside` from **−45.536** to **+161.864** (median
**+25.891**); the three passes sit at **−60.356** relative to the zone top (i.e.
inside the body, 60.356 below the top and above the bottom). The distribution is
strongly separated, not a tuning continuum: 10 bands sit entirely **below** their
zone, one zone (`poi-012444`, 4179.355–4203.175) sits entirely **above** the band,
two zones overlap the band by a sliver but the first close missed, and only the
`poi-004305`-class zone overlaps enough for the first close to land inside.

### 6.4 The three C3 passes are one plan; ONE-STORY collapses them to one

The three passes are three **nested/duplicate D1 POIs** with the same body:

| POI | Zone | Close | Overlap | Plan | Intake |
|---|---|---:|---:|---|---|
| `poi-012560` | 4153.465–4217.995 | 4157.639 | 17.42 | LONG 4170.885 / 4096.845 / 4179.625 | **submitted** |
| `poi-012607` | 4153.465–4217.995 | 4157.639 | 17.42 | identical | ONE-STORY drop (owner `poi-012560`) |
| `poi-012691` | 4153.465–4217.995 | 4157.639 | 17.42 | identical | ONE-STORY drop (owner `poi-012560`) |

The locked ONE-STORY rule fires exactly as designed: same direction + same trigger
+ exact same entry/SL/TP + overlapping zone ⇒ the second and third proposals are
retired, and the surviving twin places. This is the behaviour
`BRANCH_B_ROOT_CAUSE.md` §4 predicted ("had they routed, the locked ONE-STORY rule
would have collapsed the three identical-zone POIs at intake"). It removes
**duplicate proposals**, not B opportunities.

### 6.5 The one placement and fill

| Field | Value |
|---|---|
| POI | `poi-012560` (ticket 1) |
| Direction | LONG |
| Entry (limit) | **4170.885** |
| SL | **4096.845** |
| TP | **4179.625** |
| Volume | 0.1 lot |
| Placed | 2025-11-13 **18:55 UTC** (NY) |
| Filled | 2025-11-13 **19:00 UTC** (NY) |
| Outcome | **not used** — `fills` counts opened positions; no PnL/PF/edge claim |

The limit rested five minutes and was touched on the 19:00 bar. No session block,
no R7 deferral, no expiry: the plan reached the order book and filled exactly as
the composition describes.

### 6.6 3-month parity vs the recorded mixed-book SIGNAL_ONLY evidence

The 3m B-only run is the bridge between the mixed-book audit and the 6m scan:

| Book (3m window) | B completions | C3 rejects | B routes | ONE-STORY | submitted | placed | fills |
|---|---:|---:|---:|---:|---:|---:|---:|
| **3m mixed** (`BRANCH_B_E2E_REPORT.md`) | **5** | **5** | **0** | 0 | 0 | 0 | **0** |
| **3m B-only** (this scan) | **11** | **10** | **1** | 0 | 1 | 1 | **1** |
| **6m B-only** (this scan) | **16** | **13** | **3** | 2 | 1 | 1 | **1** |

The 3m B-only 11 completions are exactly the mixed book's 5 plus the **six D1 POIs
that F had already won** in the mixed book (`poi-003390`, `poi-004095`,
`poi-004157`, `poi-004305`, `poi-004307`, `poi-004385`). With F removed, those
episodes are no longer consumed, so B completes on them too. One of them —
`poi-004305`, zone **4153.465–4217.995** — has a close **inside** the body, so C3
passes and B routes/fills.

That is the whole difference between the mixed-book "SIGNAL_ONLY" result and this
scan: **the mixed book gives B only the out-of-body completions; the B-only book
also gives B the one in-body zone — and F owns that zone in the mixed book**
(`BRANCH_B_ROOT_CAUSE.md` §2 lists `poi-004305` among the six earlier F wins).

The 6m scan adds five more D1 POIs to the same event; the in-body class is the same
`poi-004305`-class zone, now represented by three nested POIs
(`poi-012560/-012607/-012691`). The 6m route/fill is therefore **one plan**, not a
new B regime.

### 6.7 Cross-window mapping (plan, not id)

POI ids are window-dependent (deterministic counter from the window start), so the
3m/6m comparison is by plan/zone:

| 6m POI(s) | 3m counterpart | Zone | Geometry |
|---|---|---|---|
| `poi-012560/-012607/-012691` | `poi-004305` | 4153.465–4217.995 | **C3 pass** (close 4157.639 inside, overlap 17.42) |
| `poi-012308` | `poi-004032` | 4127.555–4155.075 | sliver 1.663; close +2.564 |
| `poi-012378` | — (6m nested addition) | 4131.748–4153.465 | sliver 0.053; close +4.174 |
| `poi-012311/-012381/-012447` | `poi-004029/-004092/-004154` | 3940.685–3995.775 | close +161.864; entry +175.110 |
| `poi-012559/-012606/-012690/-012891` | `poi-004307/-004385` (and `poi-004759`, wider top) | 4024.295–4131.748 | close +25.891; entry +39.137 |
| `poi-011635/-011684` | `poi-003390` class | 3975.925–3995.775 | close +161.864; entry +175.110 |
| `poi-011864` | — (6m addition) | 3940.685–4022.748 | close +134.891; entry +148.137 |
| `poi-012444` | `poi-004095/-004157` | 4179.355–4203.175 | zone above the band; close −45.536 |

This is a dated-arithmetic check, not a determinism claim: the mixed book's five
completions reappear unchanged (same plan, same instant), and the extra completions
are the F-won POIs plus 6m-window nested structures.

### 6.8 Where the 6m cost went (measured)

`SECTION_SECONDS`: `menu_on_execution_bar` **652.4 s** (58.3 %),
`detection_batch` 448.2 s (40.1 %), `runner_on_bar` 12.2 s (1.1 %), total
1,118 s (18.6 min). The menu is the cost centre by construction — it evaluates
every closed confirmation bar of every live episode (the F2 "every bar" rule).
B-only is far cheaper than the A-only 6m run (33.1 min) because only the DAY tier
can produce a B route; the mid-tier `_route_for` calls still run but evaluate no
trigger.

### 6.9 What the 6m scan says about B4 and B5

* **B4's wording needs one correction.** "Signal-only by construction" is too
  strong. B is signal-only **in the mixed book** because F/one-shot consumption
  takes the only C3-valid POI class before B completes. The B-only upper bound is
  **3 routes / 2 ONE-STORY / 1 placement / 1 fill** over 6m. The correct claim is:
  *"B is signal-only in the mixed product book; its trigger geometry can produce a
  C3-valid completion, but the mixed book allocates that zone to F."*
* **B1–B3 remain killed by the same measured geometry.** Nothing in this scan
  revives the entry re-anchor (F1), the entry-containment gate (F2) or the band-
  intersection admission filter (B3); the in-body class passes C3 without any of
  them.
* **B5 remains a new trade definition, not a hotfix.** The scan does not authorize
  B5. If the Architect wants a routable B *as a product branch*, the question is
  now sharper: it is an **allocation/competition** question (who owns a POI that
  both F and B can trade), not a geometry question. B5 (zone-owned plan) is still
  available as a separate definition task, with its own window and metric.

---

## 7. Determinism and limits

### 7.1 Determinism

**Two full 6m runs — same-code repeat, not a dual-code determinism claim.** The run
was repeated after a summary-only accounting edit (`submitted` = `menu_submitted`,
plus the episode export); the funnel counts were unchanged at **16 / 13 / 3 / 2 / 1 /
1**. The final decision artifacts are stamped below (this is an artifact stamp, not a
cross-run byte-identity claim — the pre-edit hashes were overwritten):

| Artifact | SHA-256 |
|---|---|
| `completions.csv` | `064f0fe811133d7e426f03bd2c967610bcb46c333ac051fce8c3d7d4272f79a8` |
| `c3_rejects.csv` | `75440d0dea163174a47caf6a6f46c564add56b62d729eae49f946011b1536296` |
| `routes.csv` | `1cbd781b6c572a21ef333bc1543265f7f94b9e559d97bec2e5551f9b1521fa0d` |
| `episodes.csv` | `669d2a023f3951e48e73279af2d1789f51962c42692db751a1e4cd8584ca9a01` |
| `orders.csv` | `81f92798621780f57b86c2ed9afc05f08a0558f9370eb8601c5a8b10a9e78943` |
| `fills.csv` | `390aa74f2e3438262dd1f2493797663980f6c930f5d67c815ec7a84f5e22e1e9` |

Also recorded: the hints A/B (§5) and the 16,902 + 945 fail-loud value checks
against the frozen detector (§5), plus the trigger-mix abort (§4).

### 7.2 Limits (stated, not softened)

1. **B-only scoping is an upper bound on B's product contribution.** With no other
   branch competing for a POI's one-shot episode, B wins episodes the mixed book
   gives to F. The 6m funnel is therefore "B's own funnel", not "what the 6m mixed
   product book would have traded".
2. **No 6m mixed-book run exists** (the frozen menu composition needs hours per six
   months; the recorded mixed measurement is the 3m liveness run: B = 5
   completions, 5 C3 rejects, 0 routes, 0 fills). The 6m mixed-book B count is
   **not measured**; the report infers the competition effect from the 3m mixed
   book and the F-won POI list, and labels it as an inference.
3. **One shared B signal, not 16 independent events.** All 16 completions are the
   same impulse/entry/stop at the same instant; the counts measure POI geometry,
   not B frequency. A different window could have a different impulse and a
   different count.
4. **Zero spread / zero cost, `news_events=[]`** — the frozen FR-4 diagnostic
   convention, not execution realism. No PnL, PF, expectancy or edge is computed or
   implied.
5. **Fills count opened positions**, not outcomes; positions still open at
   2025-11-30 are not counted as fills-with-outcome.
6. **The harness hints are measurement-only** and were validated by the fail-loud
   value checks on the completion path (16,902 + 945, 0 mismatches); the 2,500-bar
   A/B is counter-identity only, as stated in §5. A value mismatch would have
   failed the run, not been silently tolerated.
7. **POI ids are window-dependent**, which is why §6.7 maps events by plan, not by
   id.
8. **Mid-tier expiries are not B deaths.** 604 of the 633 episode expiries are on
   tiers where B is not admitted; the B-relevant denominator is the 41 DAY
   episodes.

---

## 8. Verdict

**Pre-registered rule (from the task, restated before the counts):**

> **routes/fills ~0** → close B as **SIGNAL_ONLY** (confirm B4);
> **routes/fills > 0** → document, do **not** loosen gates, **Architect re-open**.

**Measured B-only 6m:** **3 routes, 1 placement, 1 fill** (all one plan; ONE-STORY
leaves one). The routes/fills are **not ~0**. The rule's second branch therefore
applies:

> **VERDICT — `ARCHITECT_REOPEN`.**
> B is **not signal-only by construction**. Over the frozen 6-month window, when B
> owns the menu episode it completes, passes C3, routes, survives ONE-STORY,
> places and fills: **3 routes → 2 ONE-STORY drops → 1 placement → 1 fill**. The
> mixed book remains B-signal-only because F (and the one-shot consumption it
> causes) owns the only C3-valid POI class: the recorded 3m mixed audit is
> 5 completions / 5 C3 rejects / 0 routes, and the 3m B-only parity adds exactly
> the F-won episodes (11 / 10 / 1 route / 1 fill).

**What this does and does not mean.**

* It **does not** mean C3 should be loosened, the fib band retuned, B injected onto
  mid tiers, ONE-STORY softened, or B5 implemented. No gate was loosened and no
  code was changed.
* It **does** mean B4's claim "signal-only by construction" must be corrected to
  "signal-only **in the mixed product book** by F/one-shot competition". That is a
  documentary correction, not a code change.
* It **does** surface a product question the Architect must rule on: the only
  C3-valid B zone in the 6m window is a zone F trades in the mixed book. The
  options are (a) keep B4 with the corrected wording (no code), (b) rule on
  B/F allocation for a POI both can trade, or (c) commission B5 as a new
  zone-owned definition. Engineering recommends **(a) plus a dated allocation
  ruling**; it does **not** recommend (c) in this cycle, and it does **not**
  recommend any gate change.

**Scorecard:** `B → ROUTED_WITH_FILLS` **for B-owned menu episodes** (3 routes,
1 placement, 1 fill over 6m). `B → SIGNAL_ONLY` **in the mixed product book** (3m
measured: 5 completions, 5 C3 rejects, 0 routes). `LIVE_VALIDATION` is **not**
claimed: that needs the mixed book plus live-path behaviour, and no 6m mixed run
exists.

**What would change this verdict:** a 6m *mixed-book* run showing B still at 0
routes/fills (it would confirm the mixed-book signal-only claim and make the B4
wording sufficient), or an Architect allocation ruling that gives B a share of the
F-owned zone. Neither is a compute question alone — the B-only scan already shows
the geometry can pass C3.

**Frozen in this task:** C3 `in_between`, `FIB_MIN/MAX`, the tier table (B stays
DAY-only), ONE-STORY, §2 sessions, risk sizing, the F path and `locked_constants`.
`LOGIC_CHANGED: NO`, `CODE_CHANGED: NO` (no `04_SRC` edit; the only new files are
the harness and the two research documents).

---

## 9. Governance

- Deliverables: this report + `06_RESEARCH/BRANCH_B_STORY_CARD.md`; harness
  `06_RESEARCH/scripts/branch_b_closeout_6m.py`; artifacts gitignored.
- `SESSION_HANDOFF.md`, `POST_V1_ACTIVE_TODO.md`, `CHANGELOG.md` updated.
- **NEXT = Architect rule on the B re-open** (B4 wording vs B/F allocation) →
  then the C residual close-out. No implementation is authorised by this report;
  B5 is not commissioned.
