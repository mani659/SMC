#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E1 dual-run determinism check (design M1).

Compares two ``e1_parallel_book`` runs (``run1`` / ``run2``) on the frozen W1
window and fails loud on ANY difference in the funnel, the anchor verdicts or
the artefact bytes.

    E1_RUN=run1 python 06_RESEARCH/scripts/e1_parallel_book.py
    E1_RUN=run2 python 06_RESEARCH/scripts/e1_parallel_book.py
    python 06_RESEARCH/scripts/e1_compare_runs.py [run1] [run2]

Exit code 0 = deterministic (identical funnel + identical artifact sha256).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "06_RESEARCH" / "results" / "e1_parallel_book"

COMPARE_KEYS = (
    "FUNNEL",
    "FUNNEL_COUNTS",
    "FIRST_ZERO_GATE",
    "PRE_ANCHOR_COMPLETIONS",
    "EXEC_BARS_RUN",
    "BATCHES",
    "BATCH_ERRORS",
    "MENU_ERRORS",
    "ARMED_POIS",
    "EPISODES",
    "E_EVALUATIONS",
    "E_C3_REJECTS",
    "M7",
    "E_TIER_TABLE",
)


def _load(tag: str) -> dict:
    path = BASE / tag / "summary.json"
    if not path.exists():
        raise SystemExit(f"MISSING_RUN: {path}")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def main(argv: list[str]) -> int:
    left_tag = argv[1] if len(argv) > 1 else os.environ.get("E1_RUN_A", "run1")
    right_tag = argv[2] if len(argv) > 2 else os.environ.get("E1_RUN_B", "run2")
    left = _load(left_tag)
    right = _load(right_tag)

    differences: list[str] = []
    for key in COMPARE_KEYS:
        if left.get(key) != right.get(key):
            differences.append(
                f"{key}: {left.get(key)!r} != {right.get(key)!r}"
            )

    left_sha = left.get("ARTIFACT_SHA256") or {}
    right_sha = right.get("ARTIFACT_SHA256") or {}
    if left_sha != right_sha:
        for name in sorted(set(left_sha) | set(right_sha)):
            if left_sha.get(name) != right_sha.get(name):
                differences.append(
                    f"sha256 {name}: {left_sha.get(name)} != {right_sha.get(name)}"
                )

    payload = {
        "RUN_A": left_tag,
        "RUN_B": right_tag,
        "FUNNEL_A": left.get("FUNNEL"),
        "FUNNEL_B": right.get("FUNNEL"),
        "FIRST_ZERO_GATE": left.get("FIRST_ZERO_GATE"),
        "PRE_ANCHOR_COMPLETIONS": left.get("PRE_ANCHOR_COMPLETIONS"),
        "ARTIFACTS_COMPARED": sorted(left_sha),
        "DETERMINISTIC": not differences,
        "DIFFERENCES": differences,
    }
    print(json.dumps(payload, indent=2))

    report = BASE / "DUAL_RUN_COMPARISON.json"
    report.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0 if not differences else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
