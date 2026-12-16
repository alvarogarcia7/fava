/**
 * Reporting scale: show currency amounts in thousands, millions or billions.
 *
 * This mirrors `fava.core.reporting_scale` and `DecimalFormatModule.format_amount`
 * in the backend; keep the rules in sync.
 */

/** The units that can be used, mapped to their divisor. */
export const REPORTING_SCALE_UNITS: Readonly<Record<string, number>> = {
  k: 1_000,
  M: 1_000_000,
  B: 1_000_000_000,
};

/** Non-breaking space, keeps "1.02 k" on one line. */
export const NBSP = " ";

/**
 * Padding for amounts that are not scaled in a scaled view, so that they line up
 * with scaled amounts (scaled amounts take " k" after the digits).
 */
export const UNIT_PADDING = NBSP + NBSP;

/**
 * Get the view for a URL pathname like `/<ledger>/balance_sheet/`.
 *
 * Returns null if the path has no view.
 */
export function view_for_path(pathname: string): string | null {
  const segments = pathname.split("/").filter((segment) => segment !== "");
  const [, view, name] = segments;
  if (view === undefined) {
    return null;
  }
  if (view === "extension") {
    return name === undefined ? null : `extension/${name}`;
  }
  return view;
}

/**
 * Format an amount in the given unit, if it is large enough.
 *
 * The magnitude is rounded to cents first, so 999.996 becomes "1 k". Amounts
 * below the unit are formatted with `plain`.
 *
 * @param value - the amount.
 * @param unit - the unit, one of the keys of `REPORTING_SCALE_UNITS`.
 * @param plain - formats an amount that is not scaled.
 * @param scaled - formats the scaled number (at most two decimals).
 * @param fixed - formats a number with exactly two decimals, for alignment.
 * @param pad - whether to pad amounts that are not scaled to line up with scaled ones.
 */
export function scaled_amount(
  value: number,
  unit: string,
  plain: (num: number) => string,
  scaled: (num: number) => string,
  fixed: (num: number) => string,
  pad: boolean,
): string {
  const divisor = REPORTING_SCALE_UNITS[unit];
  const magnitude = Math.round(Math.abs(value) * 100) / 100;
  if (divisor === undefined || magnitude < divisor) {
    return pad ? plain(value) + UNIT_PADDING : plain(value);
  }
  const scaled_value = Math.round((Math.abs(value) / divisor) * 100) / 100;
  const signed = value < 0 ? -scaled_value : scaled_value;
  const number = scaled(signed);
  // Trailing zeros are dropped ("1.5 k"), which would shorten the number and
  // move the unit; pad it to the width of two decimals when aligning cells.
  const gap = pad ? Math.max(0, fixed(signed).length - number.length) : 0;
  return `${number}${NBSP.repeat(gap)}${NBSP}${unit}`;
}
