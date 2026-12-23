---
name: heimdall-inputs
description: Heimdall component guide for Inputs: TextInput, TextArea, NumberInput, Select, TriState, Checkbox, RadioGroup, Radio, Field, FilterDropdown, EntityPicker, KeyValueEditor, OrderedList, RelationshipBuilder
---

Import all components from `@tinkermonkey/heimdall-ui`. Import the CSS once at your app entry point:

```tsx
import '@tinkermonkey/heimdall-ui/css'
```

## TextInput

Single-line text input with optional monospace font and error state.

```tsx
import { TextInput } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `mono` | `boolean` | `false` | Use JetBrains Mono, for identifiers |
| `error` | `boolean` | `false` | Rose border and focus ring |
| `...inputProps` | | | Remaining props spread onto the `<input>` |

### Usage

```tsx
<TextInput placeholder="Enter value…" />
```

```tsx
<TextInput value={name} onChange={(e) => setName(e.target.value)} />
<TextInput placeholder="cls_4f3a" mono />
<TextInput value={name} onChange={(e) => setName(e.target.value)} error aria-invalid />
<TextInput placeholder="user@example.com" type="email" />
```

### Gotchas

- Renders `type="text"` by default; a `type` prop overrides it (`email`, `password`, `search`).
- `error` is visual only. Set `aria-invalid` yourself; it is not added automatically.
- Forwards `ref` to the `<input>`.
- Wrap in `<Field>` for a label, hint and error message.
- On touch screens (`pointer: coarse`) the text is 16px, mono included, so iOS Safari doesn't zoom in on focus; with a mouse it is 14px (12px mono).

---

## TextArea

Multi-line text input with optional monospace font and error state.

```tsx
import { TextArea } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `mono` | `boolean` | `false` | Use JetBrains Mono, for code and identifiers |
| `error` | `boolean` | `false` | Rose border and focus ring |
| `...textareaProps` | | | Remaining props spread onto the `<textarea>` |

### Usage

```tsx
<TextArea placeholder="Enter notes…" rows={3} />
```

```tsx
<TextArea
  value={query}
  onChange={(e) => setQuery(e.target.value)}
  placeholder="SELECT * FROM entities"
  mono
  rows={4}
/>
```

### Gotchas

- `error` is visual only; set `aria-invalid` yourself.
- Forwards `ref` to the `<textarea>`.
- 16px on touch screens (`pointer: coarse`), as TextInput.

---

## NumberInput

Numeric input rendered as `<input type="number">`.

```tsx
import { NumberInput } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `mono` | `boolean` | `false` | Use JetBrains Mono, for tabular numbers |
| `error` | `boolean` | `false` | Rose border and focus ring |
| `...inputProps` | | | Remaining props (`min`, `max`, `step`, …) spread onto the `<input>` |

### Usage

```tsx
<NumberInput placeholder="0" />
```

```tsx
<NumberInput
  value={retries}
  onChange={(e) => setRetries(e.target.valueAsNumber)}
  step={1}
  min={0}
  max={10}
  mono
