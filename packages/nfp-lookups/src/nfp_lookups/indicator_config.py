"""Cyclical indicator configuration dataclasses.

These are shared across ingest and model packages.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class CyclicalIndicator:
    """Specification for a single cyclical indicator."""

    name: str
    fred_id: str
    freq: Literal["weekly", "monthly"]
    pub_lag: int = 1


# Default cyclical indicators
CYCLICAL_INDICATORS_DEFAULT: list[CyclicalIndicator] = [
    CyclicalIndicator(name="claims", fred_id="ICNSA", freq="weekly", pub_lag=1),
    CyclicalIndicator(name="jolts", fred_id="JTSJOL", freq="monthly", pub_lag=2),
]
