"""Reporting scale: show currency amounts in thousands, millions or billions.

A reporting scale is set per view with a `fava-option` custom entry, e.g.
`custom "fava-option" "reporting-scale" "balance_sheet k"`. Amounts whose
magnitude is at least the unit (after rounding to cents) are shown scaled,
e.g. 1020 as "1.02 k"; smaller amounts keep their normal precision.

The frontend mirrors these rules in `frontend/src/reporting_scale.ts`,
keep them in sync.
"""

from __future__ import annotations

from typing import Final
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from collections.abc import Sequence

#: The units that can be used, mapped to their divisor.
UNITS: Final[dict[str, int]] = {"k": 1_000, "M": 1_000_000, "B": 1_000_000_000}

#: The views (the first path segment after the ledger) that show amounts.
#: Extension reports are views as `extension/<name>`.
VIEWS: Final[frozenset[str]] = frozenset(
    {
        "account",
        "balance_sheet",
        "commodities",
        "holdings",
        "income_statement",
        "journal",
        "query",
        "statistics",
        "trial_balance",
    },
)

EXTENSION_PREFIX: Final = "extension/"

#: Non-breaking space: keeps "1.02 k" on one line. In monospace fonts it is
#: as wide as any other character.
NBSP: Final = "\u00a0"

#: Padding for amounts that are not scaled in a scaled view, so that they
#: line up with scaled amounts. A scaled amount takes two characters after
#: its digits (" k").
UNIT_PADDING: Final = NBSP * 2


def is_known_view(view: str) -> bool:
    """Whether the view can have a reporting scale."""
    if view.startswith(EXTENSION_PREFIX):
        return len(view) > len(EXTENSION_PREFIX)
    return view in VIEWS


def view_for_path(path: str) -> str | None:
    """Get the view for a URL path like `/<ledger>/balance_sheet/`.

    Args:
        path: The URL path.

    Returns:
        The view name, or None if the path has no view.
    """
    segments: Sequence[str] = [
        segment for segment in path.split("/") if segment
    ]
    if len(segments) < 2:
        return None
    if segments[1] == "extension" and len(segments) >= 3:
        return f"{EXTENSION_PREFIX}{segments[2]}"
    return segments[1]
