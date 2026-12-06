"""Tag-owned research books + the Hybrid (POI-first) completion audit.

RESEARCH ONLY. **Nothing here is imported by the product path** — not by
``live/``, ``paper/``, the backtest adapters, nor by the frozen tier table.
The module exists so an isolated book can be built the way the sub-bot
doctrine builds one: **instance-scoped tier injection**, never a global edit
(``06_RESEARCH/SUB_BOT_OPERATING_MODEL.md`` §2, §3;
``06_RESEARCH/E_HYBRID_DESIGN.md`` §5.2 option E1).

Two responsibilities:

1. ``tag_owned_tiers`` / ``e_research_tiers`` — narrow each frozen
   ``MenuTier.trigger_types`` to one tag, keeping the detection TF,
   confirmation TFs and ``MENU_EXPIRY_BARS`` byte-identical. A narrowed tier
   can only REMOVE competitors; the function refuses to add a trigger a tier
   did not already admit (that would be a tier-map change, banned).
2. ``HybridBookAudit`` — the machine-assertable anchor ledger for Hybrid E
   (E2-1 / H2): every completion records ``from_bar`` (the menu's sweep
   anchor), ``peak1_index``, ``peak2_index``, ``knowable_at`` and
   ``completion_index``. ``assert_no_pre_anchor`` fails loud, so "zero
   pre-anchor completions" is a checked invariant, not prose.

Funnel arithmetic (design M2) is also here so a report can print the
identities it used and a test can prove they close.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from smc.core.enums import TriggerType
from smc.orchestration.product_menu_mtf import (
    PRODUCT_MENU_TIERS,
    MenuTier,
)

__all__ = [
    "ANCHOR_COMPLETION_BEFORE_KNOWABLE",
    "ANCHOR_METADATA_MISSING",
    "ANCHOR_PEAK2_BEFORE_ANCHOR",
    "COMPLETION_SURPLUS",
    "E_BOOK_TRIGGER",
    "FUNNEL_IDENTITIES",
    "FUNNEL_STAGES",
    "FunnelArithmeticError",
    "HybridBookAudit",
    "HybridCompletion",
    "PreAnchorCompletion",
    "assert_funnel_closes",
    "e_research_tiers",
    "first_zero_stage",
    "product_default_unchanged",
    "tag_owned_tiers",
]

#: The one trigger a research E book may complete with.
E_BOOK_TRIGGER = TriggerType.E_RSI_DIVERGENCE

# --------------------------------------------------------------------------- #
# A. Tag-owned tier tables (instance injection, never a global edit)
# --------------------------------------------------------------------------- #
def tag_owned_tiers(
    trigger: TriggerType,
    base: tuple[MenuTier, ...] = PRODUCT_MENU_TIERS,
) -> tuple[MenuTier, ...]:
    """``base`` with every tier's ``trigger_types`` narrowed to ``trigger``.

    Only triggers a tier ALREADY admits survive, so the frozen admission map
    (E is DAY-only: ``E in _DAY_TRIGGERS``, ``E not in _TIER_ADF``) is
    preserved rather than bypassed. Detection TF, confirmation TFs and
    ``expiry_bars`` are copied verbatim — a research book changes *who
    competes*, never *what a completion means*.
    """
    narrowed: list[MenuTier] = []
    for tier in base:
        allowed = tuple(t for t in tier.trigger_types if t is trigger)
        narrowed.append(
            MenuTier(
                tier.name,
                tier.detection_tf,
                tier.confirmation_tfs,
                tier.expiry_bars,
                allowed,
            )
        )
    return tuple(narrowed)


def e_research_tiers(
    base: tuple[MenuTier, ...] = PRODUCT_MENU_TIERS,
) -> tuple[MenuTier, ...]:
    """The E-owned book's tier table (DAY → E only; mid tiers empty)."""
    return tag_owned_tiers(E_BOOK_TRIGGER, base)


def product_default_unchanged() -> bool:
    """True when the module-global product table still admits every trigger.

    A research book must not mutate ``PRODUCT_MENU_TIERS`` / ``_DAY_TRIGGERS``.
    This predicate is the cheap, runtime-visible proof (the harness asserts it
    after wiring the parallel book).
    """
    day = next(
        (t for t in PRODUCT_MENU_TIERS if t.detection_tf.name == "D1"), None
    )
    if day is None:
        return False
    return set(day.trigger_types) == set(TriggerType)


# --------------------------------------------------------------------------- #
# B. Hybrid anchor audit (E2-1 / H2): machine-assertable, fail-loud
# --------------------------------------------------------------------------- #
ANCHOR_PEAK2_BEFORE_ANCHOR = "peak2_before_anchor"
ANCHOR_COMPLETION_BEFORE_KNOWABLE = "completion_before_knowable_at"
ANCHOR_METADATA_MISSING = "anchor_metadata_missing"


class PreAnchorCompletion(RuntimeError):
    """A Hybrid completion attached before the episode anchor — a hard fail."""


