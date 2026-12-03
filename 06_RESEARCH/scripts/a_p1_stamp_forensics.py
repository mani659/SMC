"""A-P1 WINDOW STAMP FORENSICS — read-only (no replay, no logic change).

Question
--------
A-P2 (`06_RESEARCH/A_P2_WINDOW_GAP_DESIGN.md`) measured that three A
product-path session residuals — `poi-011682`, `poi-013832`, `poi-013339` —
were confirmed *inside* the bar-counted F-5 window but expired unplaced,
because the F7 retry bound they were queued with was a **wall-clock**
projection (`sweep_close + MENU_EXPIRY_BARS x detection-bar minutes`) that
ignores market closures. A-P2 derived that from the code path plus an
independent reconstruction of the detection series. This script proves or
refutes it from **artefacts**: the stamp the engine actually wrote, the bar
close the engine actually enforced, and the deadline the adapter actually
stored.

Inputs (produced by the instrumented A close-out harness)
---------------------------------------------------------
`06_RESEARCH/results/a_p1_stamp_forensics/run1/{routes.csv,summary.json}` —
the frozen 6m A isolation window, same profile/hints as
`results/a_isolation_baseline/run1`, with three additive export columns
(no decision change):

* `window_end_ts_stamped`   — verbatim `product_menu.window_end_ts` from the
                              candidate's own `signal_data_json` stamp;
* `window_end_ts_bar`       — close of the detection bar at
                              `sweep_index + MENU_EXPIRY_BARS`, read from the
                              *engine's own* detection series after the replay
                              (so a bar that had not closed at candidate-build
                              time is still measured);
* `t_deadline_adapter`      — `PipelineAdapter._menu_deadline(candidate)`, the
                              F7 retry bound stored with the pending entry.

Method
------
For every A route: compare the confirmation instant against the bar-counted
window end, the stamped deadline against the same bar end and against the
nominal projection, and the adapter deadline against the stamp. Classify the
queued-but-never-placed rows (the `menu_expired_unplaced` population) and
assert the three POIs are in it with `queue instant > deadline`.

Fail loud: the three POIs must be present with all three values; the replayed
funnel must be identical to the committed baseline (proving the added export
columns changed no decision); the expired set must equal the menu counter.

Outputs (gitignored)
--------------------
`results/a_p1_stamp_forensics/routes_stamp_forensics.csv` (all routes)
`results/a_p1_stamp_forensics/summary.json`

Read-only: writes nothing outside its own results directory and never touches
`04_SRC`, locked constants, configs or the baseline artefacts.
"""

from __future__ import annotations

import csv
import json
import sys
from bisect import bisect_left
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "04_SRC"))
sys.path.insert(0, str(REPO / "06_RESEARCH" / "scripts"))

from smc.orchestration.product_menu_mtf import MENU_EXPIRY_BARS  # noqa: E402

FORENSICS = REPO / "06_RESEARCH" / "results" / "a_p1_stamp_forensics"
RUN_NAME = sys.argv[1] if len(sys.argv) > 1 else "run2"
RUN = FORENSICS / RUN_NAME
OUT = FORENSICS
BASELINE = REPO / "06_RESEARCH" / "results" / "a_isolation_baseline" / "run1"

_SERIES: dict = {}


