"""The rule registry (BLS Req 15; merge stage S2.1): every rule a finding may name.

`RULES` is Req 15's table, one `Rule` per row in its order, so it is exhaustive as the table
is. Each rule has a stable id, which a finding names; its severity; the stages it runs at; and
the requirements that own it. The N1 row reads as `specs/bls-stats-merge.md` P1 amends it.

`BLOCK_EFFECTS` says what a block does at each stage that has a block rule (Req 15, with Stage
4's answer on the stages Req 15 left open). Every block counts as a failed event for exit codes,
and none rewrites a committed row. Stage S2.1 records the effects; the stages that apply them
land in merge stages S2.2 to S4.

`RELEASED_BY_RESOLVE` names the block rules a `resolved` finding no longer blocks: Req 13's two,
whose way out is `findings resolve` and then a re-parse (merge stage S2.3 C8).
"""

from dataclasses import dataclass

SEVERITIES: tuple[str, ...] = ("warn", "block")
"""A finding's severity (Req 15)."""

STAGES: tuple[str, ...] = (
    "capture",
    "classify",
    "differ",
    "native commit",
    "post-commit",
    "derivation",
    "CES write",
    "mapping build",
    "QCEW reconstruction",
    "QCEW release",
    "scheduled",
    "CI",
)
"""The stages a rule runs at, as Req 15's table names them."""

_NATIVE = "aborts the file vintage's commit and marks the vintage failed"
_DERIVATION = (
    "aborts only the CES-coded write for the (source, release event); the native commit and "
    "parse_state are untouched"
)
BLOCK_EFFECTS: dict[str, str] = {
    "capture": _NATIVE,
    "classify": _NATIVE,
    "differ": _NATIVE,
    "native commit": _NATIVE,
    "post-commit": (
        "marks the vintage failed, and the program commits nothing more until the finding is "
        "resolved"
    ),
    "derivation": _DERIVATION,
    "CES write": _DERIVATION,
    "mapping build": "aborts the build, so no new mapping_version is written",
    "QCEW reconstruction": (
        "aborts only the reconstruction or reconciliation that reads the revisions-CSV vintage, "
        "and marks that vintage failed"
    ),
    "CI": "fails the test suite",
}
"""What a block does at each stage that has a block rule (Req 15; Stage 4's fourth answer)."""

RELEASED_BY_RESOLVE: tuple[str, ...] = ("benchmark_reference_period", "qcew_final_label")
"""The block rules whose finding, once `resolved`, no longer blocks a re-parse (merge stage S2.3
C8): the vintage commits as classified, and the finding stays on record. N2 and N3 stay hard,
and N6's resolution is `native.commit`'s halt (S2.2b C10)."""


@dataclass(frozen=True)
class Rule:
    """One row of Req 15's rule registry.

    Attributes:
        id: The stable id a finding names.
        severity: `warn` or `block`; the mass-change breaker becomes a block after V13.
        stages: The stages the rule runs at.
        owners: The requirements that own it.
        text: Req 15's wording of the rule, without its markdown.
    """

    id: str
    severity: str
    stages: tuple[str, ...]
    owners: tuple[int, ...]
    text: str


