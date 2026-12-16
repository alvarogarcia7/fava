"""Template filters for Fava.

All functions in this module will be automatically added as template filters.
"""

from __future__ import annotations

from decimal import Decimal
from re import sub
from typing import TYPE_CHECKING

from flask import request

from fava.context import g
from fava.core.reporting_scale import view_for_path

if TYPE_CHECKING:  # pragma: no cover
    from typing import TypeVar

    T = TypeVar("T")


ZERO = Decimal()


def replace_numbers(value: T) -> str | None:
    """Replace numbers, to be used in incognito mode."""
    return sub(r"[0-9]", "X", str(value)) if value is not None else None


def passthrough_numbers(value: T) -> T:
    """Pass through value unchanged."""
    return value


def format_currency(value: Decimal, currency: str | None = None) -> str:
    """Format a value using the derived precision for a specified currency.

    The reporting scale of the view of the current request is applied.
    """
    format_decimal = g.ledger.format_decimal
    unit = format_decimal.unit_for_view(view_for_path(request.path))
    return format_decimal.format_amount(value or ZERO, currency, unit)