/>
```

### Gotchas

- `onChange` receives a native change event; the value is a string (`e.target.value`). Use `e.target.valueAsNumber` for a number (it is `NaN` when the field is empty).
- `min` / `max` only constrain the spinner and native validation; typed values are not clamped.
- 16px on touch screens (`pointer: coarse`), as TextInput.
- `error` is visual only; set `aria-invalid` yourself.

---

## Select

Custom dropdown (not a native `<select>`) with single and multi-select modes, compound item children, icons, descriptions, separators and section titles.

```tsx
import { Select } from '@tinkermonkey/heimdall-ui'
import type { DropdownPlacement } from '@tinkermonkey/heimdall-ui'
```

### Props

Single mode is the default. `value` / `defaultValue` / `onChange` apply only to single mode; `values` / `defaultValues` / `onValuesChange` apply only when `multiple` is set. The types reject mixing them.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `multiple` | `boolean` | `false` | Enable multi-select mode |
| `value` | `string` | — | Controlled value (single mode) |
| `defaultValue` | `string` | `''` | Initial value, uncontrolled (single mode) |
| `onChange` | `(value: string) => void` | — | Called with the picked value (single mode) |
| `values` | `string[]` | — | Controlled values (multi mode) |
| `defaultValues` | `string[]` | `[]` | Initial values, uncontrolled (multi mode) |
| `onValuesChange` | `(values: string[]) => void` | — | Called with the full selection (multi mode) |
| `placeholder` | `string` | `'Select…'` | Trigger text when nothing is selected |
| `error` | `boolean` | `false` | Rose border; sets `aria-invalid` on the trigger |
| `disabled` | `boolean` | `false` | Disable the trigger; panel cannot open |
| `id` | `string` | — | id on the trigger (pair with `Field htmlFor`, which names it) |
| `name` | `string` | — | Emits hidden inputs for native form submission |
| `className` | `string` | `''` | Extra class on the root `<div>` |
| `ariaLabel` | `string` | — | `aria-label` on the trigger (or pass `aria-label`) |
| `aria-describedby` | `string` | — | Set on the trigger, like `aria-labelledby`, `aria-errormessage` and the rest of `aria-*`. `role`, `aria-haspopup`, `aria-expanded` and `aria-controls` stay Select's own |
| `required` | `boolean` | `false` | Sets `aria-required` on the trigger (no native validation) |
| `onBlur` | `(event: FocusEvent) => void` | — | Focus leaving the Select (trigger and open panel); moving between trigger and panel does not call it |
| `onFocus` | `(event: FocusEvent) => void` | — | Focus entering the trigger from outside the Select |
| `children` | `ReactNode` | required | `Select.Item`, `Select.CheckboxItem`, etc. |
| `data-testid` | `string` | — | Test id on the root `<div>`; the trigger gets `<id>-trigger`, the panel `<id>-panel`, each item `<id>-item-<value>` |
| `placement` | `DropdownPlacement` | `'bottom-start'` | Panel side and edge alignment |
| `portal` | `boolean` | `true` | Render the panel in a portal on `document.body` (`position: fixed`); `false` renders it in place |
| `open` | `boolean` | — | Controlled open state: the caller decides whether the panel is open (a shortcut or a long-press can open it). A disabled Select stays closed |
| `defaultOpen` | `boolean` | `false` | Starting state when `open` is not given |
| `onOpenChange` | `(open: boolean) => void` | — | Called with the next state when the trigger, Escape, an outside click or a single-mode pick asks to open or close the panel, once per change; controlled, the panel waits for the new `open`. Not called for a change the caller made through `open` |

`DropdownPlacement` is `'bottom-start' | 'bottom-end' | 'top-start' | 'top-end'`: `top`/`bottom` is the side the panel opens to, `start`/`end` is the trigger edge it aligns with.

The trigger is a `<button role="combobox">` (the WAI-ARIA select-only combobox pattern) with `aria-haspopup="listbox"`, `aria-expanded` and `aria-controls` pointing at the listbox, which is what makes `aria-required`, `aria-invalid` and `aria-errormessage` valid on it. A combobox takes its name from `aria-label`, `aria-labelledby` or a `<label>` (`Field`'s `htmlFor` does it), never from the value it shows: always give a Select one. Find it with `getByRole('combobox')`, not `getByRole('button')`; `.select__trigger` and `<id>-trigger` are unchanged.

### Usage

```tsx
// Uncontrolled single select
<Select placeholder="Choose…" defaultValue="ok">
  <Select.Item value="ok">Healthy</Select.Item>
  <Select.Item value="warn">Warning</Select.Item>
  <Select.Item value="err">Failed</Select.Item>
</Select>
```

```tsx
// Controlled single select with icons, descriptions, sections and a disabled item
<Field label="Action" htmlFor="action-select">
  <Select
    id="action-select"
    value={action}
    onChange={setAction}
    placeholder="Choose action"
    placement="bottom-end"
  >
    <Select.SectionTitle>Recent</Select.SectionTitle>
    <Select.Item value="open" icon="folder" description="Open an existing project">
      Open project
    </Select.Item>
    <Select.Item value="recent" icon="clock">Recent</Select.Item>
    <Select.Separator />
    <Select.SectionTitle>Other</Select.SectionTitle>
    <Select.Item value="settings" icon="settings">Settings</Select.Item>
    <Select.Item value="archive" icon="hardDrive" disabled>Archive</Select.Item>
  </Select>
</Field>
```

```tsx
// Opened from outside: a keyboard shortcut, not just the trigger
const [open, setOpen] = useState(false)
useHotkey('g', () => setOpen(true))
<Select open={open} onOpenChange={setOpen} placeholder="Go to…" onChange={navigate}>
  <Select.Item value="graph">Graph</Select.Item>
  <Select.Item value="logs">Logs</Select.Item>
</Select>
```

```tsx
// Controlled multi select
<Select
  multiple
  values={domains}
  onValuesChange={setDomains}
  placeholder="No domains"
  name="domains"
>
  <Select.CheckboxItem value="life">life</Select.CheckboxItem>
  <Select.CheckboxItem value="physics">physics</Select.CheckboxItem>
  <Select.CheckboxItem value="chemistry" description="Includes materials">
    chemistry
  </Select.CheckboxItem>