RULES: tuple[Rule, ...] = (
    Rule(
        "temporal_order",
        "block",
        ("native commit", "derivation"),
        (15,),
        "Temporal order: the reference period's end, computed from ref_date and period_code, is "
        "≤ first_observed_at (native) or ≤ knowledge_time (CES-coded) (invariant 1)",
    ),
    Rule(
        "new_content_hash",
        "block",
        ("capture",),
        (8,),
        "New content hash → new file_vintage, never an overwrite (invariant 2)",
    ),
    Rule(
        "key_uniqueness",
        "block",
        ("native commit", "CES write"),
        (11, 18),
        "Key uniqueness (invariant 4)",
    ),
    Rule(
        "n1_knowledge_time_source",
        "block",
        ("native commit",),
        (14, 17),
        "N1 knowledge_time source for seed and reconstructed rows (seed and archive events)",
    ),
    Rule(
        "n2_knowledge_time_bound",
        "block",
        ("classify",),
        (10,),
        "N2 knowledge_time ≤ first_observed_at + tolerance, except early_artifact",
    ),
    Rule(
        "n3_no_feed_knowledge_time",
        "block",
        ("classify",),
        (10,),
        "N3 no knowledge_time from feed timestamps, errata due dates or cadence",
    ),
    Rule(
        "n4_deleted_outside_scope",
        "block",
        ("differ",),
        (11,),
        "N4 deleted row outside declared scope",
    ),
    Rule(
        "n4_undeclared_scope",
        "warn",
        ("differ",),
        (11,),
        "N4 artifact with no declared scope",
    ),
    Rule(
        "n6_prev_value_chain",
        "block",
        ("post-commit",),
        (11,),
        "N6 prev_value chain",
    ),
    Rule(
        "closed_vocabulary",
        "block",
        ("native commit", "CES write"),
        (4, 18),
        "Closed vocabularies and non-null key and tag columns",
    ),
    Rule(
        "unknown_qcew_own_code",
        "warn",
        ("native commit",),
        (4,),
        "Unknown QCEW own_code (until V8)",
    ),
    Rule(
        "benchmark_reference_period",
        "block",
        ("classify",),
        (13,),
        "Benchmark reference period: CES and JOLTS national M01 (invariant 12); BED Q1",
    ),
    Rule(
        "qcew_final_label",
        "block",
        ("classify",),
        (13,),
        "QCEW quarter not labelled final before its print count (invariant 16)",
    ),
    Rule(
        "release_time_from_calendar",
        "block",
        ("CI",),
        (10,),
        "Release times come from the calendar (invariant 27)",
    ),
    Rule(
        "revisions_csv_malformed",
        "block",
        ("QCEW reconstruction",),
        (17,),
        "Revisions CSV empty or missing expected columns",
    ),
    Rule(
        "scope_deviation_code",
        "block",
        ("derivation",),
        (20,),
        "scope_deviation code outside the Req 20 list",
    ),
    Rule(
        "construction_hard_limit",
        "block",
        ("mapping build", "derivation"),
        (21,),
        "Construction hard limits (Req 21)",
    ),
    Rule(
        "ces_input_time",
        "block",
        ("derivation",),
        (23,),
        "CES-coded input-time rule",
    ),
    Rule(
        "naics_input_missing",
        "block",
        ("mapping build",),
        (24,),
        "NAICS-coded input missing from its vintage structure file",
    ),
    Rule(
        "schedule_divergence",
        "warn",
        ("classify",),
        (10,),
        "Schedule vs observation divergence (early_artifact / late_artifact; invariant 8)",
    ),
    Rule(
        "routine_cardinality",
        "warn",
        ("classify",),
        (13,),
        "Routine cardinality (invariant 11a′)",
    ),
    Rule(
        "footprint_divergence",
        "warn",
        ("differ",),
        (13,),
        "Footprint divergence and reach lower bounds (invariant 13)",
    ),
    Rule(
        "jolts_state_prior_period_change",
        "warn",
        ("classify",),
        (13,),
        "JOLTS state prior-period change (until V11)",
    ),
    Rule(
        "row_count_band",
        "warn",
        ("native commit",),
        (15,),
        "Row-count band ±20% and null-rate ceiling 5% (AB §12.4)",
    ),
    Rule(
        "qcew_revision_magnitude",
        "warn",
        ("differ",),
        (15,),
        "QCEW initial-to-final revision magnitude outside bounds seeded from BLS's QCEW "
        "Revisions tables, never the page's prose ±1% / ±0.1% (R §2.5.3e; T25)",
    ),
    Rule(
        "errata_rate",
        "warn",
        ("scheduled",),
        (15,),
        "Errata rate outside [0.3×, 3×] (invariant 25)",
    ),
    Rule(
        "errata_fetch_failure",
        "warn",
        ("scheduled",),
        (15,),
        "Errata fetch failure",
    ),
    Rule(
        "unexplained_mutation",
        "warn",
        ("classify",),
        (15,),
        "unexplained_mutation",
    ),
    Rule(
        "revisions_csv_mismatch",
        "warn",
        ("QCEW release",),
        (17,),
        "Revisions CSV mismatch against captured values (invariant 26)",
    ),
    Rule(
        "mass_change_breaker",
        "warn",
        ("native commit",),
        (16,),
        "Mass-change breaker (N5); warn, then block after V13",
    ),
    Rule(
        "ces_partition_identity",
        "warn",
        ("derivation",),
        (19,),
        "CES partition identities",
    ),
    Rule(
        "derived_geography_reconciliation",
        "warn",
        ("derivation",),
        (22,),
        "Derived-geography reconciliations",
    ),
)
"""Req 15's rule registry, in its table's order."""

_BY_ID = {rule.id: rule for rule in RULES}


def rule(rule_id: str) -> Rule:
    """A rule by its id.

    Args:
        rule_id: A `Rule.id`, such as `"unknown_qcew_own_code"`.

    Returns:
        The rule.

    Raises:
        KeyError: No rule has that id.
    """
    try:
        return _BY_ID[rule_id]
    except KeyError:
        raise KeyError(f"no rule {rule_id!r} in Req 15's registry") from None
