---
name: heimdall-overlays
description: Heimdall component guide for Overlays: Modal, ConfirmDialog, Toast, ToastProvider, Tooltip, Popover, CommandPalette, WorkspaceSwitcherDialog, Drawer, Lightbox
---

Import all components from `@tinkermonkey/heimdall-ui`. Import the CSS once at your app entry point:

```tsx
import '@tinkermonkey/heimdall-ui/css'
```

Modal, ConfirmDialog, CommandPalette, WorkspaceSwitcherDialog, Drawer and Lightbox render in a portal on `document.body` (in the fullscreen element, or a maximized `GraphCanvas`, when opened from inside one), so an ancestor's `transform`, `filter`, `contain` or stacking context can't trap them, and one opened from a sticky shell slot is above the shell chrome. Open overlays stack in the order they opened (Modal and Drawer from z-index 200, CommandPalette from 1000), and a click inside one counts as inside the component that rendered it (`containsAcrossPortals`), so a Popover that opened a Modal stays open. Tooltip renders its card in a portal too (z-index 2000, above dropdown panels and the CommandPalette, placed from the trigger's rect), so an `overflow` ancestor doesn't clip it; `portal={false}` keeps it inline. Popover positions absolutely inside its own wrapper, so an ancestor with `overflow: hidden` or `overflow: auto` clips it; a Popover panel sits below the overlays (z-index 190).

Modal, ConfirmDialog, Toast, CommandPalette, WorkspaceSwitcherDialog and Drawer take their open state as `open` (Lightbox is new and takes only `open`). The `isOpen` alias that 0.26.0 deprecated was removed in 0.27.0: pass `open`.

For a non-modal side panel that leaves the page interactive, use `DetailDrawer` (documented in the `heimdall-graph` skill) instead of `Drawer`.

## Modal

General-purpose dialog with header, body, footer, and optional hint strip.

```tsx
import { Modal } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `open` | `boolean` | required | Renders the modal when true |
| `onClose` | `() => void` | required | Called on Escape, backdrop click, or close button |
| `dismissible` | `boolean` | `true` | When `false`, Escape and a backdrop click do nothing and the close button stays, dimmed and disabled |
| `initialFocus` | `string` | — | A CSS selector, resolved inside the dialog, for the element that takes focus on open (e.g. `'input[name="email"]'`). Left out, or when nothing matches or the match is disabled, the first focusable element takes it |
| `title` | `string` | — | Header title; header renders only when set |
| `subtitle` | `string` | — | Secondary line below title |
| `children` | `ReactNode` | required | Modal body |
| `footer` | `ReactNode` | — | Footer row, typically action buttons |
| `hintFooter` | `string` | — | Monospace hint strip below footer |
| `size` | `ModalSize` (`'sm' \| 'md' \| 'lg' \| 'xl'`) | `'md'` | Width: 360 / 480 / 640 / 820px |
| `...divProps` | | | Remaining props spread onto the `role="dialog"` `<div>` |

### Usage

```tsx
<Modal open={open} onClose={() => setOpen(false)} title="Create class">
  <p>Modal body content.</p>
</Modal>
```

```tsx
<Modal
  open={open}
  onClose={() => setOpen(false)}
  title="Import data"
  subtitle="428 individuals · last synced 2m ago"
  size="lg"
  footer={
    <>
      <span style={{ flex: 1 }} />
      <Button variant="ghost" size="sm" onClick={() => setOpen(false)}>Cancel</Button>
      <Button variant="primary" size="sm" onClick={handleImport}>Import</Button>
    </>
  }
  hintFooter="↵ confirm  esc close"
>
  <Field label="Source">
    <TextInput placeholder="s3://bucket/path" mono />
  </Field>
</Modal>
```

### Gotchas

- Fully controlled: the modal never closes itself. Every close path calls `onClose`; you set `open` to false.
- Returns `null` when closed, so body state (form inputs) resets on every open.
- The header, including the close button, renders only when `title` is set. Without `title` the only close paths are Escape and backdrop click.
- On open, focus moves to the first focusable element. With a `title`, that is the header close button, not the first form field. Focus returns to the previously focused element on close.
- Tab is trapped inside the dialog and body scroll is locked while open.
- Focus goes to the first focusable element when the dialog opens (the close button, whenever `title` is set) and returns to the element that opened it on close. Set `initialFocus` to a selector to start somewhere else, such as the first field of a form; it is a selector, not a ref, so it works for a control inside a child component. `useFocusTrap` takes the same selector as its `initialFocus` option.
- Backdrop click closes only when the click lands on the backdrop itself, not on the dialog.
- `dismissible={false}` is for a dialog whose action is running (`ConfirmDialog` sets it for `loading`). It stops the user's close paths only: `onClose` is still yours to call, and it still holds its place in the Escape order, so Escape never reaches an overlay under it. The close button needs `title`, like any header.
- Escape closes only the topmost open overlay. Modal, ConfirmDialog and Drawer share one stack ordered by when they opened, so a Modal over a Drawer (or two modals) closes one at a time on Escape. `Lightbox`, a visible Tooltip (an uncontrolled one, or a controlled one with `onOpenChange`), a drawn Popover panel, an open dropdown panel, an open `CommandPalette`, `MapCanvas`'s pin popover and `GraphCanvas`'s maximized view are on the stack too, so Escape closes the topmost of them first and the overlay under it next. `DetailDrawer` is not. The stack listens on `document`, so a handler on an ancestor that calls `stopPropagation()` on Escape runs first and keeps the key from the overlay; an ancestor or document handler that does not stop it sees the Escape that closes a Popover too. An Escape pressed during an IME composition (`isComposing`) is the composition's: the stack, `GraphCanvas`'s own Escape handler and `CommandPalette`'s Enter, ArrowUp and ArrowDown leave it alone. (Inside a `GraphCanvas` popover the canvas's pan/zoom key handler still sees every key, so an arrow or `-` typed in a popover field is not left to the field.) `GraphCanvas` handles an Escape inside the canvas itself: it closes the open popover or clears a lane selection and stops propagation, so the stack never sees that one. An Escape in the canvas with nothing to close reaches the stack and leaves the maximized view.
- The footer is a left-aligned flex row with an 8px gap. Add a `flex: 1` spacer (as above) to right-align buttons.
- The dialog caps at `90%` width and `90vh` height and scrolls internally (`overflow: auto`), which also clips a Popover inside it (a Tooltip's card is portalled, so it is not clipped).

---

## ConfirmDialog

Two-button confirmation built on `Modal`. Defaults to the `danger` variant.

```tsx
import { ConfirmDialog } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `open` | `boolean` | required | Renders the dialog when true |
| `onClose` | `() => void` | required | Cancel button, Escape, backdrop, close button |
| `onConfirm` | `() => void` | required | Confirm button handler |
| `title` | `string` | — | Dialog title; header renders only when set |
| `subtitle` | `string` | — | Secondary line below title |
| `message` | `ReactNode` | required | Consequence description |
| `confirmLabel` | `string` | `'Confirm'` | Confirm button text |
| `cancelLabel` | `string` | `'Cancel'` | Cancel button text |
| `variant` | `ConfirmDialogVariant` (`'primary' \| 'danger'`) | `'danger'` | Confirm button variant |
| `loading` | `boolean` | `false` | The action is running: both buttons off, spinner on Confirm, `aria-busy`, and the dialog cannot be closed (Escape, backdrop and × do nothing) |
| `confirmDisabled` | `boolean` | `false` | Keeps Confirm off; Cancel still works |
| `confirmText` | `string` | — | Adds a "Type `<text>` to confirm" mono input; Confirm and Enter wait until it matches exactly (case and spaces count). Cleared when the dialog closes |
| `...divProps` | | | Remaining props spread onto the dialog `<div role="dialog">` through Modal (`data-testid`, `className`, `aria-*`) |

### Usage

```tsx
<ConfirmDialog
  open={open}
  onClose={() => setOpen(false)}
  onConfirm={() => { deleteClass('cls_organism'); setOpen(false) }}
  title="Delete class"
  message={<>Delete <code>cls_organism</code>? 47 individuals will be unlinked.</>}
  confirmLabel="Delete"
/>
```

```tsx
<ConfirmDialog
  open={open}
  onClose={() => setOpen(false)}
  onConfirm={() => { deploy(); setOpen(false) }}
  title="Deploy to production"
  subtitle="svc_ingest · build 4f3a"
  message="Active connections will restart."
  confirmLabel="Deploy"
  cancelLabel="Keep current"
  variant="primary"
/>
```

A typed confirmation that shows progress while the app works:

```tsx
const [deleting, setDeleting] = useState(false)

<ConfirmDialog
  open={open}
  loading={deleting}
  onClose={() => setOpen(false)}
  onConfirm={async () => {
    setDeleting(true)
    await deleteClass('cls_organism')
    setDeleting(false)
    setOpen(false)
  }}
  title="Delete class"
  message={<>Delete <code>cls_organism</code>? 47 individuals will be unlinked.</>}
  confirmLabel="Delete"
  confirmText="cls_organism"
/>
```

### Gotchas

- `onConfirm` does not close the dialog. Set `open` to false inside the handler.
- The app owns the async work. Set `loading` when `onConfirm` starts it and clear it (or close the dialog) when it ends; while `loading` nothing the user does closes the dialog.
- `confirmText` is matched exactly, so ask for an identifier (`cls_organism`), not a sentence. An empty string gates nothing. The input and its label are the dialog's own; there is no prop for the label text.
- `onClose` covers Cancel, Escape, backdrop click and the header close button; it does not close by itself either.
- Inherits Modal behavior: focus trap, scroll lock, and initial focus on the header close button. With `confirmText` focus starts in the typed input instead; a `initialFocus` selector of your own wins. When `loading` starts while focus is in the input, focus moves to Confirm.
- Remaining props (`data-testid`, `className`, `style`, `aria-*`) go to the dialog `<div role="dialog">`, as on Modal.

---

## Toast

Single dismissible notification with optional auto-dismiss. Does not position itself.

```tsx
import { Toast } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `open` | `boolean` | required | Renders the toast when true |
| `onClose` | `() => void` | required | Called on auto-dismiss or dismiss button |
| `title` | `string` | — | Primary message |
| `subtitle` | `string` | — | Secondary detail |
| `variant` | `ToastVariant` (`'success' \| 'error' \| 'warning' \| 'info'`) | `'info'` | Icon, color and ARIA role preset |
| `icon` | `IconName` | — | Overrides the variant icon |
| `duration` | `number` | `4000` | Auto-dismiss delay in ms; `0` disables |
| `action` | `ToastAction` (`{ label: string; onClick: () => void }`) | — | One text button under the message. It does not dismiss the toast; close it from `onClick` |
| `pauseOnInteraction` | `boolean` | `true` | Pauses the auto-dismiss timer while the pointer is over the toast or focus is inside it; it resumes with the time left |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Usage

```tsx
<Toast
  open={toastOpen}
  onClose={() => setToastOpen(false)}
  title="Pipeline complete"
  variant="success"
  style={{ position: 'fixed', bottom: 24, right: 24 }}
/>
```

```tsx
// Stacked toasts: fixed container, error stays until dismissed
<div style={{ position: 'fixed', bottom: 24, right: 24, display: 'flex', flexDirection: 'column', gap: 8, zIndex: 300 }}>
  <Toast
    open={syncFailed}
    onClose={closeSyncToast}
    title="Sync failed"
    subtitle="svc_ingest timed out after 30s."
    variant="error"
    duration={0}
  />
  <Toast
    open={pulling}
    onClose={closePullToast}
    title="Pulling image"
    subtitle="registry/svc_ingest:4f3a"
    icon="download"
  />
</div>
```

```tsx
// An action: undo, then close
<Toast
  open={deleted}
  onClose={() => setDeleted(false)}
  title="Deleted cls_organism"
  subtitle="47 individuals were unlinked."
  action={{ label: 'Undo', onClick: () => { restore(); setDeleted(false) } }}
/>
```

### Gotchas

- Position it yourself: the root is `position: relative` with `max-width: 400px`. Pass `style` for one toast, or wrap several in a fixed flex column.
- Variant icons: success `check`, error `x`, warning `alert`, info `info`. Colors: emerald, rose, amber, cyan.
- `error` and `warning` render `role="alert"` with `aria-live="assertive"`; the others `role="status"` with `aria-live="polite"`. (Inside a `ToastProvider` only `error` is assertive.)
- The slide-in is off under `prefers-reduced-motion`.
- The timer reads the latest `onClose`, so an inline arrow does not restart it. It restarts when `open` or `duration` changes.
- Hover or focus pauses the timer (`pauseOnInteraction`); moving the pointer out, or focus out of the toast, resumes it with the time that was left, not a full `duration`. Pass `pauseOnInteraction={false}` for the old behaviour. A pointer click on the action also leaves focus inside the toast, so it stays paused until focus moves; a toast with an action is best given a longer `duration` or `duration={0}` with the caller closing it, since a keyboard user may not reach the action in 4 seconds.
- `duration={0}` keeps the toast open until the dismiss button is clicked. The dismiss button always renders.
- `Toast` has no queue and does not position itself. To show several, wrap the app in `ToastProvider` and call `useToast()` (below).

---

## ToastProvider

Stacks an app's toasts. Wrap the app once; any component under it shows and dismisses toasts with `useToast()`. Each toast is a `Toast`, so its action slot and pause on hover or focus work as they do alone, and the plain `Toast` still works without a provider.

```tsx
import { ToastProvider, useToast } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `children` | `ReactNode` | — | The app |

### useToast()

Returns a stable `{ toast, dismiss }` (it does not change when toasts come and go, so a component that calls it does not re-render for them). It throws outside a `ToastProvider`.

| Member | Type | Description |
| ------ | ---- | ----------- |
| `toast` | `(options: ToastOptions) => string` | Shows a toast at the bottom of the stack and returns its id |
| `dismiss` | `(id: string) => void` | Removes that toast; an id that is gone already does nothing |

`ToastOptions`:

| Option | Type | Default | Description |
| ------ | ---- | ------- | ----------- |
| `variant` | `ToastVariant` (`'success' \| 'error' \| 'warning' \| 'info'`) | `'info'` | Icon and color |
| `title` | `string` | — | Primary message |
| `subtitle` | `string` | — | Secondary detail |
| `duration` | `number` | see below | Milliseconds before it closes; `0` keeps it until dismissed. An explicit value always wins |
| `action` | `ToastAction` (`{ label: string; onClick: () => void }`) | — | One text button under the message. It does not dismiss the toast; call `dismiss(id)` |

Default `duration`: 4000; `error` stays until dismissed (`0`); a toast with an `action` lasts 8000 and pauses while hovered or focused.

### Usage

```tsx
// Once, at the app root
<ToastProvider>
  <App />
</ToastProvider>

// Anywhere below it
function SaveButton() {
  const { toast, dismiss } = useToast()
  const save = async () => {
    try {
      await saveClass()
      toast({ variant: 'success', title: 'Class saved', subtitle: 'cls_organism' })
    } catch {
      toast({ variant: 'error', title: 'Save failed', subtitle: 'svc_ingest timed out after 30s.' })
    }
  }
  const remove = () => {
    const id = toast({
      title: 'Deleted cls_organism',
      subtitle: '47 individuals were unlinked.',
      action: { label: 'Undo', onClick: () => { restore(); dismiss(id) } },
    })
  }
  return <Button onClick={save}>Save</Button>
}
```

### Gotchas

- The viewport is a `role="region"` named "Notifications", fixed bottom-right (24px in, `z-index: 300`) and 380px wide, with the newest toast at the bottom. At 640px and narrower it runs the width of the screen, 12px in. Each offset adds `env(safe-area-inset-*)` (0 unless the page sets `viewport-fit=cover`), so on a notched phone the stack stays clear of the home indicator: do not add safe-area padding around the provider. The empty viewport does not catch clicks.
- Announcements: each toast is its own live region, polite (`role="status"`) and assertive (`role="alert"`) for `error` only. A `warning` is polite here, unlike a bare `Toast`.
- Focus is never moved to a toast. A keyboard user reaches the action and the dismiss button by tabbing, and the timer pauses while focus is inside.
- Each toast times itself from when it was shown. An `error` with an `action` also stays until dismissed.
- There is no maximum stack, de-duplication, promise helper or other corner. Call `dismiss(id)` to cap the stack yourself.
- `ToastProvider` renders inline beside its children; put it at the app root, outside any element with a `transform`, `filter` or `contain`, which would turn the fixed viewport into one relative to that element.

---

## Tooltip

Short hover/focus hint attached to a single child element. The card renders in a portal on `document.body` by default, so an `overflow: hidden` ancestor can't clip it. The pointer can move onto the card, the card stays while keyboard focus that arrived on the trigger is still there, it can be pressed and its text selected, Escape hides it without moving focus, and the trigger's own `aria-describedby` is kept (WCAG 1.4.13). `onOpenChange` reports every show and dismissal, and lets an app that holds `open` close the tooltip on Escape.

```tsx
import { Tooltip } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `content` | `ReactNode` | required | Tooltip body; `null`/`undefined` shows nothing |
| `children` | `ReactElement` | required | Single trigger element |
| `placement` | `TooltipPlacement` (`'top' \| 'bottom' \| 'left' \| 'right'`) | `'top'` | Preferred side; flips to a side with room and stays inside the viewport |
| `delay` | `number` | `200` | Show delay in ms (uncontrolled only) |
| `offset` | `number` | `6` | Gap between trigger and tooltip in px |
| `className` | `string` | `''` | Extra class on the tooltip card |
| `portal` | `boolean` | `true` | Render the card in a portal on `document.body` (`position: fixed`); `false` keeps the inline card, positioned with CSS and clipped by an `overflow` ancestor |
| `ref` | `Ref<HTMLSpanElement>` | — | Forwarded to the `.tooltip-wrapper` span (always mounted; the card exists only while shown) |
| `...rest` | `HTMLAttributes<HTMLDivElement>` | — | `data-testid`, `aria-*`, `style` and handlers (not `onPointerEnter` / `onPointerLeave`) go on the card, which has `role="tooltip"` |
| `disabled` | `boolean` | `false` | Suppresses the tooltip |
| `open` | `boolean` | — | Controlled visibility. With no `onOpenChange` it ignores hover, focus and Escape and is not on the Escape stack; with it, hover, focus, pointer leave (not while keyboard focus that arrived on the trigger is still there), blur and Escape ask the app to change `open` |
| `defaultOpen` | `boolean` | `false` | Whether an uncontrolled tooltip starts shown; `open` wins when both are given |
| `onOpenChange` | `(open: boolean) => void` | — | Called with the next visibility on every show and dismissal: the delayed hover or focus show, pointer leave (not while keyboard focus that arrived on the trigger is still there), blur, Escape, and `disabled` turning on while shown. Not called for the state it is already in |
| `id` | `string` | auto (`useId`) | Tooltip element id |

### Usage

```tsx
<Tooltip content="Reload schema">
  <Button variant="ghost" size="sm" aria-label="Reload schema">
    <Icon name="reload" size={14} />
  </Button>
</Tooltip>
```

```tsx
<Tooltip
  content={<><code>cls_4f3a</code> · 47 individuals</>}
  placement="right"
  delay={0}
  offset={10}
  disabled={!showHints}
>
  <span className="font-mono">life.organism</span>
</Tooltip>

// Controlled: visibility follows `open` only
<Tooltip content="Unsaved changes" open={isDirty} placement="bottom">
  <Button variant="primary" size="sm">Save</Button>
</Tooltip>

// Controlled with onOpenChange: Escape, pointer leave (not while keyboard focus that arrived on the trigger is still there) and blur ask you to close it; hover and focus ask you to open it
const [hint, setHint] = useState(true)
<Tooltip content="Unlinks 47 individuals." open={hint} onOpenChange={setHint}>
  <Button variant="danger" size="sm">Delete class</Button>
</Tooltip>
```

### Gotchas

- Wraps `children` in an inline-flex `<span class="tooltip-wrapper">` that listens for pointer enter/leave and focus/blur. A block-level child no longer stretches to full width. `ref` is that span's (not the card's); `data-testid` and the other rest props are the card's.
- `children` must be a single React element. While the tooltip is visible it gets `aria-describedby`: its own value is kept and the tooltip's id is appended (`"hint tooltip-id"`), then it goes back to what it was.
- The card is portalled by default: `position: fixed`, `z-index: 2000` (above Select and other dropdown panels, a CommandPalette and a Modal), `max-width: 240px`, on `document.body` (inside a fullscreen element, or a `[data-overlay-root]` such as a maximized `GraphCanvas`, when the trigger is in one). It is placed by `computeTooltipPosition`: the preferred side, else the opposite or a perpendicular side with room, then clamped into the viewport; it follows the trigger on scroll (any ancestor) and resize. In tests the card is under `document.body`, not under the wrapper.
- `portal={false}` keeps the card inside the wrapper (`position: absolute`, `z-index: 300`), as before: ancestors with `overflow: hidden` or `auto` clip it, and edge handling only flips to the opposite side.
- A click on the portalled card counts as inside whatever holds the trigger (`containsAcrossPortals`), so it doesn't close a Popover or dropdown panel the Tooltip sits in. Escape hides the card and leaves focus where it was. It joins the overlay Escape stack, so inside a Modal the first Escape hides the tooltip and the second closes the Modal. It shows again when the pointer or focus enters the trigger again. A controlled tooltip (`open`) is on that stack only while it is shown and has `onOpenChange`: Escape then calls `onOpenChange(false)` and the tooltip stays until you set `open`. With `open` and no `onOpenChange` it is off the stack, Escape does not hide it and goes to the overlay under it.
- The pointer can move onto the card: it hides 100ms after the pointer leaves the trigger and the card, and a move onto the card (or back) cancels that. While keyboard focus that arrived on the trigger is still there (`:focus-visible`: a Tab, or a script after the keyboard) the pointer leaving does not hide it; blur, Escape, `disabled` and the app setting `open` to false do, and after Escape a later hover shows the card again and the pointer leaving hides it as usual. The focus a mouse click gives a button is not keyboard focus, so after a click the pointer leaving hides it as before; so does focus on something else. A click into a text field is keyboard focus to `:focus-visible`, so a tooltip around a field holds after one. A controlled tooltip with `onOpenChange` is not asked to close by a pointer leave while that focus holds. Focus leaving hides it at once, unless it moves into the card or within the wrapper, or the blur comes from a press on the card (its text or a link in it), so the card can be pressed and selected while the trigger holds focus. The card's own focus leaving for elsewhere hides it.
- With `open` set and no `onOpenChange`, `delay` has no effect and hover, focus and Escape are ignored; drive `open` from your own state. With `onOpenChange`, `delay` applies to the request to open.
- `aria-describedby` is added to the trigger only while the card is in the document, so a server-rendered portalled tooltip (`open`, or `defaultOpen`) renders none until the client draws the card.
- The card uses shell colors (dark) in both canvas modes.
- Not for interactive content: a link in the card can be pressed, but the card is portalled to the end of the body, not next to the trigger in the tab order, and hides when the pointer and focus leave. Use Popover for content a user works in.

---

## Popover

Click-to-open non-modal panel anchored to a trigger. Compound component: `Popover` + `Popover.Trigger` + `Popover.Panel`.

```tsx
import { Popover } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `children` | `ReactNode` | required | `Popover.Trigger` and `Popover.Panel` |
| `placement` | `PopoverPlacement` (`'top' \| 'bottom' \| 'left' \| 'right'`) | `'bottom'` | Preferred side; flips at viewport edge |
| `align` | `PopoverAlign` (`'start' \| 'center' \| 'end'`) | `'center'` | Which trigger edge the panel lines up with: `start` = left edge (top for `left`/`right`), `end` = right edge (bottom). A start or end panel that would leave the viewport swaps to the other edge |
| `offset` | `number` | `8` | Gap between trigger and panel in px |
| `open` | `boolean` | — | Controlled open state; requires `onOpenChange` |
| `onOpenChange` | `(open: boolean) => void` | — | Open-state change handler; required with `open` |
| `disableOutsideClick` | `boolean` | `false` | Keep open on outside mousedown |
| `panelId` | `string` | auto (`useId`) | Panel element id |
| `autoFocus` | `boolean` | `false` | Focus first focusable panel element on open |

### Usage

```tsx
<Popover>
  <Popover.Trigger>
    <Button variant="secondary" size="sm">Details</Button>
  </Popover.Trigger>
  <Popover.Panel aria-label="Class details">
    <div style={{ padding: 12 }}>
      <code>cls_organism</code> · 47 individuals
    </div>
  </Popover.Panel>
</Popover>
```

```tsx
// A trigger at the right end of a column: the panel opens leftward from it, inside the column
<Popover placement="bottom" align="end">
  <Popover.Trigger>
    <Button variant="secondary" size="sm">Change</Button>
  </Popover.Trigger>
  <Popover.Panel aria-label="Pick a base">…</Popover.Panel>
</Popover>
```

```tsx
const [open, setOpen] = useState(false)

<Popover open={open} onOpenChange={setOpen} placement="right" offset={12} autoFocus>
  <Popover.Trigger>
    <Button variant="ghost" size="sm" aria-label="Rename class">
      <Icon name="edit" size={14} />
    </Button>
  </Popover.Trigger>
  <Popover.Panel aria-labelledby="rename-title" className="rename-popover">
    <div style={{ padding: 12, display: 'flex', flexDirection: 'column', gap: 10 }}>
      <div id="rename-title">Rename class</div>
      <TextInput defaultValue="life.organism" mono />
      <Button variant="primary" size="sm" onClick={() => setOpen(false)}>Save</Button>
    </div>
  </Popover.Panel>
</Popover>
```

### Compound subcomponents

#### Popover.Trigger

Clones its single child and wires click and Enter/Space to toggle the panel, plus `aria-haspopup`, `aria-expanded` and `aria-controls`.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `children` | `ReactElement` | required | Single focusable element that accepts a ref |

#### Popover.Panel

The floating `role="dialog"` panel. Renders nothing while closed.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `children` | `ReactNode` | required | Panel content |
| `aria-label` | `string` | — | Accessible name for the dialog |
| `aria-labelledby` | `string` | — | Id of the element naming the dialog |
| `className` | `string` | `''` | Extra class on the panel |

### Gotchas

- `Popover.Trigger` and `Popover.Panel` throw outside a `Popover`.
- A Select, FilterDropdown, EntityPicker or RowMenu inside the panel renders its dropdown in a portal on `document.body`. Popover's outside-click check uses `containsAcrossPortals(container, target)`, so picking from that dropdown doesn't close the popover. Use the same helper in your own outside-click handlers.
- The trigger child must forward refs (Heimdall `Button` does) and accept `onClick`/`onKeyDown`. Its own handlers still run. Its `id` is replaced with a generated one.
- Controlled mode: `open` without `onOpenChange` is a type error and logs a console warning; the popover stays stuck. Omit both for uncontrolled mode.
- Closes on Escape (focus returns to the trigger) and on any mousedown outside the wrapper unless `disableOutsideClick`. Escape goes through the overlay Escape stack from the drawn panel: it closes only the topmost overlay, so a Popover inside a Modal or Lightbox closes first and the next Escape closes the Modal, and it works whatever has focus (not only inside the Popover), though an ancestor `onKeyDown` that stops Escape pre-empts it. A Popover that is closed, or open with no `Popover.Panel` drawn, takes no Escape.
- Tab wraps inside the open panel. Focus moves into the panel only with `autoFocus`.
- The panel has no padding; add your own. It uses shell colors (dark) in both canvas modes, `min-width: 200px`, `max-width: 360px`, `z-index: 1000`.
- The panel is `position: absolute` in an inline-flex wrapper, so `overflow: hidden`/`auto` ancestors (Panel, Modal) clip it. Edge handling only flips to the opposite side (and, for `align` start or end, to the other edge). A centred panel (the default) is not moved to stay inside the viewport.
- Remounts panel content on every open; keep form state outside the panel if it must persist.

---

## CommandPalette

Keyboard-driven command launcher with substring search and optional groups.

```tsx
import { CommandPalette } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `open` | `boolean` | required | Renders the palette when true |
| `onClose` | `() => void` | required | Escape (through the overlay stack, so over a Modal the first Escape closes only the palette, whatever has focus), backdrop click, or after a selection |
| `commands` | `Command[]` | `[]` | Available commands |
| `placeholder` | `string` | `'Search commands…'` | Input placeholder and aria-label |
| `emptyMessage` | `string` | `'No commands found'` | Shown when nothing matches |
| `query` | `string` | — | Controls the search text. The palette stores nothing then: it calls `onQueryChange` and shows what you pass back |
| `defaultQuery` | `string` | `''` | Starting text when uncontrolled: taken each time the palette opens, and again on close and after a selection |
| `onQueryChange` | `(query: string) => void` | — | Called on every change of the input |
| `filter` | `false \| (command: Command, query: string) => boolean` | built-in substring match | `false` lists `commands` as given (the app filters, e.g. on a server); a function decides per command |
| `...divProps` | | | `className`, `data-testid`, `aria-*` and other attributes go on the `role="dialog"` element (`data-testid="command-palette"` by default; an `aria-label` replaces its `aria-labelledby` title). The ref stays on the backdrop |

### Data types

```ts
interface Command {
  id: string          // unique; used in element ids
  label: ReactNode    // a node can draw a highlighted match
  description?: ReactNode
  searchText?: string // matched by the built-in filter; needed when label is a node
  icon?: IconName
  group?: string      // section header; groups render in first-appearance order
  onSelect: () => void
}
```

### Usage

```tsx
<CommandPalette
  open={paletteOpen}
  onClose={() => setPaletteOpen(false)}
  commands={[
    { id: 'create_class', label: 'Create class', icon: 'plus', onSelect: () => navigate('/schema/new') },
    { id: 'run_pipeline', label: 'Run pipeline', icon: 'pipeline', onSelect: runPipeline },
  ]}
/>
```

```tsx
const commands: Command[] = [
  { id: 'nav_graph', label: 'Graph view', description: 'Switch to graph visualization', icon: 'graph', group: 'Navigate', onSelect: () => navigate('/graph') },
  { id: 'nav_settings', label: 'Open settings', icon: 'settings', group: 'Navigate', onSelect: () => navigate('/settings') },
  { id: 'act_export', label: 'Export data', description: 'Download current view as CSV', icon: 'download', group: 'Actions', onSelect: exportCsv },
]

useEffect(() => {
  const onKey = (e: KeyboardEvent) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'k') { e.preventDefault(); setPaletteOpen(true) }
  }
  document.addEventListener('keydown', onKey)
  return () => document.removeEventListener('keydown', onKey)
}, [])