</Select>
```

### Compound subcomponents

All subcomponents throw if rendered outside a `<Select>`.

#### Select.Item

Option row. Shows a trailing check when selected in single mode. Use in single mode.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `value` | `string` | required | Value reported on selection |
| `icon` | `IconName` | — | Leading icon (any key of `ICONS`) |
| `description` | `ReactNode` | — | Secondary line under the label |
| `disabled` | `boolean` | `false` | Not selectable; skipped by arrow keys |
| `className` | `string` | — | Extra class on the item row |
| `children` | `ReactNode` | required | Label; also shown in the trigger when selected |

#### Select.CheckboxItem

Option row with a leading checkbox. Use with `multiple`.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `value` | `string` | required | Value toggled on click |
| `description` | `ReactNode` | — | Secondary line under the label |
| `disabled` | `boolean` | `false` | Not selectable; skipped by arrow keys |
| `className` | `string` | — | Extra class on the item row |
| `children` | `ReactNode` | required | Label; also shown in the trigger when selected |

#### Select.Separator

Horizontal divider between groups of items. Takes no props.

#### Select.SectionTitle

Monospace uppercase eyebrow heading inside the panel.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `children` | `ReactNode` | required | Heading text (rendered uppercase) |

### Gotchas

- Not a native `<select>`: `onChange` receives the value string, not an event. Do not write `e.target.value`.
- Native `<option>` children do nothing. Use `Select.Item` / `Select.CheckboxItem`.
- Other HTML attributes are not spread; only the props listed above and `aria-*` are accepted, set on the trigger button. Items also accept `data-*` attributes, set on the item row (a `data-testid` there replaces the derived `<id>-item-<value>`).
- Single mode closes the panel on pick and cannot be cleared from the UI; re-picking the selected item fires `onChange` again with the same value. Provide an explicit "none" item if clearing is needed: `<Select.Item value="">None</Select.Item>` is a real choice, selected while the value is `''`, and its label shows in the trigger instead of the placeholder. Without such an item `''` still means nothing is selected and the placeholder shows.
- Multi mode keeps the panel open and toggles values. The trigger shows the first selected label plus `+N`.
- The trigger shows the selected item's `children`; a value with no matching item shows the raw value string.
- Controlled mode (`value` / `values` defined) ignores internal state; update it in the change handler or the selection will not move.
- `name` renders one `<input type="hidden">` per selected value, and nothing when the selection is empty.
- The `ref` is forwarded to the trigger `<button>`.
- Keyboard: ArrowUp/ArrowDown/Enter/Space on the trigger opens the panel; arrows, Home, End and Tab move between items; Escape or an outside click closes and returns focus to the trigger.
- By default the panel renders in a portal on `document.body` with `position: fixed` (`z-index: 1000`, above Modal and Drawer), so scroll containers and `overflow: hidden` ancestors don't clip it. It flips above or to the other edge when `placement` doesn't fit the viewport, and follows the trigger when any ancestor scrolls. The panel is always mounted (hidden while closed), so it sits in `document.body`, not inside the Select root: style it through `.select__panel`, not a descendant selector like `.my-form .dropdown-panel`. The trigger's `aria-controls` holds the panel's `id`; use it to find the panel in tests.
- `portal={false}` keeps the panel absolutely positioned inside the root, with no flip; an `overflow: hidden` ancestor clips it.

---

## TriState

Checkbox with three visual states: unchecked, indeterminate (dash) and checked. Used for select-all rows.

```tsx
import { TriState } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `indeterminate` | `boolean` | `false` | Show the dash state; sets `aria-checked="mixed"` |
| `...inputProps` | | | Remaining props spread onto the `<input type="checkbox">` (`type` is omitted) |

### Usage

```tsx
<TriState checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
```

```tsx
// Select-all checkbox over a list of rows
<label>
  <TriState
    checked={selectedIds.length === rowIds.length}
    indeterminate={selectedIds.length > 0 && selectedIds.length < rowIds.length}
    onChange={(e) => setSelectedIds(e.target.checked ? rowIds : [])}
    aria-label="Select all rows"
  />
</label>
```

### Gotchas

- `indeterminate` sets the native `input.indeterminate` DOM property in an effect; the dash is styled with `:indeterminate`.
- Clicking clears the native indeterminate flag, but the effect only re-applies it when the prop changes. Derive `indeterminate` from data (as above) or reset it in `onChange`, otherwise the dash and the prop disagree.
- `aria-checked` is computed (`mixed` when indeterminate, otherwise from `checked`); pass `aria-checked` to override.
- `type` cannot be changed. Forwards `ref` to the `<input>`.
- Renders no label text; wrap it in a `<label>` or pass `aria-label`. For a box with its label text, use `Checkbox`.

---

## Checkbox

A labelled checkbox. Draws TriState's box inside a `<label>`, so a click on the text toggles it. `checked` / `defaultChecked` / `onChange` are the native input's.

```tsx
import { Checkbox } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `label` | `React.ReactNode` | — | Text beside the box; clicking it toggles the checkbox. Without one, pass `aria-label` |
| `checked` | `boolean` | — | Controlled state; pair it with `onChange` |
| `defaultChecked` | `boolean` | — | Initial state when uncontrolled |
| `onChange` | `React.ChangeEventHandler<HTMLInputElement>` | — | Called with the native change event; read `event.target.checked` |
| `disabled` | `boolean` | `false` | Dims the box and the label and blocks clicks |
| `indeterminate` | `boolean` | `false` | Shows the dash; sets `aria-checked="mixed"` |
| `className` | `string` | — | Class names for the wrapping `<label>` |
| `...inputProps` | | | Remaining props spread onto the `<input type="checkbox">` (`name`, `value`, `id`, `aria-*`; `type` is omitted) |

### Usage

```tsx
<Checkbox label="Notify on failure" checked={notify} onChange={(e) => setNotify(e.target.checked)} />
```

```tsx
// Uncontrolled, in a form
<Checkbox name="archive" label="Archive after export" defaultChecked />
```

```tsx
// Select-all over a list of rows
<Checkbox
  label="Select all"
  checked={selectedIds.length === rowIds.length}
  indeterminate={selectedIds.length > 0 && selectedIds.length < rowIds.length}
  onChange={(e) => setSelectedIds(e.target.checked ? rowIds : [])}
