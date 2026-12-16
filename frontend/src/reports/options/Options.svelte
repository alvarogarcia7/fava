<script lang="ts">
  import { set_reporting_scale_enabled } from "../../api/index.ts";
  import ModeSwitch from "../../charts/ModeSwitch.svelte";
  import { url_for } from "../../helpers.ts";
  import { _ } from "../../i18n.ts";
  import { color_scheme } from "../../stores/color_scheme.ts";
  import { reporting_scale_enabled } from "../../stores/fava_options.ts";
  import type { OptionsReportProps } from "./index.ts";
  import OptionsTable from "./OptionsTable.svelte";

  let { fava_options, beancount_options }: OptionsReportProps = $props();

  /** Write the new setting to the file; revert the switch if that fails. */
  async function toggle_reporting_scale(event: Event): Promise<void> {
    const input = event.currentTarget as HTMLInputElement;
    const ok = await set_reporting_scale_enabled(input.checked);
    if (!ok) {
      input.checked = !input.checked;
    }
  }
</script>

<h2>
  {_("Color scheme")}
</h2>
<p>
  <ModeSwitch store={color_scheme} />
</p>

<h2>
  {_("Reporting scale")}
  <a href={$url_for("help/options")}>({_("help")})</a>
</h2>
<p>
  {_(
    "Show large currency amounts in thousands (k), millions (M) or billions (B), as configured per view with the reporting-scale option.",
  )}
</p>
<p>
  <label class="switch">
    <input
      type="checkbox"
      role="switch"
      checked={$reporting_scale_enabled}
      onchange={toggle_reporting_scale}
    />
    {_("Reporting scale enabled")}
  </label>
</p>

<h2>
  {_("Fava options")}
  <a href={$url_for("help/options")}>({_("help")})</a>
</h2>
<OptionsTable options={fava_options} />

<h2>{_("Beancount options")}</h2>
<OptionsTable options={beancount_options} />

<style>
  .switch {
    display: inline-flex;
    gap: 0.5em;
    align-items: center;
    cursor: pointer;
  }

  .switch input {
    position: relative;
    width: 2.25em;
    height: 1.25em;
    margin: 0;
    appearance: none;
    cursor: pointer;
    background: var(--table-border);
    border-radius: 1.25em;
    transition: background 0.15s;
  }

  .switch input::after {
    position: absolute;
    top: 0.125em;
    left: 0.125em;
    width: 1em;
    height: 1em;
    content: "";
    background: var(--background);
    border-radius: 50%;
    transition: transform 0.15s;
  }

  .switch input:checked {
    background: var(--link-color);
  }

  .switch input:checked::after {
    transform: translateX(1em);
  }
</style>
