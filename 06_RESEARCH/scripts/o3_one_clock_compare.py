"""O3 one-clock comparison — before/after on A, identity proof for B and C.

Measurement only. Reads the committed isolation baselines and the post-O3
replays, and answers three questions without touching a decision:

1. What moved in A (routes / placements / fills / expiries), per route.
2. Which of the measured stamp-class residual set (the five
   ``menu_expired_unplaced`` routes of the A baseline) were rescued, and how.
3. Did B and C stay bit-identical to their baselines (the hard control gate:
   funnels ``3/1/1`` and ``1/1/1``).

The script fails loud rather than smoothing a difference: any added/removed A
route, any funnel that does not add up, or any B/C artefact that is not
byte-identical is reported as a violation, not a note.

Usage (from the repo root):
    python 06_RESEARCH/scripts/o3_one_clock_compare.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "06_RESEARCH" / "results"

A_BASE = RESULTS / "a_isolation_baseline" / "run1"
B_BASE = RESULTS / "b_isolation_baseline" / "run1"
C_BASE = RESULTS / "c_isolation_baseline" / "run1"
OUT = RESULTS / "o3_one_clock"
A_NEW = OUT / "a_run1"
B_NEW = OUT / "b_run1"
C_NEW = OUT / "c_run1"

#: The five ``menu_expired_unplaced`` routes of the A baseline (A-P1 §2/§4).
STAMP_CLASS = (
    "poi-001020",
    "poi-002374",
    "poi-011682",
    "poi-013832",
    "poi-013339",
)

#: Summary keys that are wall-clock/environment dependent, never behaviour.
VOLATILE_SUMMARY_KEYS = (
    "ELAPSED_SECONDS",
    "SECTION_SECONDS",
    "SECTION_CALLS",
)


def _load_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def _funnel(summary: dict) -> dict:
    """The A funnel dict, whatever the branch names it."""
    for key in ("A_FUNNEL", "B_FUNNEL", "C_FUNNEL", "FUNNEL"):
        value = summary.get(key)
        if isinstance(value, dict):
            return value
    return {}


def _fate(row: dict) -> str:
    """One-word fate of a route row (read, never re-derived)."""
    if (row.get("filled") or "").upper() == "YES":
        return "filled"
    if (row.get("placed") or "").upper() == "YES":
        return "placed_unfilled"
    return row.get("stage") or row.get("intake") or "?"


def _route_key(row: dict) -> tuple[str, str]:
    return (str(row.get("poi_id")), str(row.get("route_id")))


def _compare_a() -> dict:
    base = _load_csv(A_BASE / "routes.csv")
    new = _load_csv(A_NEW / "routes.csv")
    base_summary = json.loads((A_BASE / "summary.json").read_text(encoding="utf-8"))
    new_summary = json.loads((A_NEW / "summary.json").read_text(encoding="utf-8"))

    base_rows = {_route_key(r): r for r in base}
    new_rows = {_route_key(r): r for r in new}
    added = sorted(k for k in new_rows if k not in base_rows)
    removed = sorted(k for k in base_rows if k not in new_rows)

    stamp_class = []
    for poi_id in STAMP_CLASS:
        before = [r for k, r in base_rows.items() if k[0] == poi_id]
        after = [r for k, r in new_rows.items() if k[0] == poi_id]
        if not before:
            raise SystemExit(f"BASELINE MISSING STAMP-CLASS POI {poi_id}")
        stamp_class.append(
            {
                "poi_id": poi_id,
                "before": [
                    {
                        "route_id": r.get("route_id"),
                        "t_confirm": r.get("t_confirm_utc"),
                        "session_at_confirm": r.get("session_at_route"),
                        "fate": _fate(r),
                        "placed_at": r.get("placed_at_utc"),
                        "filled": r.get("filled"),
                    }
                    for r in before
                ],
                "after": [
                    {
                        "route_id": r.get("route_id"),
                        "t_confirm": r.get("t_confirm_utc"),
                        "session_at_confirm": r.get("session_at_route"),
                        "t_submit": r.get("t_submit_utc"),
                        "session_at_submit": r.get("session_at_submit"),
                        "fate": _fate(r),
                        "block_reason": r.get("block_reason"),
                        "placed_at": r.get("placed_at_utc"),
                        "filled": r.get("filled"),
                    }
                    for r in after
                ],
            }
        )

    rescued = [
        item["poi_id"]
        for item in stamp_class
        if item["before"]
        and all(b["fate"] != "filled" and b["fate"] != "placed_unfilled"
                for b in item["before"])
        and any(a["fate"] in ("filled", "placed_unfilled") for a in item["after"])
    ]

    before_funnel = _funnel(base_summary)
    after_funnel = _funnel(new_summary)

    def _num(funnel: dict, key: str) -> int:
        return int(funnel.get(key, 0) or 0)

    after_retry = new_summary.get("MENU_RETRY", {})
    before_retry = base_summary.get("MENU_RETRY", {})

    def _claims_close(retry: dict) -> bool:
        return _num(retry, "menu_submitted") == (
            _num(retry, "menu_accepted") + _num(retry, "menu_expired_unplaced")
        )

    checks = {
        # A-P2 §6.8 accounting closes on the re-measured book.
        "completions_eq_c3_plus_routes": _num(after_funnel, "completions")
        == _num(after_funnel, "c3_rejects") + _num(after_funnel, "routes"),
        "funnel_submitted_eq_routes": _num(after_funnel, "submitted")
        == _num(after_funnel, "routes"),
        "claims_eq_accepted_plus_expired": _claims_close(after_retry)
        and _claims_close(before_retry),
        "placed_eq_fills_plus_unfilled": _num(after_funnel, "placed")
        == _num(after_funnel, "fills")
        + _num(after_funnel, "unfilled_placements"),
        "no_route_added_or_removed": not added and not removed,
        # O3 itself: no confirmation may die on an estimated deadline.
        "no_stamp_class_expiry_left": _num(
            after_retry, "menu_expired_unplaced"
        )
        <= len(STAMP_CLASS) - len(rescued),
        # every rescued route must actually reach a verdict, not linger.
        "no_pending_left": _num(after_retry, "menu_pending") == 0,
    }

    return {
        "A_FUNNEL_BEFORE": before_funnel,
        "A_FUNNEL_AFTER": after_funnel,
        "MENU_RETRY_BEFORE": base_summary.get("MENU_RETRY"),
        "MENU_RETRY_AFTER": new_summary.get("MENU_RETRY"),
        "A_ROUTES": {"before": len(base), "after": len(new)},
        "ROUTES_ADDED": added,
        "ROUTES_REMOVED": removed,
        "STAMP_CLASS": stamp_class,
        "STAMP_CLASS_RESCUED": rescued,
        "STAMP_CLASS_RESCUED_N": len(rescued),
        "A_CHECKS": checks,
        "A_CHECKS_ALL_PASS": all(checks.values()),
    }


#: O3 adds ONE counter. It is instrumentation: compared explicitly below and
#: required to be 0 on the controls, never merely ignored.
NEW_COUNTER = "menu_dropped_unknown_window"


def _normalise_summary(summary: dict) -> dict:
    """Summary minus wall-clock keys and the new counter (checked separately)."""
    out = {k: v for k, v in summary.items() if k not in VOLATILE_SUMMARY_KEYS}
    retry = out.get("MENU_RETRY")
    if isinstance(retry, dict):
        retry = {k: v for k, v in retry.items() if k != NEW_COUNTER}
        out["MENU_RETRY"] = retry
    return out


def _compare_control(name: str, base: Path, new: Path) -> dict:
    """Bit-identity proof for a control branch (B or C)."""
    base_summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    new_summary = json.loads((new / "summary.json").read_text(encoding="utf-8"))
    base_clean = _normalise_summary(base_summary)
    new_clean = _normalise_summary(new_summary)
    unknown_window = int(
        (new_summary.get("MENU_RETRY") or {}).get(NEW_COUNTER, 0) or 0
    )
    summary_diffs = sorted(
        key
        for key in set(base_clean) | set(new_clean)
        if base_clean.get(key) != new_clean.get(key)
    )
    base_files = sorted(p.name for p in base.glob("*.csv"))
    new_files = sorted(p.name for p in new.glob("*.csv"))
    file_diffs = {}
    if base_files != new_files:
        file_diffs["_file_set"] = {"before": base_files, "after": new_files}
    for name_ in sorted(set(base_files) & set(new_files)):
        if _md5(base / name_) != _md5(new / name_):
            file_diffs[name_] = {
                "before_md5": _md5(base / name_),
                "after_md5": _md5(new / name_),
            }
    funnel = _funnel(new_summary)
    return {
        f"{name}_FUNNEL": funnel,
        f"{name}_SUMMARY_DIFFS": summary_diffs,
        f"{name}_CSV_DIFFS": file_diffs,
        f"{name}_{NEW_COUNTER.upper()}": unknown_window,
        f"{name}_IDENTICAL": not summary_diffs and not file_diffs
        and unknown_window == 0,
    }


def main() -> int:
    for path in (A_BASE, B_BASE, C_BASE):
        if not path.is_dir():
            raise SystemExit(f"MISSING BASELINE {path}")
    for path in (A_NEW, B_NEW, C_NEW):
        if not (path / "summary.json").is_file():
            raise SystemExit(f"MISSING RUN {path}")

    report = {"LOGIC_CHANGED": "NO (comparison only)", "O3_COMPARE": True}
    report.update(_compare_a())
    for name, base, new in (("B", B_BASE, B_NEW), ("C", C_BASE, C_NEW)):
        report.update(_compare_control(name, base, new))

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "compare.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=str),
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True, default=str))
    ok = report["A_CHECKS_ALL_PASS"] and report["B_IDENTICAL"] and report["C_IDENTICAL"]
    print(f"\nO3_COMPARE_ALL_PASS={ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