/>
```

### Gotchas

- `onChange` takes the change event, as `TriState`, `TextInput` and the native input do, not the boolean; this keeps `name`, `value` and `form` working in a plain form.
- Derive `indeterminate` from data (as above). A click clears the native flag, and the prop is only re-applied when it changes.
- `className` styles the label; the input takes the rest of the props and the `ref`.
- `disabled` also stops the label's click.

---

## RadioGroup

A choose-one group of native `<input type="radio">` options in a `<fieldset>` with a `<legend>` (`role="radiogroup"`), each option drawn as a 14px round version of `TriState`'s box. The options share one `name`, so the browser does the keyboard work: Tab enters at the selected option (with none selected, at the first option, and Shift+Tab at the last), and the arrow keys move to the next enabled option and select it. Pill pickers stay `SegmentedControl`.

```tsx
import { RadioGroup, Radio } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `legend` | `React.ReactNode` | — | The group's visible name, drawn as the `<legend>`. Without one, pass `aria-label` |
| `value` | `string \| null` | — | The selected option's `value` (controlled); pair it with `onValueChange`. `null` is controlled with nothing selected; `undefined` is uncontrolled |
| `defaultValue` | `string` | — | Initial selection when uncontrolled |
| `onValueChange` | `(value: string) => void` | — | Called with the new value when the selection changes, by click or arrow key |
| `name` | `string` | generated | The inputs' shared `name`, so a plain form submits the choice |
| `error` | `React.ReactNode` | — | `true` draws the error state (rose borders, `aria-invalid`); any other content is shown under the options and linked with `aria-describedby` |
| `disabled` | `boolean` | `false` | Disables every option, through the `<fieldset>` |
| `orientation` | `'vertical' \| 'horizontal'` | `'vertical'` | Which way the options run |
| `variant` | `'default' \| 'card'` | `'default'` | `card` draws each option as a bordered card that selects on a click anywhere in it, with an amber border when selected |
| `children` | `React.ReactNode` | — | The `<Radio>` options |
| `...fieldsetProps` | | | Remaining props spread onto the `<fieldset>` (`className`, `aria-*`, `data-testid`) |

### Usage

```tsx
<RadioGroup legend="When a change conflicts" value={policy} onValueChange={setPolicy}>
  <Radio value="model" label="Keep the model's version" description="The plan's change is dropped." />
  <Radio value="plan" label="Take the plan's version" description="The model is overwritten on landing." />
  <Radio value="ask" label="Ask each time" disabled />
</RadioGroup>
```

```tsx
// Cards, with badges in the label; replaces a hand-made role="radio" list
<RadioGroup legend="Definition" variant="card" defaultValue="c1" onValueChange={pick}>
  <Radio value="c1" label={<>Candidate 1 <Chip>0.91</Chip></>} description="Any individual living thing." data-testid="def-c1" />
  <Radio value="c2" label={<>Candidate 2 <Chip>0.74</Chip></>} description="A form of life considered as an entity." data-testid="def-c2" />
</RadioGroup>
```

```tsx
// In a plain form, with an error
<RadioGroup legend="Density" name="density" orientation="horizontal" error={missing && 'Choose one.'}>
  <Radio value="compact" label="Compact" />
  <Radio value="roomy" label="Roomy" />
</RadioGroup>
```

### Gotchas

- `onValueChange` takes the option's `value`, not the event. Values are strings; a number needs converting at both ends.
- To clear a controlled group, set `value` to `null`, not `undefined`: `undefined` makes the group uncontrolled, and it then shows its own last state (or `defaultValue`) rather than an empty selection. Keep the state as `string | null`.
- There is no key handler: do not add arrow-key handling or a `tabIndex`, which would fight the browser's own group behaviour. The options must stay in one group for it to apply.
- `Radio` throws outside a `RadioGroup`; `type`, `name`, `checked`, `defaultChecked` and `onChange` are not Radio props, since the group owns them.
- `className` on a `Radio` styles its label; `data-testid` goes on the input, so `getByTestId(...).check()` and `toBeChecked()` work.
- `error` with a message links it to the group, not to a single option. A `Field` wrapper is not needed, and its `error` would not reach the radios.
- Disabling the group also blocks the label's click; one disabled option is skipped by Tab and the arrows. An ancestor `<fieldset disabled>` disables the options too, and the legend, the label and the card dim the same way as for the `disabled` prop (the CSS reads the input's and the group's `:disabled`).

---

## Radio

One option of a `RadioGroup`; it throws outside one. The group owns `type`, `name`, `checked`, `defaultChecked` and `onChange`. See `RadioGroup` above for usage and gotchas.

