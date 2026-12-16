"""Formatting numbers."""

from __future__ import annotations

import copy
from collections.abc import Callable
from decimal import Decimal
from decimal import ROUND_HALF_UP
from typing import TYPE_CHECKING

from babel.core import Locale
from beancount.core.display_context import DisplayContext
from beancount.core.display_context import Precision

from fava.core.module_base import FavaModule
from fava.core.reporting_scale import NBSP
from fava.core.reporting_scale import UNIT_PADDING
from fava.core.reporting_scale import UNITS

if TYPE_CHECKING:  # pragma: no cover
    from fava.core import FavaLedger

Formatter = Callable[[Decimal], str]

CENT = Decimal("0.01")


def get_locale_format(
    locale: Locale | None,
    precision: int,
    min_precision: int | None = None,
) -> Formatter:
    """Obtain formatting pattern for the given locale and precision.

    Arguments:
        locale: An optional locale.
        precision: The precision.
        min_precision: The minimum number of decimal digits; trailing zeros
            beyond it are dropped. Defaults to `precision`.

    Returns:
        A function that renders Decimals to strings as desired.
    """
    # Set a maximum precision of 14, half the default precision of Decimal
    precision = min(precision, 14)
    min_precision = precision if min_precision is None else min_precision
    if locale is None:
        fmt_string = "{:." + str(precision) + "f}"
        trim = min_precision < precision

        def fmt(num: Decimal) -> str:
            text = fmt_string.format(num)
            if trim and "." in text:
                text = text.rstrip("0").rstrip(".")
            return text

        return fmt

    pattern = copy.copy(locale.decimal_formats.get(None))
    if not pattern:  # pragma: no cover
        msg = "Expected Locale to have a decimal format pattern"
        raise ValueError(msg)
    pattern.frac_prec = (min_precision, precision)

    def locale_fmt(num: Decimal) -> str:
        return pattern.apply(num, locale)  # type: ignore[no-any-return]

    return locale_fmt


class DecimalFormatModule(FavaModule):
    """Formatting numbers."""

    def __init__(self, ledger: FavaLedger) -> None:
        super().__init__(ledger)
        self._locale: Locale | None = None
        self._formatters: dict[str, Formatter] = {}
        self._default_pattern = get_locale_format(None, 2)
        self._scaled_pattern = get_locale_format(None, 2, min_precision=0)
        self._fixed_pattern = get_locale_format(None, 2)
        self.precisions: dict[str, int] = {}

    def load_file(self) -> None:  # noqa: D102
        locale = None

        locale_option = self.ledger.fava_options.locale
        if (
            self.ledger.options["render_commas"] and not locale_option
        ):  # pragma: no cover
            locale_option = "en"
            self.ledger.fava_options.locale = locale_option

        if locale_option:
            locale = Locale.parse(locale_option)

        dcontext = self.ledger.options["dcontext"]
        assert isinstance(dcontext, DisplayContext)  # noqa: S101
        precisions: dict[str, int] = {}
        for currency, ccontext in dcontext.ccontexts.items():
            prec = ccontext.get_fractional(Precision.MOST_COMMON)
            if prec is not None:
                precisions[currency] = prec
        precisions.update(self.ledger.commodities.precisions)

        self._locale = locale
        self._default_pattern = get_locale_format(locale, 2)
        self._scaled_pattern = get_locale_format(locale, 2, min_precision=0)
        self._fixed_pattern = get_locale_format(locale, 2)
        self._formatters = {
            currency: get_locale_format(locale, prec)
            for currency, prec in precisions.items()
        }
        self.precisions = precisions

    def __call__(self, value: Decimal, currency: str | None = None) -> str:
        """Format a decimal to the right number of decimal digits with locale.

        Arguments:
            value: A decimal number.
            currency: A currency string or None.

        Returns:
            A string, the formatted decimal.
        """
        if currency is None:
            return self._default_pattern(value)
        return self._formatters.get(currency, self._default_pattern)(value)

    def unit_for_view(self, view: str | None) -> str | None:
        """The reporting scale unit for a view, if enabled.

        Arguments:
            view: A view name, see `fava.core.reporting_scale`.

        Returns:
            The unit (`k`, `M` or `B`) or None.
        """
        options = self.ledger.fava_options
        if view is None or not options.reporting_scale_enabled:
            return None
        return options.reporting_scale.get(view)

    def format_amount(
        self,
        value: Decimal,
        currency: str | None = None,
        unit: str | None = None,
    ) -> str:
        """Format an amount, scaled to the unit if it is large enough.

        Amounts whose magnitude, rounded to cents, is at least the unit are
        shown in that unit (e.g. 1020 as "1.02 k"). Other amounts are formatted
        as usual, padded so that they line up with scaled amounts.

        Arguments:
            value: A decimal number.
            currency: A currency string or None.
            unit: A reporting scale unit (`k`, `M` or `B`) or None.

        Returns:
            A string, the formatted amount.
        """
        if unit is None:
            return self(value, currency)
        divisor = UNITS[unit]
        if abs(value).quantize(CENT, rounding=ROUND_HALF_UP) < divisor:
            return self(value, currency) + UNIT_PADDING
        scaled = (abs(value) / divisor).quantize(CENT, rounding=ROUND_HALF_UP)
        signed = -scaled if value < 0 else scaled
        number = self._scaled_pattern(signed)
        # Trailing zeros are dropped ("1.5 k"), which would shorten the number
        # and move the unit; pad it to the width of two decimals.
        gap = len(self._fixed_pattern(signed)) - len(number)
        return f"{number}{NBSP * gap}{NBSP}{unit}"