@dataclass(frozen=True, slots=True)
class HybridCompletion:
    """One post-hoc record of an E completion's anchor arithmetic.

    ``from_bar`` is the menu's lower anchor for the confirmation TF (first
    bar closing at/after the sweep). ``knowable_at`` is the trigger's own
    stamp (``peak2 + N(confirmation TF)``, E1A / §24c).
    """

    poi_id: str | None
    from_bar: int | None
    peak1_index: int | None
    peak2_index: int | None
    knowable_at: int | None
    completion_index: int | None
    direction: str | None = None

    @property
    def anchor_breaches(self) -> tuple[str, ...]:
        """Named breaches in evaluation order (empty = post-anchor)."""
        breaches: list[str] = []
        if (
            self.from_bar is None
            or self.peak2_index is None
            or self.knowable_at is None
            or self.completion_index is None
        ):
            breaches.append(ANCHOR_METADATA_MISSING)
            return tuple(breaches)
        if self.peak2_index < self.from_bar:
            breaches.append(ANCHOR_PEAK2_BEFORE_ANCHOR)
        if self.completion_index < self.knowable_at:
            breaches.append(ANCHOR_COMPLETION_BEFORE_KNOWABLE)
        return tuple(breaches)

    @property
    def pre_anchor(self) -> bool:
        return bool(self.anchor_breaches)

    def as_row(self) -> dict:
        return {
            "poi_id": self.poi_id,
            "direction": self.direction,
            "from_bar": self.from_bar,
            "peak1_index": self.peak1_index,
            "peak2_index": self.peak2_index,
            "knowable_at": self.knowable_at,
            "completion_index": self.completion_index,
            "peak2_minus_from_bar": (
                self.peak2_index - self.from_bar
                if self.peak2_index is not None and self.from_bar is not None
                else None
            ),
            "completion_minus_knowable_at": (
                self.completion_index - self.knowable_at
                if self.completion_index is not None
                and self.knowable_at is not None
                else None
            ),
            "pre_anchor": "YES" if self.pre_anchor else "NO",
            "anchor_breaches": ";".join(self.anchor_breaches),
        }


@dataclass
class HybridBookAudit:
    """Collects Hybrid completions and asserts the anchor invariant."""

    completions: list[HybridCompletion] = field(default_factory=list)
    evaluations: int = 0

    def record(self, *, poi_id, from_bar, signal) -> HybridCompletion:
        """Record one trigger signal; returns its anchor verdict."""
        data = getattr(signal, "data", None) or {}
        direction = getattr(signal, "direction", None)
        record = HybridCompletion(
            poi_id=str(poi_id) if poi_id is not None else None,
            from_bar=from_bar if isinstance(from_bar, int) else None,
            peak1_index=data.get("peak1_index")
            if isinstance(data.get("peak1_index"), int)
            else None,
            peak2_index=data.get("peak2_index")
            if isinstance(data.get("peak2_index"), int)
            else None,
            knowable_at=data.get("knowable_at")
            if isinstance(data.get("knowable_at"), int)
            else None,
            completion_index=getattr(signal, "completion_index", None)
            if isinstance(getattr(signal, "completion_index", None), int)
            else None,
            direction=getattr(direction, "value", direction),
        )
        self.completions.append(record)
        return record

    def pre_anchor(self) -> list[HybridCompletion]:
        return [c for c in self.completions if c.pre_anchor]

    def assert_no_pre_anchor(self) -> None:
        """Fail loud on any completion attached before its episode anchor."""
        bad = self.pre_anchor()
        if bad:
            first = bad[0]
            raise PreAnchorCompletion(
                f"{len(bad)} pre-anchor completion(s); first: "
                f"poi={first.poi_id} from_bar={first.from_bar} "
                f"peak2={first.peak2_index} completion={first.completion_index} "
                f"knowable_at={first.knowable_at} "
                f"breaches={first.anchor_breaches}"
            )

    def rows(self) -> list[dict]:
        return [c.as_row() for c in self.completions]


# --------------------------------------------------------------------------- #
# C. Funnel vocabulary + arithmetic (design M2)
# --------------------------------------------------------------------------- #
#: Book-scoped funnel order used by every E1 report (never aggregated).
FUNNEL_STAGES = (
    "detections",
    "eligible",
    "completions",
    "routes",
    "places",
    "fills",
)

#: Completions that never became a route candidate because the episode had
#: already been consumed one-shot (a valid, recorded outcome).
COMPLETION_SURPLUS = "completion_surplus"

#: ``target == sum(parts)`` for every seam the report prints.
FUNNEL_IDENTITIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("completions", ("c3_rejects", "routes", COMPLETION_SURPLUS)),
    ("routes", ("one_story_drops", "not_submitted", "submitted")),
    (
        "submitted",
        ("placed", "terminal_blocks", "submitted_no_verdict"),
    ),
    ("placed", ("fills", "unfilled")),
)


class FunnelArithmeticError(RuntimeError):
    """A funnel seam did not close — the report would be arithmetically false."""


def assert_funnel_closes(counts: dict) -> None:
    """Prove every seam of ``counts`` closes; raise naming the broken one."""
    for target, parts in FUNNEL_IDENTITIES:
        if target not in counts:
            raise FunnelArithmeticError(f"missing funnel field {target!r}")
        total = 0
        for part in parts:
            if part not in counts:
                raise FunnelArithmeticError(
                    f"missing funnel field {part!r} (part of {target!r})"
                )
            total += int(counts[part])
        if int(counts[target]) != total:
            raise FunnelArithmeticError(
                f"{target}={counts[target]} != "
                + " + ".join(f"{p}={counts[p]}" for p in parts)
                + f" (= {total})"
            )


def first_zero_stage(
    funnel: dict, stages: tuple[str, ...] = FUNNEL_STAGES
) -> str | None:
    """Name the first funnel stage with zero counts (``None`` = all non-zero)."""
    for stage in stages:
        if int(funnel.get(stage, 0)) == 0:
            return stage
    return None