```tsx
import { Radio } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `value` | `string` | required | What the group's `value` becomes when this option is selected |
| `label` | `React.ReactNode` | — | The option's text; any content (badges, code). Clicking it selects. Without one, pass `aria-label` |
| `description` | `React.ReactNode` | — | A second line under the label; any content. Linked with `aria-describedby` |
| `disabled` | `boolean` | `false` | Disables this option; the arrow keys skip it |
| `className` | `string` | — | Class names for the wrapping `<label>` |
| `...inputProps` | | | Remaining props and the `ref` go onto the `<input type="radio">`: `data-testid`, `id`, `aria-*`, `onClick` (`type`, `name`, `checked` and `onChange` are the group's) |

---

## Field

Layout wrapper that adds a label, required marker, inline hint and error message around any input, and links them to it.

```tsx
import { Field } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `label` | `ReactNode` | — | Label above the input; omitted when empty |
| `htmlFor` | `string` | the child's `id`, else generated | The control's `id`, which the label points at |
| `required` | `boolean` | `false` | Rose asterisk after the label (hidden from assistive technology); sets `aria-required` on the control |
| `disabled` | `boolean` | `false` | Dims label, hint and error to 45% |
| `error` | `ReactNode` | — | Rose message below the input, announced politely; sets `aria-invalid` on the control |
| `errorId` | `string` | generated | `id` of the error element, which the control's `aria-describedby` names |
| `hint` | `ReactNode` | — | Secondary text right-aligned in the label row, outside the label; named by `aria-describedby` |
| `children` | `ReactNode` | required | The control. A single element child is linked; any other children are drawn as they are |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Usage

```tsx
// Labelled, described by the error and aria-invalid, with no other props
<Field label="Name" error="Required">
  <TextInput />
</Field>
```

```tsx
<Field label="Identifier" hint="Cannot be changed after creation" required error={idError}>
  <TextInput placeholder="cls_organism" mono error={Boolean(idError)} />
</Field>
```

### Gotchas

- Field gives its single element child `id`, `aria-describedby` (the hint, then the error), `aria-invalid` (with `error`) and `aria-required` (with `required`). It needs one element as `children`; the control (or a component that passes these props on to it) must take them. `TextInput`, `TextArea`, `NumberInput` and `Select` do.
- A prop the control sets itself wins (its own `id`, `aria-invalid={false}`), and its own `aria-describedby` is kept ahead of Field's. `htmlFor` and `errorId` override the generated ids.
- With several children, or a wrapper that hides the control, nothing is linked: pass `htmlFor` and `errorId` and wire `id` and `aria-describedby` on the control yourself.
- `disabled` only dims the text. Set `disabled` on the child input too.
- `error` on `Field` does not style the child; also pass `error` to the input.
- `hint` renders without a `label` too, in a row of its own.

---

## FilterDropdown

Compound dropdown for filter bars: a trigger with an eyebrow label and summary, and a panel of checkbox (multi) or radio (single) options.

```tsx
import { FilterDropdown } from '@tinkermonkey/heimdall-ui'
import type { DropdownPlacement } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `mode` | `'checkbox' \| 'radio'` | `'checkbox'` | Multi-select or single-select |
| `value` | `string[]` | — | Controlled selected values |
| `defaultValue` | `string[]` | `[]` | Initial values (uncontrolled) |
| `onChange` | `(selectedValues: string[]) => void` | — | Called with the full selection |
| `className` | `string` | `''` | Extra class on the root `<div>` |
| `placement` | `DropdownPlacement` | `'bottom-start'` | Panel side and edge alignment |
| `portal` | `boolean` | `true` | Render the panel in a portal on `document.body` (`position: fixed`); `false` renders it in place |
| `searchable` | `boolean` | `false` | Search input at the top of the panel that filters `Checkbox` and `Radio` options by label (see Search below) |
| `searchPlaceholder` | `string` | `'Search...'` | Placeholder of the search input |
| `searchAriaLabel` | `string` | `'Search options'` | Accessible name of the search input |
| `emptyMessage` | `string` | `'No options match.'` | Shown in the panel when no option matches |
| `open` | `boolean` | — | Controlled open state: the caller decides whether the panel is open |
| `defaultOpen` | `boolean` | `false` | Starting state when `open` is not given |
| `onOpenChange` | `(open: boolean) => void` | — | Called with the next state when the trigger, Escape, an outside click or a radio pick asks to open or close the panel, once per change; controlled, the panel waits for the new `open` |
| `children` | `ReactNode` | required | `FilterDropdown.Trigger` and `FilterDropdown.Panel` |

### Usage

```tsx
// Uncontrolled checkbox filter
<FilterDropdown defaultValue={['running']} onChange={setStatuses}>
  <FilterDropdown.Trigger
    label="Status"
    summary={statuses.length > 0 ? `${statuses.length} selected` : 'All'}
  />
  <FilterDropdown.Panel>
    <FilterDropdown.Section>
      <FilterDropdown.Checkbox value="running" label="running" />
      <FilterDropdown.Checkbox value="stopped" label="stopped" />
    </FilterDropdown.Section>
  </FilterDropdown.Panel>
</FilterDropdown>
```

```tsx
// Controlled radio filter with sections, right-aligned panel
<FilterDropdown
  mode="radio"
  value={nodeType ? [nodeType] : []}
  onChange={(values) => setNodeType(values[0] ?? null)}
  placement="bottom-end"
