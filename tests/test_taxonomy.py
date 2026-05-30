"""Taxonomy tests.

The verbatim-sync tests hardcode the value sets that live in
``polyberg-polygraph/ledger/enums.py`` (and the workbench registry). If the
ledger changes one of these, this file should fail loudly — that is the point.
"""

from __future__ import annotations

from polyberg_core.taxonomy import (
    Assistant,
    Attribution,
    ExitReason,
    OracleType,
    Project,
    ThesisBucket,
)


def _values(enum) -> set[str]:
    return {member.value for member in enum}


def test_enum_members_are_plain_strings() -> None:
    # str-Enum so YAML/JSON round-trips and dict keys work without .value.
    assert OracleType.DATA == "data"
    assert isinstance(OracleType.DATA, str)
    assert Project.GEO_OIL == "GEO_OIL"


def test_project_matches_polygraph_verbatim() -> None:
    assert _values(Project) == {
        "GEO_OIL",
        "ELECTIONS",
        "SPORTS_MM",
        "SPORTS_DIRECTIONAL",
        "EXPERIMENTAL",
        "CASH",
    }


def test_assistant_matches_polygraph_verbatim() -> None:
    assert _values(Assistant) == {"GPT", "CLAUDE", "GROK", "USER"}


def test_attribution_matches_polygraph_verbatim() -> None:
    assert _values(Attribution) == {
        "DIRECT_RECOMMENDATION",
        "SUPPORTED_AFTER_REVIEW",
        "OPPOSED",
        "MENTIONED_BUT_NOT_RECOMMENDED",
        "NO_MATCH_FOUND",
        "NOT_INVOLVED",
        "UNCLEAR",
    }


def test_oracle_type_covers_registry_rule_risk_values() -> None:
    # pure_data -> DATA, official_statement_required -> SUBJECTIVE,
    # "statement OR consensus" -> HYBRID.
    assert _values(OracleType) == {"data", "subjective", "hybrid"}


def test_exit_reason_distinguishes_forced_from_voluntary() -> None:
    assert ExitReason.FORCED_LIQUIDITY != ExitReason.VOLUNTARY
    assert _values(ExitReason) == {"voluntary", "forced_liquidity", "stop", "resolution"}


def test_thesis_bucket_has_an_other_fallback() -> None:
    assert ThesisBucket.OTHER in ThesisBucket
    assert ThesisBucket("hormuz_transit") is ThesisBucket.HORMUZ_TRANSIT
