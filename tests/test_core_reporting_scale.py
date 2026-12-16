from __future__ import annotations

import shutil
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from babel.core import Locale

from fava.context import g
from fava.core import FavaLedger
from fava.core.fava_options import FavaOptions
from fava.core.fava_options import InvalidReportingScaleOptionError
from fava.core.fava_options import parse_options
from fava.core.number import get_locale_format
from fava.core.reporting_scale import is_known_view
from fava.core.reporting_scale import NBSP
from fava.core.reporting_scale import UNIT_PADDING
from fava.core.reporting_scale import view_for_path
from fava.template_filters import format_currency

if TYPE_CHECKING:  # pragma: no cover
    from pathlib import Path

    from flask import Flask

    from fava.beans.abc import Custom


def test_view_for_path() -> None:
    assert view_for_path("/ledger/balance_sheet/") == "balance_sheet"
    assert view_for_path("/ledger/account/Assets:Bank/") == "account"
    assert view_for_path("/ledger/extension/my_ext/") == "extension/my_ext"
    assert view_for_path("/ledger/") is None
    assert view_for_path("/") is None


def test_is_known_view() -> None:
    assert is_known_view("balance_sheet")
    assert is_known_view("extension/my_ext")
    assert not is_known_view("extension/")
    assert not is_known_view("editor")
    assert not is_known_view("unknown")


def test_format_amount_scaling(example_ledger: FavaLedger) -> None:
    fmt = example_ledger.format_decimal
    usd = "USD"

    def k(value: str) -> str:
        return fmt.format_amount(Decimal(value), usd, "k")

    # Amounts below the unit keep their normal precision and are padded.
    assert k("999.99") == "999.99" + UNIT_PADDING
    assert k("12.3") == "12.30" + UNIT_PADDING
    # Amounts at or above the unit are scaled, trailing zeros dropped.
    assert k("1000") == "1" + NBSP * 4 + "k"
    assert k("1000.00") == "1" + NBSP * 4 + "k"
    assert k("1020") == "1.02" + NBSP + "k"
    assert k("1234.56") == "1.23" + NBSP + "k"
    assert k("1500") == "1.5" + NBSP * 2 + "k"
    assert k("1234567.89") == "1234.57" + NBSP + "k"
    # Rounding happens before the threshold check.
    assert k("999.996") == "1" + NBSP * 4 + "k"
    assert k("999.994") == "999.99" + UNIT_PADDING
    # Negative amounts keep their sign.
    assert k("-250000") == "-250" + NBSP * 4 + "k"
    assert k("-42.10") == "-42.10" + UNIT_PADDING
    assert k("0") == "0.00" + UNIT_PADDING


def test_format_amount_units(example_ledger: FavaLedger) -> None:
    fmt = example_ledger.format_decimal
    assert (
        fmt.format_amount(Decimal(2500000), "USD", "M")
        == "2.5" + NBSP * 2 + "M"
    )
    assert (
        fmt.format_amount(Decimal(3000000000), "USD", "B")
        == "3" + NBSP * 4 + "B"
    )
    # Below the unit, amounts are not scaled.
    assert (
        fmt.format_amount(Decimal(3000000), "USD", "B")
        == "3000000.00" + UNIT_PADDING
    )


def test_format_amount_without_unit(example_ledger: FavaLedger) -> None:
    fmt = example_ledger.format_decimal
    assert fmt.format_amount(Decimal("1234.56"), "USD", None) == "1234.56"
    assert fmt.format_amount(Decimal("1234.56"), "USD") == "1234.56"


def test_format_amount_locale(test_data_dir: Path) -> None:
    ledger = FavaLedger(str(test_data_dir / "long-example.beancount"))
    fmt = ledger.format_decimal
    ledger.fava_options.locale = "de_DE"
    fmt.load_file()
    assert fmt.format_amount(Decimal(1020), "USD", "k") == "1,02" + NBSP + "k"
    assert fmt.format_amount(Decimal(1000), "USD", "k") == "1" + NBSP * 4 + "k"
    assert (
        fmt.format_amount(Decimal("12.3"), "USD", "k")
        == "12,30" + UNIT_PADDING
    )


def test_get_locale_format_min_precision() -> None:
    locale = Locale.parse("en_US")
    fmt = get_locale_format(locale, 2, min_precision=0)
    assert fmt(Decimal("1.00")) == "1"
    assert fmt(Decimal("1.50")) == "1.5"
    assert fmt(Decimal("1.25")) == "1.25"
    fmt = get_locale_format(None, 2, min_precision=0)
    assert fmt(Decimal("1.00")) == "1"
    assert fmt(Decimal("100.00")) == "100"
    assert fmt(Decimal("1.50")) == "1.5"
    assert fmt(Decimal("0.07")) == "0.07"