>
  <FilterDropdown.Trigger label="Node type" summary={nodeType ?? 'Any'} />
  <FilterDropdown.Panel style={{ minWidth: 240 }}>
    <FilterDropdown.Section title="Structural">
      <FilterDropdown.Radio value="graph" label="graph" description="Top-level graph node" />
      <FilterDropdown.Radio value="entity" label="entity" />
    </FilterDropdown.Section>
    <FilterDropdown.Section title="Links">
      <FilterDropdown.Radio value="relationship" label="relationship" />
      <FilterDropdown.Radio value="attribute" label="attribute" />
    </FilterDropdown.Section>
  </FilterDropdown.Panel>
</FilterDropdown>
```

### Search

Set `searchable` on a list too long to scroll. The panel gets a search input at the top; typing filters the `Checkbox` and `Radio` options by label.

```tsx
<FilterDropdown searchable searchAriaLabel="Search layers" value={layers} onChange={setLayers}>
  <FilterDropdown.Trigger label="Layers" summary={`${layers.length} selected`} />
  <FilterDropdown.Panel>
    <FilterDropdown.Section title="Model">
      {layerNames.map((name) => (
        <FilterDropdown.Checkbox key={name} value={name} label={name} />
      ))}
    </FilterDropdown.Section>
  </FilterDropdown.Panel>
</FilterDropdown>
```

- **Matching:** a case-insensitive substring of the label's text. A label that is an element uses the text inside it; one with no text falls back to `value`. `description` is not searched.
- **Filtered-out options keep their selection.** They are hidden, not deselected, and `onChange` still reports them. The trigger `summary` is yours, so count from your own state, not from what shows.
- **Sections** left with no matching option hide, title included. When nothing matches, the panel shows `emptyMessage`.
- **Keyboard:** the input takes focus when the panel opens. ArrowDown or Tab moves into the matches; ArrowUp or Shift+Tab on the first match returns to the input. Home and End move the caret while the input has focus. Escape closes the panel and returns focus to the trigger.
- **The query clears each time the panel closes.**
- **Roles:** a searchable panel is a `dialog` named by the trigger's `label`, with the `listbox` (checkbox mode) or `radiogroup` (radio mode) inside it, since a text input can't sit inside a listbox. The trigger's `aria-haspopup` is `dialog`. Give the input a name that says what it searches with `searchAriaLabel`.

### Compound subcomponents

All subcomponents throw if rendered outside a `<FilterDropdown>`.

#### FilterDropdown.Trigger

Button that toggles the panel. Shows an uppercase monospace eyebrow, the summary and a chevron.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `label` | `string` | required | Eyebrow text (rendered uppercase) |
| `summary` | `ReactNode` | required | Main trigger text, e.g. current selection |
| `...buttonProps` | | | Remaining props spread onto the `<button>`; `className` and `onClick` are ignored |

#### FilterDropdown.Panel

Floating panel holding the options. Hidden while closed.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `children` | `ReactNode` | required | `Section`, `Checkbox` or `Radio` rows |
| `...divProps` | | | Remaining props spread onto the panel `<div>`; `style` applies only while open |

#### FilterDropdown.Section

Group of options with an optional eyebrow title.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `title` | `string` | — | Eyebrow heading (rendered uppercase) |
| `children` | `ReactNode` | required | Option rows |

#### FilterDropdown.Checkbox

Toggleable option row for `mode="checkbox"`.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `value` | `string` | required | Value added to or removed from the selection |
| `label` | `ReactNode` | required | Row label |
| `description` | `ReactNode` | — | Secondary line under the label |

#### FilterDropdown.Radio

Single-choice option row for `mode="radio"`.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `value` | `string` | required | Value that replaces the selection |
| `label` | `ReactNode` | required | Row label |
| `description` | `ReactNode` | — | Secondary line under the label |

### Gotchas

- `Trigger` and `Panel` must both be rendered inside `FilterDropdown`; the panel positions against the root `<div>`.
- `summary` is not computed. Derive it from the selection yourself.
- Values are always `string[]`, also in radio mode (zero or one entry).
- Radio mode closes the panel on pick, and a picked radio cannot be cleared from the UI. Checkbox mode stays open until Escape or an outside click.
- Controlled mode (`value` defined) ignores internal state; update it in `onChange`.
- There is no `disabled` prop on the root; pass `disabled` to `FilterDropdown.Trigger`.
- Keyboard: arrows, Home, End and Tab move between rows once open; Escape closes and returns focus to the trigger. Opening is by click (or Enter/Space on the focused trigger button).
- By default `FilterDropdown.Panel` renders in a portal on `document.body` with `position: fixed` (`z-index: 1000`, 320px max height), so scroll containers and `overflow: hidden` ancestors don't clip it. It flips when `placement` doesn't fit the viewport and follows the trigger on scroll. Target it with `.filter-dropdown__panel` or a `className`, not a selector through the FilterDropdown root.
- `portal={false}` renders the panel absolutely positioned inside the root, with no flip.

---

## EntityPicker

Search-as-you-type combobox that lists entity results with optional domain chips. The parent owns the query and does the filtering.

```tsx
import { EntityPicker } from '@tinkermonkey/heimdall-ui'
import type { EntityPickerResult, DropdownPlacement } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `query` | `string` | required | Controlled search input value |
| `onQueryChange` | `(query: string) => void` | required | Called on every keystroke |
| `results` | `EntityPickerResult[]` | `[]` | Results to list, already filtered |
| `onSelect` | `(result: EntityPickerResult) => void` | required | Called when a result is picked |
| `onClear` | `() => void` | required | Called when the clear (×) button is clicked |
| `placeholder` | `string` | `'Search entities...'` | Input placeholder |
| `disabled` | `boolean` | `false` | Disable input and clear button |
| `inputId` | `string` | — | `id` on the `<input>` (pair with a label) |
| `placement` | `DropdownPlacement` | `'bottom-start'` | Results panel side and edge alignment |
| `portal` | `boolean` | `true` | Render the panel in a portal on `document.body` (`position: fixed`); `false` renders it in place |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Data types

