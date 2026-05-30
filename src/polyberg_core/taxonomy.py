"""The shared Polyberg taxonomy — one vocabulary for all three apps.

This module is the single source of truth for the enums that the workbench
(``polyberg``), the ledger (``polyberg-polygraph``) and the source-scorer
(``polyberg-prophet``) all need to agree on.

Reconciliation with live data (verified 2026-05-29):

* ``Project``, ``Assistant`` and ``Attribution`` are lifted **verbatim** from
  ``polyberg-polygraph/ledger/enums.py``. Those string sets and these enums
  must stay byte-for-byte in sync; the ledger keeps its plain ``set``-based
  ``validate_choice`` for now, and these enums must not drift from it.

* ``OracleType`` collapses the workbench registry's two oracle fields into one
  edge variable. The free-text ``oracle_type`` (e.g. "IMF Portwatch data") and
  the structured ``rule_risk.oracle_type`` (``pure_data`` /
  ``official_statement_required``) both reduce to this axis:
  ``pure_data`` -> ``DATA``; a pure statement requirement -> ``SUBJECTIVE``;
  an "official statement OR consensus of credible reporting" rule -> ``HYBRID``.

* ``ThesisBucket`` is the field the registry currently stores as a single
  free-text value ("Iran conflict") on every market. Migrating the registry to
  this enum (the chosen strategy) means re-bucketing those markets — the real
  distinctions presently live in the registry's ``category`` field
  (``core_hormuz`` / ``warships_hormuz`` / ``announcement_risk`` /
  ``iran_us_diplomacy``).

* ``ExitReason`` is **new**. It answers "why did the position close", which is
  orthogonal to Polygraph's ``REASON_ERROR_CODES`` ("what kind of trade was
  it") — the two complement each other and neither replaces the other.
"""

from __future__ import annotations

from enum import Enum

__all__ = [
    "Assistant",
    "Attribution",
    "ExitReason",
    "OracleType",
    "Project",
    "ThesisBucket",
]


class OracleType(str, Enum):
    """How a market resolves — the post-mortem's headline edge variable.

    The April–May dump found edge tracks oracle type, not topic: objective
    data oracles (+$395) vs subjective-judgement oracles (−$19).
    """

    DATA = "data"  # objective feed resolves it (transit data, price prints)
    SUBJECTIVE = "subjective"  # human/committee judgement ("is it a deal?")
    HYBRID = "hybrid"  # statement OR a consensus-of-reporting fallback


class ThesisBucket(str, Enum):
    """Coarse trade theme. Fixes the registry's single-value ``thesis_bucket``
    and gives the post-mortem a stable grouping key."""

    HORMUZ_TRANSIT = "hormuz_transit"
    IRAN_NUCLEAR = "iran_nuclear"
    IRAN_DIPLOMACY = "iran_diplomacy"
    OIL_COMMODITIES = "oil_commodities"
    BTC_BINARY = "btc_binary"
    OTHER = "other"


class Project(str, Enum):
    """Verbatim from ``polyberg-polygraph/ledger/enums.py::PROJECTS``."""

    GEO_OIL = "GEO_OIL"
    ELECTIONS = "ELECTIONS"
    SPORTS_MM = "SPORTS_MM"
    SPORTS_DIRECTIONAL = "SPORTS_DIRECTIONAL"
    EXPERIMENTAL = "EXPERIMENTAL"
    CASH = "CASH"


class ExitReason(str, Enum):
    """Why a position closed — separates structural losses from tactical ones.

    The dump attributed 68% of May losses to the May 5–6 forced cash-flow
    dumps. Without this axis, win-rate conflates "bad trade" with "good trade
    sold for cash".
    """

    VOLUNTARY = "voluntary"
    FORCED_LIQUIDITY = "forced_liquidity"  # the May 5–6 cash-flow dumps
    STOP = "stop"
    RESOLUTION = "resolution"


class Assistant(str, Enum):
    """Verbatim from ``polyberg-polygraph/ledger/enums.py::ASSISTANTS``."""

    GPT = "GPT"
    CLAUDE = "CLAUDE"
    GROK = "GROK"
    USER = "USER"


class Attribution(str, Enum):
    """Verbatim from ``polyberg-polygraph/ledger/enums.py::ATTRIBUTIONS``."""

    DIRECT_RECOMMENDATION = "DIRECT_RECOMMENDATION"
    SUPPORTED_AFTER_REVIEW = "SUPPORTED_AFTER_REVIEW"
    OPPOSED = "OPPOSED"
    MENTIONED_BUT_NOT_RECOMMENDED = "MENTIONED_BUT_NOT_RECOMMENDED"
    NO_MATCH_FOUND = "NO_MATCH_FOUND"
    NOT_INVOLVED = "NOT_INVOLVED"
    UNCLEAR = "UNCLEAR"