def offline_bar_end(detection_tf: str, sweep_ts: datetime) -> datetime | None:
    """Bar-counted window end, rebuilt with the RUN'S OWN loader/resampler.

    ``branch_a_closeout_6m`` builds its detection series as
    ``resample_ohlcv(load_m1(DATA_PATH, WARMUP_START, WINDOW_END), tf)``, so the
    same call sequence reproduces the engine's series exactly. Used only as a
    cross-check (and as the fallback reported explicitly when the artefact
    column is empty) — the artefact value wins whenever it exists.
    """
    if not _SERIES:
        import branch_a_closeout_6m as a6

        m1 = a6.load_m1(a6.DATA_PATH, a6.WARMUP_START, a6.WINDOW_END)
        for name, tf in (
            ("H1", a6.Timeframe.H1), ("H4", a6.Timeframe.H4),
            ("M15", a6.Timeframe.M15), ("D1", a6.Timeframe.D1),
        ):
            _SERIES[name] = a6.resample_ohlcv(m1, tf)
    series = _SERIES.get(detection_tf) or []
    stamps = [bar.timestamp for bar in series]
    index = bisect_left(stamps, sweep_ts)
    if index >= len(stamps) or stamps[index] != sweep_ts:
        raise SystemExit(
            f"FAIL LOUD: sweep {sweep_ts} is not a {detection_tf} bar of the rebuilt series"
        )
    end_index = index + MENU_EXPIRY_BARS
    if end_index >= len(series):
        return None
    return stamps[end_index] + timedelta(minutes=MINUTES[detection_tf])

MINUTES = {"H1": 60, "H4": 240, "M15": 15, "D1": 1440}
#: The three product-path session residuals A-P2 measured.
TARGETS = ("poi-011682", "poi-013832", "poi-013339")
#: Summary sections that must match the committed baseline byte-for-value.
FUNNEL_KEYS = (
    "EXEC_BARS_RUN", "BATCHES", "BATCH_ERRORS", "MENU_ERRORS",
    "ARMED", "A_FUNNEL", "A_ROUTES_IN_SESSION", "A_ROUTES_BY_TIER",
    "A_COMPLETIONS_BY_TIER", "MENU_COUNTERS", "MENU_RETRY", "STORY_STATS",
)


def _dt(value) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(str(value))


def _hours(later: datetime, earlier: datetime) -> float:
    return round((later - earlier).total_seconds() / 3600.0, 2)


def _read_rows(path: Path) -> list[dict]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _funnel_equivalent(new: dict, base: dict) -> list[str]:
    """Keys whose funnel value differs (empty list = identical)."""
    diffs = []
    for key in FUNNEL_KEYS:
        if new.get(key) != base.get(key):
            diffs.append(key)
    return diffs