```ts
interface EntityPickerResult {
  id: string
  label: string
  domain?: string
  domainColor?: StatusColor // 'emerald' | 'amber' | 'rose' | 'cyan' | 'violet' | 'neutral'
}
```

### Usage

```tsx
const [query, setQuery] = useState('')

<EntityPicker
  query={query}
  onQueryChange={setQuery}
  results={query ? entities.filter((e) => e.label.includes(query)) : []}
  onSelect={(e) => { setSelected(e); setQuery('') }}
  onClear={() => setQuery('')}
/>
```

```tsx
<Field label="Parent class" htmlFor="parent-class">
  <EntityPicker
    inputId="parent-class"
    query={query}
    onQueryChange={setQuery}
    results={results}
    onSelect={(e) => { setParent(e); setQuery(e.label) }}
    onClear={() => { setParent(null); setQuery('') }}
    placeholder="Search classes..."
    placement="top-start"
  />
</Field>
```

### Gotchas

- Fully controlled and does no filtering; supply filtered `results`. The picker does not display the selected entity — render it yourself, or set `query` to its label in `onSelect`.
- The panel renders only while open and `results` is non-empty. There is no built-in empty or loading state.
- The panel opens on typing, or on focus when `query` and `results` are both non-empty. It closes after a pick, on Escape and on outside click.
- `onSelect` does not change `query`; clear or replace it in the handler.
- The × button appears only while `query` is non-empty and the picker is enabled.
- Keyboard: ArrowUp/ArrowDown/Home/End move the active result (the first result is active by default); Enter picks it.
- A result's domain chip renders only when both `domain` and `domainColor` are set.
- The `ref` points to the root `<div>`, not the input.
- By default the results panel renders in a portal on `document.body` (`position: fixed`), flips when `placement` doesn't fit and follows the input on scroll. `portal={false}` renders it in place, where an `overflow: hidden` ancestor clips it.

---

## KeyValueEditor

Editable table of key/value rows with an optional datatype column and add/remove controls.

```tsx
import { KeyValueEditor } from '@tinkermonkey/heimdall-ui'
import type { KeyValueRow } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `rows` | `KeyValueRow[]` | required | Rows in display order |
| `onChange` | `(rows: KeyValueRow[]) => void` | required | Called with the full rows array on any edit |
| `datatypeColumn` | `boolean` | `false` | Show a datatype `Select` column |
| `datatypes` | `string[]` | `['string', 'number', 'boolean']` | Datatype options |
| `disabled` | `boolean` | `false` | Disable inputs, remove and add buttons |
| `keyPlaceholder` | `string` | `'Key'` | Placeholder for key inputs |
| `valuePlaceholder` | `string` | `'Value'` | Placeholder for value inputs |
| `addLabel` | `string` | `'Add row'` | Add button label |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Data types

```ts
interface KeyValueRow {
  id: string
  key: string
  value: string
  datatype?: string
}
```

### Usage

```tsx
const [rows, setRows] = useState<KeyValueRow[]>([
  { id: 'env', key: 'environment', value: 'production' },
])

<KeyValueEditor rows={rows} onChange={setRows} />
```

```tsx
<KeyValueEditor
  rows={rows}
  onChange={setRows}
  datatypeColumn
  datatypes={['string', 'number', 'boolean', 'array']}
  keyPlaceholder="attribute_name"
  addLabel="Add attribute"
/>
```

### Gotchas

- Fully controlled. `onChange` receives the whole array; replace state with it.
- Values are always strings, whatever the datatype; parse them yourself.
- Added rows get a generated `id` (opaque, not sequential), empty key and value, and `datatype: 'string'` when `datatypeColumn` is on.
- A row with no `datatype` shows `string` in the datatype column but stays `undefined` in data until changed.
- Column headers are fixed (`Key`, `Value`, `Type`); the placeholder props do not change them.
- No validation: empty and duplicate keys are allowed. `id` must be unique per row (used as the React key).

---

## OrderedList

Ranked list with move-up / move-down buttons and an optional star marker on a primary item.

```tsx
import { OrderedList } from '@tinkermonkey/heimdall-ui'
import type { OrderedItem } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `items` | `OrderedItem[]` | required | Items in rank order |
| `onChange` | `(items: OrderedItem[]) => void` | required | Called with the reordered array |
| `primaryItemId` | `string` | — | Item id that gets the star badge |
| `disabled` | `boolean` | `false` | Disable all move buttons |
| `...divProps` | | | Remaining props spread onto the root `<div role="list">` |

