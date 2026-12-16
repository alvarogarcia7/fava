/**
 * Helper functions to format numbers and dates.
 */

import { format } from "d3-format";
import { timeFormat, utcFormat } from "d3-time-format";

import type { FiscalYearEnd, Interval } from "./lib/interval.ts";
import { scaled_amount } from "./reporting_scale.ts";

/**
 * A number formatting function for a locale.
 * @param locale - The locale to use.
 * @param precision - The number of decimal digits to show.
 */
export function locale_formatter(
  locale: string | null,
  precision = 2,
): (num: number) => string {
  if (locale == null) {
    return format(`.${precision.toString()}f`);
  }
  // this needs to be between 0 and 20
  const digits = Math.max(0, Math.min(precision, 20));
  const fmt = new Intl.NumberFormat(locale.replace("_", "-"), {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
  return fmt.format.bind(fmt);
}

const percentage_format = format(".2f");
function percentage(number: number): string {
  return `${percentage_format(Math.abs(number) * 100)}%`;
}

/** Obscure numbers for incognito mode. */
export const replace_numbers = (num: string): string =>
  num.replace(/[0-9]/g, "X");

export interface FormatterContext {
  /** Render an amount to a string like "2.00 USD", in the reporting scale if any. */
  amount: (num: number, currency: string) => string;
  /** Render an number for a currency like "2.00", in the reporting scale if any. */
  num: (num: number, currency: string) => string;
  /** Render an amount with full precision, never in the reporting scale (e.g. for tooltips). */
  full: (num: number, currency: string) => string;
  /** Render a percentage, e.g. a 0.8345 as "83.45%". */
  percentage: (num: number) => string;
  /** Render a number as it was in the input file, obscured in incognito mode. */
  raw: (num: string) => string;
}

/** Number formatting for scaled amounts: at most two decimals, trailing zeros dropped. */
export function scaled_formatter(
  locale: string | null,
): (num: number) => string {
  if (locale == null) {
    return format(".2~f");
  }
  const fmt = new Intl.NumberFormat(locale.replace("_", "-"), {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
  return fmt.format.bind(fmt);
}

/**
 * Build the formatter context for the given configuration.
 *
 * @param unit - the reporting scale unit (`k`, `M` or `B`) of the current view, if any.
 */
export function formatter_context(
  incognito: boolean,
  locale: string | null,
  precisions: Record<string, number>,
  unit: string | null = null,
): FormatterContext {
  const default_formatter = locale_formatter(locale);
  const currency_formatters = Object.fromEntries(
    Object.entries(precisions).map(([currency, prec]) => [
      currency,
      locale_formatter(locale, prec),
    ]),
  );
  const plain = (n: number, c: string): string =>
    (currency_formatters[c] ?? default_formatter)(n);
  const scaled = scaled_formatter(locale);
  const fixed = locale_formatter(locale, 2);

  const scaled_or_plain = (n: number, c: string, pad: boolean): string =>
    unit == null
      ? plain(n, c)
      : scaled_amount(n, unit, (x) => plain(x, c), scaled, fixed, pad);

  const with_incognito = (f: (n: number, c: string) => string) =>
    incognito ? (n: number, c: string) => replace_numbers(f(n, c)) : f;

  const num = with_incognito((n, c) => scaled_or_plain(n, c, true));
  const amount = (n: number, c: string): string =>
    `${with_incognito((x, cur) => scaled_or_plain(x, cur, true))(n, c)} ${c}`;
  const full = (n: number, c: string): string =>
    `${with_incognito(plain)(n, c)} ${c}`;
  const raw = incognito ? replace_numbers : (n: string) => n;

  return { amount, num, full, percentage, raw };
}

/** Format the date as a ISO-8601 date string. */
export const day = utcFormat("%Y-%m-%d");

export const week = utcFormat("%G-W%V");
export const month = utcFormat("%Y-%m");
export const quarter = (d: Date): string =>
  `${d.getUTCFullYear().toString()}-Q${(Math.floor(d.getUTCMonth() / 3) + 1).toString()}`;
export const year = utcFormat("%Y");

/** Date formatters for human consumption, for a given fiscal year end. */
export function get_date_format(
  interval: Interval,
  fye: FiscalYearEnd,
): (d: Date) => string {
  return {
    year,
    fiscal_year: fye.format_year.bind(fye),
    quarter,
    fiscal_quarter: fye.format_quarter.bind(fye),
    month,
    week,
    day,
  }[interval];
}

const local_day = timeFormat("%Y-%m-%d");

/** Today as a ISO-8601 date string. */
export function today_as_string(): string {
  return local_day(new Date());
}