<CommandPalette
  open={paletteOpen}
  onClose={() => setPaletteOpen(false)}
  commands={commands}
  placeholder="Search or run command…"
  emptyMessage="No commands match."
/>
```

### Gotchas

- No built-in shortcut: bind ⌘K / Ctrl+K yourself (as above).
- Selecting a command (click or Enter) calls `onSelect()` and then `onClose()`; do not close it again in `onSelect`.
- A key pressed during an IME composition (`isComposing`) goes to the composition: Enter commits the candidate without running the highlighted command, Escape cancels the composition without closing the palette, and ArrowUp and ArrowDown move the IME's candidate selection, not the highlight (the palette does not prevent them).
- The built-in search is a case-insensitive substring match on a string `label`, a string `description` and `searchText`, not `group`. A node `label` or `description` is not read: give `searchText`, or filter yourself with `filter`.
- `defaultCommandFilter(command, query)` is the built-in match, exported to wrap in your own `filter` (for example, to match `group` too).
- Open it with a query and read each keystroke without the DOM: `query` + `onQueryChange`. Set `query` before `open` goes true; clear it yourself on close or after a selection (a controlled query is never reset by the palette). For results from elsewhere (a server), pass `filter={false}` and the matching `commands`.
- Test ids: `command-palette` (dialog), `command-palette-input`, `command-palette-item-<id>`, `command-palette-empty`.
- ArrowUp/ArrowDown wrap around; a new query (typed or set by you) puts the selection on the first match, and it stays on a row when the list shrinks. An uncontrolled search and the selection reset when the palette closes.
- Commands are grouped by first appearance of each `group`; ungrouped commands form a header-less section in their position. Keyboard order follows the `commands` array, so keep each group's commands contiguous.
- `id` must be unique; it builds the option element ids used by `aria-activedescendant`.
- Focus moves to the input on open; Tab is trapped and body scroll is locked.

---

## WorkspaceSwitcherDialog

Modal for switching workspaces: optional action tiles plus a recent-workspace list.

```tsx
import { WorkspaceSwitcherDialog } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `open` | `boolean` | required | Renders the dialog when true |
| `onClose` | `() => void` | required | Escape, backdrop, or close button |
| `onPickRecent` | `(workspace: Workspace) => void` | required | Recent workspace clicked |
| `title` | `string` | `'Switch Workspace'` | Dialog heading |
| `current` | `Workspace` | — | Active workspace; marked "open" in the list |
| `recent` | `Workspace[]` | `[]` | Recent workspaces |
| `onOpenFolder` | `() => void` | — | Shows the "Open folder…" tile |
| `onNewWorkspace` | `() => void` | — | Shows the "New workspace…" tile |
| `onCloneFromGit` | `() => void` | — | Shows the "Clone from git…" tile |

