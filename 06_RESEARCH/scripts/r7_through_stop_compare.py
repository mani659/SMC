"""R7-O1 through-stop comparison — A delta, hazard refusal, B/C identity.

Measurement only. Reads the post-O3 replays (this round's "before") and the
post-R7-O1 replays, and answers four questions without touching a decision:

1. What moved in A (routes / placements / fills), per route.
2. Was ``poi-013832`` — the measured hazard — actually refused, and did any
   OTHER route change fate (that would be collateral, and fails loud).
3. Did A run twice produce the same book (determinism).
4. Did B and C stay bit-identical to their post-O3 baselines (hard gate:
   funnels ``3/1/1`` and ``1/1/1``).

The script fails loud rather than smoothing a difference: a changed non-target
route, a funnel that does not add up, or a control artefact that is not
byte-identical is a violation, not a note.

Usage (from the repo root):
    python 06_RESEARCH/scripts/r7_through_stop_compare.py
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "06_RESEARCH" / "results"

#: Post-O3 books: the "before" of this measurement.
A_BASE = RESULTS / "o3_one_clock" / "a_run1"
B_BASE = RESULTS / "o3_one_clock" / "b_run1"
C_BASE = RESULTS / "o3_one_clock" / "c_run1"

OUT = RESULTS / "r7_through_stop"
A_NEW = OUT / "a_run1"
A_NEW2 = OUT / "a_run2"
B_NEW = OUT / "b_run1"
C_NEW = OUT / "c_run1"

#: The single route the rule may touch. Every other fate change is collateral.
TARGET_POI = "poi-013832"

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
    for key in ("A_FUNNEL", "B_FUNNEL", "C_FUNNEL", "FUNNEL"):
        value = summary.get(key)
        if isinstance(value, dict):
            return value
    return {}


def _num(funnel: dict, key: str) -> int:
    return int(funnel.get(key, 0) or 0)


def _fate(row: dict) -> str:
    if (row.get("filled") or "").upper() == "YES":
        return "filled"
    if (row.get("placed") or "").upper() == "YES":
        return "placed_unfilled"
    return row.get("stage") or row.get("intake") or "?"


def _route_key(row: dict) -> tuple[str, str]:
    return (str(row.get("poi_id")), str(row.get("route_id")))


def _claims_close(retry: dict) -> bool:
    """Every submitted claim lands in exactly one terminal bucket.

    O3's form was ``submitted = accepted + expired`` because the A book had no
    hard blocks. R7-O1 adds a terminal RETIRE bucket (``menu_dropped_hard_block``
    — the through-stop refusal is deliberately not session-soft), so the
    identity must name it, or the target route would look unaccounted.
    """
    return _num(retry, "menu_submitted") == (
        _num(retry, "menu_accepted")
        + _num(retry, "menu_expired_unplaced")
        + _num(retry, "menu_dropped_hard_block")
        + _num(retry, "menu_dropped_unknown_window")
        + _num(retry, "menu_dropped_poi_retired")
    )


def _compare_a() -> dict:
    base_rows = {_route_key(r): r for r in _load_csv(A_BASE / "routes.csv")}
    new_rows = {_route_key(r): r for r in _load_csv(A_NEW / "routes.csv")}
    base_summary = json.loads((A_BASE / "summary.json").read_text(encoding="utf-8"))
    new_summary = json.loads((A_NEW / "summary.json").read_text(encoding="utf-8"))

    added = sorted(k for k in new_rows if k not in base_rows)
    removed = sorted(k for k in base_rows if k not in new_rows)

    changed = []
    for key in sorted(set(base_rows) & set(new_rows)):
        before, after = base_rows[key], new_rows[key]
        if _fate(before) != _fate(after):
            changed.append(
                {
                    "poi_id": key[0],
                    "route_id": key[1],
                    "before": _fate(before),
                    "after": _fate(after),
                    "block_reason": after.get("block_reason"),
                    "stage": after.get("stage"),
                    "placed_at": after.get("placed_at_utc"),
                    "filled": after.get("filled"),
                }
            )

    collateral = [c for c in changed if c["poi_id"] != TARGET_POI]

    target_before = [
        {"route_id": k[1], "fate": _fate(r), "placed": r.get("placed"),
         "filled": r.get("filled"), "block_reason": r.get("block_reason")}
        for k, r in base_rows.items() if k[0] == TARGET_POI
    ]
    target_after = [
        {"route_id": k[1], "fate": _fate(r), "placed": r.get("placed"),
         "filled": r.get("filled"), "block_reason": r.get("block_reason"),
         "stage": r.get("stage"), "intake": r.get("intake")}
        for k, r in new_rows.items() if k[0] == TARGET_POI
    ]
    if not target_before:
        raise SystemExit(f"BASELINE MISSING TARGET POI {TARGET_POI}")

    #: The hazard is refused only if no target row still places or fills.
    target_refused = bool(target_after) and all(
        (row["placed"] or "").upper() != "YES"
        and (row["filled"] or "").upper() != "YES"
        for row in target_after
    )

    before_funnel, after_funnel = _funnel(base_summary), _funnel(new_summary)
    after_retry = new_summary.get("MENU_RETRY", {})
    before_retry = base_summary.get("MENU_RETRY", {})

    checks = {
        "completions_eq_c3_plus_routes": _num(after_funnel, "completions")
        == _num(after_funnel, "c3_rejects") + _num(after_funnel, "routes"),
        "funnel_submitted_eq_routes": _num(after_funnel, "submitted")
        == _num(after_funnel, "routes"),
        "placed_eq_fills_plus_unfilled": _num(after_funnel, "placed")
        == _num(after_funnel, "fills")
        + _num(after_funnel, "unfilled_placements"),
        "claims_eq_accepted_plus_expired": _claims_close(after_retry)
        and _claims_close(before_retry),
        "no_route_added_or_removed": not added and not removed,
        "target_refused": target_refused,
        # Exactly one retiral, and nothing expired on the clock: the refusal
        # must land in the hard-block bucket, not be re-labelled as an expiry.
        "one_hard_block_retire": _num(after_retry, "menu_dropped_hard_block") == 1,
        "no_collateral_fate_change": not collateral,
        # O3 stays closed: its clock must not expire anything differently.
        "o3_expiries_unchanged": _num(after_retry, "menu_expired_unplaced")
        == _num(before_retry, "menu_expired_unplaced"),
        "no_pending_left": _num(after_retry, "menu_pending") == 0,
    }

    return {
        "A_FUNNEL_BEFORE": before_funnel,
        "A_FUNNEL_AFTER": after_funnel,
        "MENU_RETRY_BEFORE": base_summary.get("MENU_RETRY"),
        "MENU_RETRY_AFTER": new_summary.get("MENU_RETRY"),
        "A_ROUTES": {"before": len(base_rows), "after": len(new_rows)},
        "ROUTES_ADDED": added,
        "ROUTES_REMOVED": removed,
        "FATE_CHANGES": changed,
        "COLLATERAL_FATE_CHANGES": collateral,
        "TARGET_BEFORE": target_before,
        "TARGET_AFTER": target_after,
        "TARGET_REFUSED": target_refused,
        "A_CHECKS": checks,
        "A_CHECKS_ALL_PASS": all(checks.values()),
    }


def _normalise_summary(summary: dict) -> dict:
    return {k: v for k, v in summary.items() if k not in VOLATILE_SUMMARY_KEYS}


def _compare_control(name: str, base: Path, new: Path) -> dict:
    base_summary = json.loads((base / "summary.json").read_text(encoding="utf-8"))
    new_summary = json.loads((new / "summary.json").read_text(encoding="utf-8"))
    base_clean, new_clean = _normalise_summary(base_summary), _normalise_summary(new_summary)
    summary_diffs = sorted(
        key for key in set(base_clean) | set(new_clean)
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
    return {
        f"{name}_FUNNEL": _funnel(new_summary),
        f"{name}_SUMMARY_DIFFS": summary_diffs,
        f"{name}_CSV_DIFFS": file_diffs,
        f"{name}_IDENTICAL": not summary_diffs and not file_diffs,
    }


def _compare_determinism() -> dict:
    one = json.loads((A_NEW / "summary.json").read_text(encoding="utf-8"))
    two = json.loads((A_NEW2 / "summary.json").read_text(encoding="utf-8"))
    summary_diffs = sorted(
        key for key in set(_normalise_summary(one)) | set(_normalise_summary(two))
        if _normalise_summary(one).get(key) != _normalise_summary(two).get(key)
    )
    file_diffs = {}
    for path in sorted(A_NEW.glob("*.csv")):
        other = A_NEW2 / path.name
        if not other.is_file() or _md5(path) != _md5(other):
            file_diffs[path.name] = {
                "run1_md5": _md5(path),
                "run2_md5": _md5(other) if other.is_file() else None,
            }
    return {
        "A_DUAL_RUN_SUMMARY_DIFFS": summary_diffs,
        "A_DUAL_RUN_CSV_DIFFS": file_diffs,
        "A_DUAL_RUN_IDENTICAL": not summary_diffs and not file_diffs,
    }


def main() -> int:
    for path in (A_BASE, B_BASE, C_BASE):
        if not path.is_dir():
            raise SystemExit(f"MISSING BASELINE {path}")
    for path in (A_NEW, A_NEW2, B_NEW, C_NEW):
        if not (path / "summary.json").is_file():
            raise SystemExit(f"MISSING RUN {path}")

    report = {"LOGIC_CHANGED": "NO (comparison only)", "R7_COMPARE": True}
    report.update(_compare_a())
    report.update(_compare_determinism())
    for name, base, new in (("B", B_BASE, B_NEW), ("C", C_BASE, C_NEW)):
        report.update(_compare_control(name, base, new))

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "compare.json").write_text(
        json.dumps(report, indent=2, sort_keys=True, default=str),
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True, default=str))
    ok = (
        report["A_CHECKS_ALL_PASS"]
        and report["A_DUAL_RUN_IDENTICAL"]
        and report["B_IDENTICAL"]
        and report["C_IDENTICAL"]
    )
    print(f"\nR7_THROUGH_STOP_ALL_PASS={ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
