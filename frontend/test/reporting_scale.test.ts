import { equal } from "node:assert/strict";
import { test } from "node:test";

import {
  formatter_context,
  locale_formatter,
  scaled_formatter,
} from "../src/format.ts";
import {
  NBSP,
  scaled_amount,
  UNIT_PADDING,
  view_for_path,
} from "../src/reporting_scale.ts";

const plain = locale_formatter(null);
const scaled = scaled_formatter(null);
const fixed = locale_formatter(null, 2);
const k = (value: number, pad = true): string =>
  scaled_amount(value, "k", plain, scaled, fixed, pad);

test("view_for_path", () => {
  equal(view_for_path("/ledger/balance_sheet/"), "balance_sheet");
  equal(view_for_path("/ledger/account/Assets:Bank/"), "account");
  equal(view_for_path("/ledger/extension/my_ext/"), "extension/my_ext");
  equal(view_for_path("/ledger/"), null);
  equal(view_for_path("/"), null);
});

test("scaled amounts match the backend rules", () => {
  // Amounts below the unit keep their precision and are padded.
  equal(k(999.99), `999.99${UNIT_PADDING}`);
  equal(k(12.3), `12.30${UNIT_PADDING}`);
  // Amounts at or above the unit are scaled, trailing zeros dropped.
  equal(k(1000), `1${NBSP.repeat(4)}k`);
  equal(k(1000.0), `1${NBSP.repeat(4)}k`);
  equal(k(1020), `1.02${NBSP}k`);
  equal(k(1234.56), `1.23${NBSP}k`);
  equal(k(1500), `1.5${NBSP.repeat(2)}k`);
  equal(k(1234567.89), `1234.57${NBSP}k`);
  // Rounding happens before the threshold check.
  equal(k(999.996), `1${NBSP.repeat(4)}k`);
  equal(k(999.994), `999.99${UNIT_PADDING}`);
  // Negative amounts keep their sign.
  equal(k(-250000), `\u2212250${NBSP.repeat(4)}k`);
  equal(k(-42.1), `\u221242.10${UNIT_PADDING}`);
  equal(k(0), `0.00${UNIT_PADDING}`);
});

test("scaled amounts without padding", () => {
  equal(k(12.3, false), "12.30");
  equal(k(1020, false), `1.02${NBSP}k`);
});

test("units", () => {
  const m = (value: number) =>
    scaled_amount(value, "M", plain, scaled, fixed, true);
  equal(m(2_500_000), `2.5${NBSP.repeat(2)}M`);
  equal(m(3_000_000), `3${NBSP.repeat(4)}M`);
  equal(
    scaled_amount(3_000_000, "B", plain, scaled, fixed, true),
    `3000000.00${UNIT_PADDING}`,
  );
  equal(
    scaled_amount(3e9, "B", plain, scaled, fixed, true),
    `3${NBSP.repeat(4)}B`,
  );
});

test("formatter context applies the unit to amounts and numbers, not to tooltips", () => {
  const ctx = formatter_context(false, null, { USD: 2 }, "k");
  equal(ctx.num(1020, "USD"), `1.02${NBSP}k`);
  equal(ctx.num(12.3, "USD"), `12.30${UNIT_PADDING}`);
  equal(ctx.amount(1020, "USD"), `1.02${NBSP}k USD`);
  equal(ctx.amount(12.3, "USD"), `12.30${UNIT_PADDING} USD`);
  equal(ctx.full(1020, "USD"), "1020.00 USD");
  equal(ctx.full(1234.5678, "USD"), "1234.57 USD");

  const off = formatter_context(false, null, { USD: 2 }, null);
  equal(off.num(1020, "USD"), "1020.00");
  equal(off.amount(1020, "USD"), "1020.00 USD");
});

test("formatter context in incognito mode", () => {
  const ctx = formatter_context(true, null, { USD: 2 }, "k");
  equal(ctx.num(1020, "USD"), `X.XX${NBSP}k`);
  equal(ctx.full(1020, "USD"), "XXXX.XX USD");
});

test("scaled locale formatting", () => {
  const ctx = formatter_context(false, "de_DE", { USD: 2 }, "k");
  equal(ctx.amount(1020, "USD"), `1,02${NBSP}k USD`);
  equal(ctx.num(12.3, "USD"), `12,30${UNIT_PADDING}`);
});

test("trimmed decimals keep the unit aligned", () => {
  const ctx = formatter_context(false, "de_DE", { EUR: 2 }, "k");
  equal(ctx.num(-1889700, "EUR"), `-1.889,7${NBSP.repeat(2)}k`);
  equal(ctx.num(-12.5, "EUR"), `-12,50${UNIT_PADDING}`);
});