### Data types

```ts
interface Workspace {
  id: string
  name: string
  path?: string
  classCount?: number       // rendered as "14 cls"
  individualCount?: number  // rendered as "302 ind"
}
```

### Usage

```tsx
<WorkspaceSwitcherDialog
  open={open}
  onClose={() => setOpen(false)}
  recent={workspaces}
  onPickRecent={ws => { switchWorkspace(ws.id); setOpen(false) }}
/>
```

```tsx
const workspaces: Workspace[] = [
  { id: 'ws_prod', name: 'prod_ontology', path: '~/workspaces/prod_ontology', classCount: 14, individualCount: 302 },
  { id: 'ws_staging', name: 'staging_ontology', path: '~/workspaces/staging_ontology', classCount: 12, individualCount: 145 },
]

<WorkspaceSwitcherDialog
  open={open}
  onClose={() => setOpen(false)}
  title="Switch workspace"
  current={workspaces[0]}
  recent={workspaces}
  onPickRecent={ws => { switchWorkspace(ws.id); setOpen(false) }}
  onOpenFolder={() => { setOpen(false); openFolderPicker() }}
  onNewWorkspace={() => { setOpen(false); navigate('/workspaces/new') }}
  onCloneFromGit={() => { setOpen(false); openCloneDialog() }}
/>
```