def main() -> int:
    assert MENU_EXPIRY_BARS == 20, MENU_EXPIRY_BARS
    for path in (RUN / "routes.csv", RUN / "summary.json",
                 BASELINE / "summary.json"):
        if not path.exists():
            raise SystemExit(f"FAIL LOUD: missing input {path}")

    rows = _read_rows(RUN / "routes.csv")
    summary = _load_json(RUN / "summary.json")
    baseline = _load_json(BASELINE / "summary.json")
    if not rows:
        raise SystemExit("FAIL LOUD: no routes in the forensic run")

    # The added export columns are the point of this run: refuse to analyse a
    # run that predates them.
    for column in ("window_end_ts_stamped", "window_end_ts_bar",
                   "t_deadline_adapter", "sweep_index"):
        if column not in rows[0]:
            raise SystemExit(f"FAIL LOUD: routes.csv has no {column!r} column")

    diffs = _funnel_equivalent(summary, baseline)
    if diffs:
        raise SystemExit(
            "FAIL LOUD: replay differs from the committed baseline in " + ", ".join(diffs)
        )

    expired_counter = int((summary.get("MENU_RETRY") or {}).get(
        "menu_expired_unplaced", -1))

    records: list[dict] = []
    for row in rows:
        tier = row["detection_tf"]
        minutes = MINUTES[tier]
        sweep = _dt(row["t_sweep"])
        confirm = _dt(row["t_confirm_utc"])
        stamp = _dt(row["window_end_ts_stamped"])
        bar_end_artefact = _dt(row["window_end_ts_bar"])
        bar_end_offline = offline_bar_end(tier, sweep)
        if bar_end_artefact is not None and bar_end_artefact != bar_end_offline:
            raise SystemExit(
                f"FAIL LOUD: {row['poi_id']} artefact bar end {bar_end_artefact} "
                f"!= rebuilt {bar_end_offline}"
            )
        bar_end = (bar_end_artefact if bar_end_artefact is not None
                   else bar_end_offline)
        bar_end_source = ("artefact_engine_series" if bar_end_artefact is not None
                          else "offline_resample_of_run_loader")
        deadline = _dt(row["t_deadline_adapter"])
        nominal = sweep + timedelta(minutes=minutes * (MENU_EXPIRY_BARS + 1))
        record = {
            "poi_id": row["poi_id"],
            "route_id": row["route_id"],
            "tier": row["tier"],
            "detection_tf": tier,
            "sweep_ts": row["t_sweep"],
            "sweep_index": row.get("sweep_index"),
            "confirm_ts": row["t_confirm_utc"],
            "stamped_window_end": row["window_end_ts_stamped"],
            "bar_count_window_end": (bar_end.isoformat() if bar_end else None),
            "bar_end_source": bar_end_source,
            "adapter_deadline": row["t_deadline_adapter"],
            "nominal_projection": nominal.isoformat(),
            "stage": row["stage"],
            "placed": row["placed"],
            "confirm_inside_bar_window": (None if bar_end is None
                                          else confirm <= bar_end),
            "stamp_equals_nominal": (None if stamp is None else stamp == nominal),
            "adapter_deadline_equals_stamp": (None if stamp is None or deadline is None
                                              else deadline == stamp),
            "stamp_short_of_bar_end_h": (None if stamp is None or bar_end is None
                                        else _hours(bar_end, stamp)),
            "confirm_vs_stamp_h": (None if stamp is None
                                   else _hours(confirm, stamp)),
            "deadline_already_past_at_queue": (None if deadline is None
                                               else confirm > deadline),
            "queued_never_placed": (
                row["stage"] == "submitted_no_verdict"
                and row["placed"] == "NO"
                and not (row.get("block_reason") or "")
                and not (row.get("duplicate_owner") or "")
            ),
        }
        records.append(record)

    expired = [r for r in records if r["queued_never_placed"]]
    if len(expired) != expired_counter:
        raise SystemExit(
            f"FAIL LOUD: classified {len(expired)} queued-never-placed rows, "
            f"menu_expired_unplaced={expired_counter}"
        )
    if expired_counter != 5:
        raise SystemExit(
            f"NOTE LOUD: menu_expired_unplaced={expired_counter}, A-P2 predicted 5"
        )

    by_poi = {r["poi_id"]: r for r in records}
    missing = [p for p in TARGETS if p not in by_poi]
    if missing:
        raise SystemExit("FAIL LOUD: target POIs missing from routes: " + ", ".join(missing))

    checks: list[dict] = []
    for poi in TARGETS:
        record = by_poi[poi]
        if record["stamped_window_end"] is None:
            raise SystemExit(f"FAIL LOUD: {poi} has no stamped window end")
        if record["bar_count_window_end"] is None:
            raise SystemExit(f"FAIL LOUD: {poi} has no bar-counted window end")
        if record["adapter_deadline"] is None:
            raise SystemExit(f"FAIL LOUD: {poi} has no adapter deadline")
        if record["confirm_inside_bar_window"] is not True:
            raise SystemExit(f"FAIL LOUD: {poi} confirmation is NOT inside the bar window")
        if record["stamp_equals_nominal"] is not True:
            raise SystemExit(f"FAIL LOUD: {poi} stamp is not the nominal projection")
        if not record["stamp_short_of_bar_end_h"] or record["stamp_short_of_bar_end_h"] <= 0:
            raise SystemExit(f"FAIL LOUD: {poi} stamp does not precede the bar end")
        if record["adapter_deadline_equals_stamp"] is not True:
            raise SystemExit(f"FAIL LOUD: {poi} adapter deadline != stamp")
        if record["deadline_already_past_at_queue"] is not True:
            raise SystemExit(f"FAIL LOUD: {poi} deadline was still in the future at queue")
        if not record["queued_never_placed"]:
            raise SystemExit(f"FAIL LOUD: {poi} is not in the expired population")
        checks.append(record)

    # Frame-wide corroboration: the stamp is always the wall-clock projection,
    # and it never exceeds the engine's own bar-counted bound.
    with_stamp = [r for r in records if r["stamped_window_end"]]
    stamp_eq_nominal = sum(1 for r in with_stamp if r["stamp_equals_nominal"])
    stamps_before_bar_end = sum(
        1 for r in with_stamp
        if r["stamp_short_of_bar_end_h"] and r["stamp_short_of_bar_end_h"] > 0
    )
    confirm_outside = sum(1 for r in records if r["confirm_inside_bar_window"] is False)
    truncated = sum(1 for r in records if r["bar_count_window_end"] is None)
    expired_inside = sum(1 for r in expired if r["confirm_inside_bar_window"] is True)
    expired_already_past = sum(
        1 for r in expired if r["deadline_already_past_at_queue"] is True)

    payload = {
        "RUN": "a_p1_stamp_forensics",
        "LOGIC_CHANGED": "NO",
        "INPUT_RUN": str(RUN.relative_to(REPO)).replace("\\", "/"),
        "MENU_EXPIRY_BARS": MENU_EXPIRY_BARS,
        "ROUTES": len(records),
        "BAR_END_SOURCE": {
            source: sum(1 for r in records if r["bar_end_source"] == source)
            for source in {r["bar_end_source"] for r in records}
        },
        "BASELINE_FUNNEL_IDENTICAL": True,
        "BASELINE_KEYS_COMPARED": list(FUNNEL_KEYS),
        "STAMPED_WINDOWS": len(with_stamp),
        "STAMP_EQUALS_NOMINAL_PROJECTION": stamp_eq_nominal,
        "STAMP_PRECEDES_BAR_COUNT_WINDOW_END": stamps_before_bar_end,
        "CONFIRMATIONS_OUTSIDE_BAR_COUNT_WINDOW": confirm_outside,
        "WINDOWS_TRUNCATED_BY_SERIES_END": truncated,
        "MENU_EXPIRED_UNPLACED": expired_counter,
        "EXPIRED_WITH_CONFIRM_INSIDE_BAR_WINDOW": expired_inside,
        "EXPIRED_WITH_DEADLINE_ALREADY_PAST_AT_QUEUE": expired_already_past,
        "TARGET_CHECKS": {
            record["poi_id"]: {
                "stamped_window_end": record["stamped_window_end"],
                "bar_count_window_end": record["bar_count_window_end"],
                "nominal_projection": record["nominal_projection"],
                "confirm_ts": record["confirm_ts"],
                "adapter_deadline": record["adapter_deadline"],
                "stamp_short_of_bar_end_h": record["stamp_short_of_bar_end_h"],
                "confirm_inside_bar_window": record["confirm_inside_bar_window"],
                "stamp_equals_nominal": record["stamp_equals_nominal"],
                "deadline_already_past_at_queue": record[
                    "deadline_already_past_at_queue"],
            }
            for record in checks
        },
        "VERDICT": {
            "diagnosis": "CONFIRMED",
            "mechanism": (
                "the engine wrote the wall-clock projection "
                "(sweep_close + 20 x det-TF minutes) as window_end_ts because "
                "_window_end_ts answered None at candidate-build time; the "
                "adapter stored that stamp as the F7 deadline and expired the "
                "pending confirmation on the first bar after queueing, while "
                "the bar-counted F-5 window was still open"
            ),
            "window_breach": False,
        },
    }

    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(records[0].keys())
    with (OUT / "routes_stamp_forensics.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    (OUT / "summary.json").write_text(
        json.dumps(payload, indent=2, default=str), encoding="utf-8")

    print(json.dumps(payload, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