### Data types

```ts
interface OrderedItem {
  id: string
  label: string
}
```

### Usage

```tsx
const [items, setItems] = useState<OrderedItem[]>([
  { id: 'src_primary', label: 'src_primary' },
  { id: 'src_mirror', label: 'src_mirror' },
  { id: 'src_archive', label: 'src_archive' },
])

<OrderedList items={items} onChange={setItems} />
```

```tsx
// First item is primary; the star follows whichever item is on top
<OrderedList items={items} onChange={setItems} primaryItemId={items[0]?.id} />
```

### Gotchas

- Reordering is by buttons only (one step per click); there is no drag and drop.
- Fully controlled. `onChange` receives a new array; replace state with it.
- `primaryItemId` is visual only and tied to an id, not a position. Pass `items[0]?.id` for "top item is primary".
- The first item's up button and the last item's down button are always disabled.
- `label` is a plain string; there is no slot for custom row content.

---

## RelationshipBuilder

Three-column form (Source / Predicate / Target) composing two `EntityPicker`s and a `Select` into one relationship value.

```tsx
import { RelationshipBuilder } from '@tinkermonkey/heimdall-ui'
import type { RelationshipBuilderValue, EntityPickerResult } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `value` | `RelationshipBuilderValue` | required | Controlled source, predicate and target |
| `onChange` | `(value: RelationshipBuilderValue) => void` | required | Called with the next full value |
| `sourceQuery` | `string` | required | Source picker search text |
| `onSourceQueryChange` | `(query: string) => void` | required | Source picker input handler |
| `targetQuery` | `string` | required | Target picker search text |
| `onTargetQueryChange` | `(query: string) => void` | required | Target picker input handler |
| `sourceResults` | `EntityPickerResult[]` | `[]` | Filtered source results |
| `targetResults` | `EntityPickerResult[]` | `[]` | Filtered target results |
| `predicates` | `string[]` | `['contains', 'relates to', 'depends on', 'is used by']` | Predicate options |
| `onSourceClear` | `() => void` | required | Source picker × clicked |
| `onTargetClear` | `() => void` | required | Target picker × clicked |
| `disabled` | `boolean` | `false` | Disable both pickers and the predicate select |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Data types

```ts
interface RelationshipBuilderValue {
  source?: EntityPickerResult
  predicate: string
  target?: EntityPickerResult
}
```

### Usage

```tsx
const [value, setValue] = useState<RelationshipBuilderValue>({ predicate: 'contains' })
const [sourceQuery, setSourceQuery] = useState('')
const [targetQuery, setTargetQuery] = useState('')

const match = (q: string) =>
  q ? entities.filter((e) => e.label.toLowerCase().includes(q.toLowerCase())) : []

<RelationshipBuilder
  value={value}
  onChange={setValue}
  sourceQuery={sourceQuery}
  onSourceQueryChange={setSourceQuery}
  targetQuery={targetQuery}
  onTargetQueryChange={setTargetQuery}
  sourceResults={match(sourceQuery)}
  targetResults={match(targetQuery)}
  onSourceClear={() => { setSourceQuery(''); setValue({ ...value, source: undefined }) }}
  onTargetClear={() => { setTargetQuery(''); setValue({ ...value, target: undefined }) }}
/>
```

```tsx
<RelationshipBuilder
  value={value}
  onChange={setValue}
  sourceQuery={sourceQuery}
  onSourceQueryChange={setSourceQuery}
  targetQuery={targetQuery}
  onTargetQueryChange={setTargetQuery}
  sourceResults={match(sourceQuery)}
  targetResults={match(targetQuery)}
  predicates={['contains', 'relates to', 'depends on', 'is used by', 'owns']}
  onSourceClear={() => setSourceQuery('')}
  onTargetClear={() => setTargetQuery('')}
  disabled={saving}
/>
```

### Gotchas

- Three pieces of state are yours: `value`, `sourceQuery` and `targetQuery`. Results are filtered by you.
- Picking a result calls `onChange` with the new entity, then calls `onSourceQueryChange('')` / `onTargetQueryChange('')`.
- The × button only appears while a query is non-empty, so `onSourceClear` / `onTargetClear` fire while searching, not after a pick. The component never clears a selected entity itself; provide a separate control (or clear in the clear handler, as above) if users need to remove a selection.
- The selected entity is shown under its picker as domain text plus label; `domainColor` is not used there.
- Column labels (`Source`, `Predicate`, `Target`) and picker placeholders are fixed.
- `predicate` should be one of `predicates`; an empty string shows the `Select relation type...` placeholder.
- Layout is a fixed three-column grid with no responsive collapse; give it enough width.