### Gotchas

- None of the callbacks close the dialog; set `open` to false yourself.
- Each action tile renders only when its callback is provided; with none, the tile row is omitted.
- The "open" badge goes on the `recent` entry whose `id` equals `current.id`. `current` is not rendered on its own, so include it in `recent` to show it.
- An empty `recent` hides the "Recent" section entirely; there is no empty-state message.
- Always `size="lg"` (640px) Modal with a title, so initial focus lands on the header close button.
- The default title is title case (`'Switch Workspace'`); pass `title="Switch workspace"` for sentence case.

---

## Drawer

Modal slide-in side panel with backdrop, optional title, and configurable edge and width.

```tsx
import { Drawer } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `open` | `boolean` | required | Shows the drawer when true |
| `onClose` | `() => void` | required | Escape, backdrop click, or close button |
| `children` | `ReactNode` | required | Drawer body |
| `title` | `ReactNode` | — | Header title and the dialog's accessible name (`aria-labelledby`). A string or inline content (a name, a chip, an editable title) inside the `<h2>` |
| `headerAction` | `ReactNode` | — | Actions in the header, before the close button |
| `footer` | `ReactNode` | — | Pinned below the scrolling body (a button row, an autosave status) |
| `hideClose` | `boolean` | `false` | Leave out the close button, for a drawer whose actions carry their own. Escape and a backdrop click still close it |
| `position` | `'left' \| 'right'` | `'right'` | Edge it slides in from |
| `width` | `string` | `'320px'` | Any CSS length |
| `keepMounted` | `boolean` | `false` | Hide instead of unmount when closed |
| `...divProps` | | | Remaining props spread onto the drawer `<div role="dialog">` |

### Usage

```tsx
<Drawer open={open} onClose={() => setOpen(false)} title="Record details">
  <KVGrid rows={[{ key: 'Identifier', value: <code>cls_4f3a</code> }]} />
