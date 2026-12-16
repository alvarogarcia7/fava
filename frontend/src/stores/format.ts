import { format } from "d3-format";
import type { NumberValue } from "d3-scale";
import { derived } from "svelte/store";

import type { FormatterContext } from "../format.ts";
import {
  formatter_context,
  locale_formatter,
  replace_numbers,
  scaled_formatter,
} from "../format.ts";
import { scaled_amount, view_for_path } from "../reporting_scale.ts";
import { current_url } from "../reports/report-url.ts";
import {
  locale,
  reporting_scale,
  reporting_scale_enabled,
} from "./fava_options.ts";
import { incognito, precisions } from "./index.ts";

const short_format = format(".3s");

/** The reporting scale unit (`k`, `M` or `B`) of the currently shown view, if any. */
export const reporting_scale_unit = derived(
  [current_url.url, reporting_scale, reporting_scale_enabled],
  ([$url, $reporting_scale, $enabled]): string | null => {
    if (!$enabled) {
      return null;
    }
    const view = view_for_path($url.pathname);
    return view === null ? null : ($reporting_scale[view] ?? null);
  },
);

/** Render a number to a short string, for example for the y-axis of a line chart. */
export const short = derived(
  [incognito, locale, reporting_scale_unit],
  ([$incognito, $locale, $unit]) => {
    const fmt =
      $unit == null
        ? short_format
        : (n: NumberValue): string =>
            scaled_amount(
              Number(n),
              $unit,
              locale_formatter($locale, 0),
              scaled_formatter($locale),
              locale_formatter($locale, 2),
              false,
            );
    return $incognito ? (n: NumberValue) => replace_numbers(fmt(n)) : fmt;
  },
);

/** Format a number for which the currency is not known. */
export const num = derived(locale, ($locale) => locale_formatter($locale));

/** Formatting context for currencies. */
export const ctx = derived(
  [incognito, locale, precisions, reporting_scale_unit],
  ([$incognito, $locale, $precisions, $unit]): FormatterContext =>
    formatter_context($incognito, $locale, $precisions, $unit),
);