def test_reporting_scale_options(
    load_doc_custom_entries: list[Custom],
) -> None:
    """
    2016-06-14 custom "fava-option" "reporting-scale" "balance_sheet k"
    2016-06-14 custom "fava-option" "reporting-scale" "income_statement M"
    2016-06-14 custom "fava-option" "reporting-scale" "extension/my_ext B"
    2016-06-14 custom "fava-option" "reporting-scale-enabled" "false"
    2016-06-14 custom "fava-option" "reporting-scale" "unknown k"
    2016-06-14 custom "fava-option" "reporting-scale" "balance_sheet x"
    2016-06-14 custom "fava-option" "reporting-scale" "balance_sheet"
    """
    options, errors = parse_options(load_doc_custom_entries)
    assert options.reporting_scale == {
        "balance_sheet": "k",
        "income_statement": "M",
        "extension/my_ext": "B",
    }
    assert options.reporting_scale_enabled is False
    assert len(errors) == 3


def test_reporting_scale_defaults() -> None:
    options = FavaOptions()
    assert options.reporting_scale == {}
    assert options.reporting_scale_enabled is True


def test_set_reporting_scale_invalid() -> None:
    options = FavaOptions()
    with pytest.raises(InvalidReportingScaleOptionError):
        options.set_reporting_scale("balance_sheet K")
    with pytest.raises(InvalidReportingScaleOptionError):
        options.set_reporting_scale("editor k")
    assert options.reporting_scale == {}


def test_unit_for_view(test_data_dir: Path) -> None:
    ledger = FavaLedger(str(test_data_dir / "long-example.beancount"))
    fmt = ledger.format_decimal
    options = ledger.fava_options
    options.reporting_scale = {"balance_sheet": "k"}
    assert fmt.unit_for_view("balance_sheet") == "k"
    assert fmt.unit_for_view("income_statement") is None
    assert fmt.unit_for_view(None) is None
    options.reporting_scale_enabled = False
    assert fmt.unit_for_view("balance_sheet") is None


def test_format_currency_filter(
    app: Flask,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with app.test_request_context("/long-example/balance_sheet/"):
        app.preprocess_request()
        options = g.ledger.fava_options
        monkeypatch.setattr(options, "reporting_scale", {"balance_sheet": "k"})
        assert format_currency(Decimal(1020), "USD") == "1.02" + NBSP + "k"
        assert (
            format_currency(Decimal("12.3"), "USD") == "12.30" + UNIT_PADDING
        )
        monkeypatch.setattr(options, "reporting_scale_enabled", False)
        assert format_currency(Decimal(1020), "USD") == "1020.00"

    with app.test_request_context("/long-example/income_statement/"):
        app.preprocess_request()
        monkeypatch.setattr(
            g.ledger.fava_options, "reporting_scale", {"balance_sheet": "k"}
        )
        assert format_currency(Decimal(1020), "USD") == "1020.00"


def test_set_fava_option(tmp_path: Path, test_data_dir: Path) -> None:
    ledger_path = tmp_path / "edit-example.beancount"
    shutil.copy(test_data_dir / "edit-example.beancount", ledger_path)
    ledger = FavaLedger(str(ledger_path))

    # Inserted when the file has no such entry.
    assert ledger.fava_options.reporting_scale_enabled is True
    ledger.file.set_fava_option("reporting-scale-enabled", "false")
    ledger.load_file()
    assert ledger.fava_options.reporting_scale_enabled is False
    text = ledger_path.read_text(encoding="utf-8")
    assert 'custom "fava-option" "reporting-scale-enabled" "false"' in text

    # Updated in place when it exists.
    ledger.file.set_fava_option("reporting-scale-enabled", "true")
    ledger.load_file()
    assert ledger.fava_options.reporting_scale_enabled is True
    text = ledger_path.read_text(encoding="utf-8")
    assert text.count("reporting-scale-enabled") == 1
    assert 'custom "fava-option" "reporting-scale-enabled" "true"' in text


def test_format_amount_trimmed_decimals_keep_alignment(
    test_data_dir: Path,
) -> None:
    """Trimmed decimals must not shorten the number and shift the unit."""
    ledger = FavaLedger(str(test_data_dir / "long-example.beancount"))
    fmt = ledger.format_decimal
    ledger.fava_options.locale = "de_DE"
    fmt.load_file()
    # The plain "-1.889,70" and the scaled "-1.889,7" take the same width
    # once the scaled number is padded.
    scaled = fmt.format_amount(Decimal(-1889700), "EUR", "k")
    assert scaled == "-1.889,7" + NBSP * 2 + "k"
    plain = fmt.format_amount(Decimal("-12.5"), "EUR", "k")
    assert len(plain) - len(UNIT_PADDING) == len("-12,50")