</Drawer>
```

```tsx
<Drawer
  open={filtersOpen}
  onClose={() => setFiltersOpen(false)}
  title="Filters"
  position="left"
  width="min(380px, 100vw)"
  keepMounted
  className="filters-drawer"
>
  <Field label="Domain">
    <TextInput placeholder="life" mono />
  </Field>
</Drawer>
```

```tsx
<Drawer
  open={open}
  onClose={() => setOpen(false)}
  title={<>Edit <Chip form="id-tag">cls_organism</Chip></>}
  headerAction={
    <>
      <Button variant="ghost" size="sm">Revert</Button>
      <Button variant="danger" size="sm">Delete</Button>
    </>
  }
  footer={
    <>
      <span className="autosave">Saved 2m ago</span>
      <Button size="sm" onClick={save}>Save</Button>
    </>
  }
>
  …
</Drawer>
```

### Gotchas

- Modal behavior: backdrop, Tab trapped inside, body scroll locked, focus moved to the first focusable element on open (the first control in `headerAction` if there is one, else the close button). Use `DetailDrawer` for a non-modal panel.
- The close button renders unless `hideClose` is set; without `title` the header shrinks to a right-aligned row of `headerAction` and the close button. With `hideClose`, no title and no `headerAction`, there is no header at all.
- A `title` node sits inside an `<h2>`, so give it inline content only (`span`, chip, `input`), not headings or blocks.
- `hideClose` with no `headerAction` leaves nothing focusable in the header; put a focusable control in the body or footer, or the focus trap has nothing to land on (Escape and the backdrop still close it).
- `footer` is a flex row with an 8px gap; put `flex: 1` on an element in it to push the buttons right.
- Without `keepMounted` the drawer unmounts on close and children lose state. With `keepMounted` it stays in the DOM under a `display: none` backdrop, so inputs and scroll position survive.
- `style` replaces the inline `width` style; set width through `width`, not `style.width`.
- `width` is not responsive; use `min(…, 100vw)` on narrow screens.
- Body has 16px padding and scrolls vertically.
- The panel pads its top and bottom by `env(safe-area-inset-top)` and `env(safe-area-inset-bottom)`, and its outer side (left for `position="left"`, right for `"right"`) by that side's inset, so on a notched phone the header and last row clear the status bar and home indicator while the background still reaches the screen's edge. The insets are 0 unless the page sets `viewport-fit=cover`; do not add safe-area padding around a `Drawer`.
- Escape closes only the topmost open overlay (see Modal): a Modal or second Drawer opened from inside a Drawer closes first, and the outer Drawer keeps its state. A `keepMounted` Drawer that is closed is not on the stack.

---

## Lightbox

A full-window image viewer frame. The app renders the image (and its loading or broken state) into `stage`; the Lightbox owns everything around it: the scrim and surface, previous and next, the keys, touch swipe, the filmstrip, the counter, focus and the phone layout. Use `Modal` (size `xl` at most, no stage) for an ordinary dialog.

```tsx
import { Lightbox } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `open` | `boolean` | required | Whether the viewer is shown |
| `onClose` | `() => void` | required | Called for Escape (topmost overlay only), the close button and a click on the scrim |
| `label` | `string` | required | The dialog's accessible name |
| `index` | `number` | required | Position of the shown image (0-based) |
| `count` | `number` | required | How many images there are |
| `onIndexChange` | `(index: number) => void` | required | Called with the position a key, swipe, button or thumbnail asks for; never with a position outside `0..count-1` |
| `stage` | `ReactNode` | required | The image, drawn by the app as large as fits |
| `details` | `ReactNode` | — | The column beside the stage (below it on a phone). Left out, there is no column. It has no padding of its own |
| `counter` | `ReactNode` | `"3 / 12"` | The counter over the stage, in a polite live region |
| `thumbs` | `LightboxThumb[]` (`{ key, src, alt }`) | — | The filmstrip: 48px thumbnails, `alt` is the button's accessible name. Not drawn for one image, with no thumbs, or on a phone |
| `pending` | `LightboxPending` (`{ at, label }`) | — | A dashed placeholder cell drawn before `thumbs[at]` (at the end when `at` is `thumbs.length`) |
| `shortcuts` | `Record<string, () => void>` | — | Single keys (lower case) the app handles, e.g. `{ g: generate }` |
| `ref` | `Ref<HTMLDivElement>` | — | Forwarded to the dialog element |
| `...rest` | `HTMLAttributes<HTMLDivElement>` | — | `data-testid`, `aria-*`, `className` and `onKeyDown` (runs first) go on the dialog |

### Usage

```tsx
const [open, setOpen] = useState(false)
const [index, setIndex] = useState(0)
const image = images[index]

<Lightbox
  open={open}
  onClose={() => setOpen(false)}
  label="Image viewer"
  index={index}
  count={images.length}
  onIndexChange={setIndex}
  counter={`${index + 1} / ${images.length} · All`}
  stage={<img src={image.url} alt={image.alt} style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }} />}
  thumbs={images.map((m) => ({ key: m.id, src: m.thumbUrl, alt: m.alt }))}
  pending={generating ? { at: images.length, label: 'Generating image' } : null}
  shortcuts={{ g: generateFromThis }}
  details={<ImageDetails image={image} />}
/>
```

### Gotchas

- `index` is controlled: the Lightbox never changes it, it asks through `onIndexChange`. A move stops at the ends (no wrap-around); the previous and next buttons are `aria-disabled` there, not removed or `disabled`, so focus on one is not lost.
- Keys, handled on the dialog: ArrowLeft, ArrowRight, Home and End move. They are left alone when the key comes from a field (`input`, `textarea`, `select`, contenteditable, textbox, combobox, slider, spinbutton), a `[role="menu"]` or a `[role="listbox"]`, and when Ctrl, Meta or Alt is held. `shortcuts` follow the same rules and match `event.key` lower-cased.
- Touch swipe: a touch that moves 48px or more sideways, and further sideways than up or down, moves (left shows the next image). Mouse and pen drags do nothing. The stage slot has `touch-action: pan-y pinch-zoom`, so the app can add its own pinch handling inside it.
- Escape goes through the overlay stack (`useOverlayEscape`): with a `RowMenu`, `Select`, `FilterDropdown`, `Tooltip` or a `ConfirmDialog` open inside the viewer, the first Escape closes only that, the second closes the Lightbox.
- The filmstrip is one tab stop (the current thumbnail, `tabIndex=0`, `aria-current="true"`), the others are `-1`; an arrow key on it moves and focus follows. The current thumbnail is scrolled into view (`block`/`inline: nearest`) whenever the index changes. On a phone (`max-width: 768px`) it is not rendered.
- The counter is `aria-live="polite"` and `aria-atomic`, so a move is announced. Pass `counter` for a longer text.
- Focus: the dialog element takes focus on open (so the keys work and no control shows a ring), Tab is trapped, and focus returns to where it was on close. A move can remove the control that had focus (the details of one image replace another's); the Lightbox checks after each render and puts focus back on the dialog when it was lost.
- Layout: the surface is inset 24px from the window; the stage is on `canvas-bg-2` and the details column on `canvas-bg`, 360-380px wide. On a phone (`max-width: 768px`) the surface is the whole screen, the stage 62dvh high, and the details sit below it; the dialog scrolls.
- Renders in a portal on `document.body` (a fullscreen element or `[data-overlay-root]` when opened from inside one) from z-index 200, locks body scroll, and stacks above overlays that opened before it.
- Not built: zoom, preloading the neighbours, fullscreen, wrap-around and autoplay. The app owns the image, so it owns those.
