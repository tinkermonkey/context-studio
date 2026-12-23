---
name: heimdall-shell
description: Heimdall component guide for Shell: AppTitle, Titlebar, Statusbar, ShellLayout, ShellPage
---

Import all components from `@tinkermonkey/heimdall-ui`. Import the CSS once at your app entry point:

```tsx
import '@tinkermonkey/heimdall-ui/css'
```

## AppTitle

Brand row with the amber mark, application name, optional version tag, and an optional trailing action; sits at the top of the sidebar column.

```tsx
import { AppTitle } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `title` | `string` | required | Application name |
| `version` | `string` | — | Mono version tag below the name |
| `collapsed` | `boolean` | `false` | Hides name and version; mark only |
| `mark` | `ReactNode` | amber mark | The app's own logo, drawn in the 28 px mark slot (collapsed or not); an `img` or `svg` child fills it |
| `action` | `ReactNode` | — | Trailing control, e.g. a collapse toggle |
| `aria-label` | `string` | `` `${title} ${version}` `` | Accessible label; `title` alone without `version` |
| `role` | `AriaRole` | `'banner'` | Landmark role of the root |
| `...divProps` | | | Remaining props spread onto the root `<div>` (ref forwarded) |

### Usage

```tsx
<AppTitle title="Heimdall" version="v0.9.0" />
```

```tsx
// Trailing action, and the collapsed form for a 64px column
<>
  <div style={{ width: 256 }}>
    <AppTitle
      title="Heimdall"
      version="v0.9.0"
      action={
        <Button variant="ghost" size="sm" icon aria-label="Collapse sidebar" onClick={() => setCollapsed(true)}>
          <Icon name="chevronLeft" size={16} />
        </Button>
      }
    />
  </div>
  <div style={{ width: 64 }}>
    <AppTitle title="Heimdall" version="v0.9.0" collapsed />
  </div>
</>
```

### Gotchas

- The mark is the amber gradient unless `mark` is given. The slot is decorative (`aria-hidden`), so `title` names the app; a `mark` is clipped to the 28 px slot, and an `img`/`svg` child is scaled to fit it.
- `version` is rendered uppercase by CSS (`v0.9.0` displays as `V0.9.0`).
- `collapsed` hides the text and centers the mark; `action` still renders.
- The root has `role="banner"`. Next to a `Titlebar` (also `banner`) the page has two banner landmarks; pass `role` to change one.
- Inside `Sidebar` (via `appTitle`) or `ShellLayout`, `collapsed` is driven by the sidebar and the collapse toggle fills `action` when none is given. Do not set `collapsed` yourself there.
- The root carries right and bottom borders sized for the sidebar column; it is not meant for the topbar row.

---

## Titlebar

48px full-width chrome bar with left, center, and right slots, rendered above the sidebar and content.

```tsx
import { Titlebar } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `left` | `ReactNode` | — | Natural-width left slot |
| `center` | `ReactNode` | — | Flexible slot; content centered |
| `right` | `ReactNode` | — | Natural-width right slot |
| `role` | `AriaRole` | `'banner'` | Landmark role of the root |
| `aria-label` | `string` | `'Application titlebar'` | Accessible label of the root |
| `...divProps` | | | Remaining props spread onto the root `<div>` (ref forwarded) |

### Usage

```tsx
<Titlebar
  left={<span className="font-mono text-sm">heimdall</span>}
  right={
    <Button variant="ghost" size="sm">
      <Icon name="settings" size={14} /> Settings
    </Button>
  }
/>
```

```tsx
<Titlebar
  left={<span className="font-mono text-sm">heimdall</span>}
  center={<span className="font-mono text-xs uppercase tracking-widest">env_production</span>}
  right={<Icon name="bell" size={14} />}
/>
```

### Gotchas

- A slot renders only when its value is truthy; omitted slots leave no empty element. Without `center`, `left` and `right` are pushed to the edges.
- `center` is centered in the space between `left` and `right`, not in the window, so unequal side slots shift it.
- The bar is `overflow: hidden` at a fixed 48px height; oversized slot content is clipped.

---

## Statusbar

27px bottom bar with left, center, and right slots; each slot takes React nodes or a typed `StatusbarItem[]` of pulses, icons, and dividers.

```tsx
import { Statusbar, type StatusbarItem } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `left` | `ReactNode \| StatusbarItem[]` | — | Natural-width left slot; shrinks first in mobile mode |
| `center` | `ReactNode \| StatusbarItem[]` | — | Flexible, centered slot |
| `right` | `ReactNode \| StatusbarItem[]` | — | Natural-width right slot; shrinks in mobile mode |
| `mobileBreakpoint` | `number \| false` | `768` | Max-width in px for mobile mode; `false` disables |
| `role` | `AriaRole` | `'status'` | Root role; `status` is a polite live region |
| `...divProps` | | | Remaining props spread onto the root `<div>` (ref forwarded) |

### Data types

`StatusbarItem` is the union `StatusbarPulseItem | StatusbarIconItem | StatusbarDividerItem`, discriminated by `kind`. All four types are exported.

#### StatusbarPulseItem

Solid 8px dot with the animated glow (1.6s) and a label.

| Field | Type | Description |
| ----- | ---- | ----------- |
| `kind` | `'pulse'` | Discriminator |
| `tone` | `StatusbarTone` | Dot color |
| `label` | `string` | Text after the dot |
| `mono` | `boolean` | JetBrains Mono label in a brighter color |

#### StatusbarIconItem

| Field | Type | Description |
| ----- | ---- | ----------- |
| `kind` | `'icon'` | Discriminator |
| `icon` | `IconName` | Rendered at 14px |
| `label` | `string` | Optional visible text; also the item's `aria-label` |
| `mono` | `boolean` | Brightens the icon only; label font is unchanged |

#### StatusbarDividerItem

| Field | Type | Description |
| ----- | ---- | ----------- |
| `kind` | `'divider'` | 1×12px vertical separator |

#### StatusbarTone

`'emerald' | 'cyan' | 'rose' | 'amber' | 'violet' | 'neutral'` — emerald for ok/running, cyan for updating, rose for error, amber for the accent, violet for secondary, neutral for idle.

### Usage

```tsx
<Statusbar
  left={<span>svc_ingest · v0.4.1</span>}
  right={<span>12,480 individuals · 128 classes</span>}
/>
```

```tsx
const left: StatusbarItem[] = [
  { kind: 'pulse', tone: 'emerald', label: 'connected' },
  { kind: 'divider' },
  { kind: 'icon', icon: 'check', label: 'no errors' },
]
const right: StatusbarItem[] = [
  { kind: 'pulse', tone: 'cyan', label: 'syncing', mono: true },
  { kind: 'divider' },
  { kind: 'icon', icon: 'gitBranch', label: 'main' },
]

<Statusbar left={left} center={<span>ws_production</span>} right={right} mobileBreakpoint={640} />
```

### Gotchas

- Slot type detection checks only the first array element: if it has a `kind` property the whole array renders as items, otherwise the array renders as React nodes. Do not mix items and elements in one array. An empty array still renders an empty slot.
- The root is `role="status"`, so screen readers announce every content change. For content that updates constantly (cursor position, clocks), pass a different `role`.
- Mobile mode applies when the viewport is at or below `mobileBreakpoint`: the center slot clips its overflow, item labels become single-line with ellipsis, and `left` and `right` shrink to keep the bar within the screen, `left` first (plain text in a slot ends in an ellipsis). Slots are not hidden or stacked, so keep them short. On desktop `left` and `right` keep their content's width.
- `mobileBreakpoint={false}` keeps desktop styling at every width; the root's `data-mobile` attribute overrides the built-in 768px media query. `data-mobile` is absent in server-rendered HTML and until hydration, so the built-in 768px media query applies until then.
- Inside `ShellLayout` the statusbar inherits ShellLayout's `mobileBreakpoint` unless the `statusbar` config sets its own.

---

## ShellLayout

IDE chrome as an ordinary web page: optional Titlebar on top, Sidebar (with AppTitle) on the left, Topbar above the canvas `<main>`, optional Statusbar at the bottom, and a drawer-based sidebar below a mobile breakpoint. The shell is at least the window tall and grows with its page, the window scrolls, and the chrome stays in view (`position: sticky`). An app with no sidebar leaves it out.

```tsx
import { ShellLayout } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `titlebar` | `TitlebarProps & { hide?: boolean }` | — | Full-width bar above everything |
| `appTitle` | `AppTitleProps & { hide?: boolean }`, or `{ hide: true }` alone | — | Brand; becomes the sidebar header. With no sidebar only its mark is drawn, at the start of the topbar |
| `topbar` | `TopbarProps & { hide?: boolean }` | — | Bar above the canvas |
| `sidebar` | `SidebarProps & { hide?: boolean }`, `{ hide: true }` alone, or `false` | — | Left navigation column. Left out, `false` or `{ hide: true }` means no sidebar; `sections` is not needed then |
| `statusbar` | `StatusbarProps & { hide?: boolean }` | — | Full-width bar below everything |
| `mobileBreakpoint` | `number \| false` | `768` | Max-width in px for drawer mode; `false` disables |
| `nonce` | `string` | — | CSP nonce for the `<style>` a page-level shell renders for the window's scroll-padding and colours |
| `children` | `ReactNode` | — | Canvas content, rendered inside `<main>` |
| `...divProps` | | | Remaining props spread onto the root `<div>` (ref forwarded) |

### Usage

```tsx
<ShellLayout
  appTitle={{ title: 'Heimdall', version: 'v0.9.0' }}
  sidebar={{
    sections: [
      {
        title: 'Workspace',
        items: [
          { id: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
          { id: 'schema', label: 'Schema', icon: 'schema' },
        ],
      },
    ],
    activeItemId: activeId,
    onSelectItem: setActiveId,
    collapsed,
    onCollapse: setCollapsed,
  }}
  topbar={{ breadcrumbs: [{ label: 'Dashboard' }] }}
>
  <DashboardPage />
</ShellLayout>
```

```tsx
// An app with no sidebar: its mark leads the topbar
<ShellLayout
  appTitle={{ title: 'Image board' }}
  sidebar={{ hide: true }}
  topbar={{ breadcrumbs: [{ label: 'Board' }] }}
>
  <BoardPage />
</ShellLayout>
```

```tsx
// Full chrome: expandable nav, sidebar footer, topbar actions, structured statusbar
<ShellLayout
  appTitle={{ title: 'Heimdall', version: 'v0.9.0' }}
  sidebar={{
    sections: [
      {
        title: 'Workspace',
        items: [
          { id: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
          {
            id: 'schema',
            label: 'Schema',
            icon: 'schema',
            count: 128,
            children: [
              { id: 'cls_organism', label: 'life.organism', count: 42 },
              { id: 'cls_cell', label: 'life.cell', count: 18 },
            ],
          },
          { id: 'pipelines', label: 'Pipelines', icon: 'pipeline', count: 17 },
        ],
      },
      {
        title: 'Tools',
        items: [{ id: 'settings', label: 'Settings', icon: 'settings' }],
      },
    ],
    activeItemId: activeId,
    onSelectItem: setActiveId,
    collapsed,
    onCollapse: setCollapsed,
    defaultExpandedIds: ['schema'],
    footer: <span className="font-mono text-xs">usr_ops_admin</span>,
  }}
  topbar={{
    breadcrumbs: [{ label: 'Schema' }, { label: 'life.organism' }],
    searchPlaceholder: 'Search classes…',
    searchHint: '⌘K',
    onSearch: setQuery,
    children: (
      <Button variant="ghost" size="sm" icon aria-label="Toggle dark canvas" onClick={toggleDarkCanvas}>
        <Icon name="moon" size={14} />
      </Button>
    ),
  }}
  statusbar={{
    left: [
      { kind: 'pulse', tone: 'emerald', label: 'connected' },
      { kind: 'divider' },
      { kind: 'icon', icon: 'gitBranch', label: 'main' },
    ],
    right: <span>12,480 individuals</span>,
  }}
  mobileBreakpoint={900}
>
  <SchemaPage />
</ShellLayout>
```

### Gotchas

- **Document flow.** The root is `min-height: 100dvh` (`100vh` where unsupported) and has no fixed height: it is as tall as its page, and the window scrolls, so the browser's own scroll restoration, find in page and keyboard scrolling work. Do not give the canvas a height or make it a scroller, and do not set `overflow: hidden` or a fixed height on `html`, `body`, `#root` or a wrapper around the shell (a `height: 100vh` wrapper clips the grown shell: use `min-height`). To embed the shell in a smaller box, set `--shell-height` on it (`style={{ '--shell-height': '320px' }}`); give the box `overflow: auto` if the page is taller, and the chrome sticks to that box.
- **The chrome is sticky.** The titlebar sticks to the top, the topbar (or the mobile header, 56px by default) under it, the statusbar to the bottom, and the sidebar column sits beside the page for the window's height between the titlebar and statusbar, its nav scrolling inside itself. Each shell sets `--shell-titlebar-h`, `--shell-topbar-h`, `--shell-statusbar-h` and `--shell-sticky-top` (titlebar plus topbar height; 0 when absent, or the top inset when no bar is at the top edge) on its own element, so they are in server-rendered HTML, a nested or embedded shell has its own, and nothing is set on the page's root: use `top: var(--shell-sticky-top)` for your own sticky elements inside the canvas (a table header, a toolbar), not `top: 0`, which hides them under the topbar. On a page that sets `viewport-fit=cover` the bar at the top edge (the titlebar, else the topbar or mobile header) and the statusbar add `env(safe-area-inset-top)` and `env(safe-area-inset-bottom)` to their heights and pad their content by them, so they clear a notch and the home indicator; these variables, the sidebar column's height and the root's scroll-padding include the inset, so read a variable as a length (`var(--shell-titlebar-h)`), not as text that is a plain `48px`. The insets are 0 without `viewport-fit=cover`, and an embedded or nested shell (one given `--shell-height`) takes none. On a landscape phone the sides have insets too: the titlebar and statusbar pad their content by `env(safe-area-inset-left)` and `env(safe-area-inset-right)` with their backgrounds still reaching the screen's edge, the sidebar column moves in by the left inset (on the Sidebar's own surface), and the topbar, mobile header and canvas take the right inset, and the left one when there is no sidebar column. With no titlebar the sidebar column takes the top inset, and with no statusbar the sidebar column and the canvas take the bottom one. These are `--shell-inset-left`, `--shell-inset-right`, `--shell-content-inset-left`, `--shell-main-inset-top` and `--shell-main-inset-bottom` on the shell, `0px` for an embedded or nested shell. The bars' side padding is set at the specificity of their own `padding`, so an app's single-class `padding` on a bar (`.statusbar { padding: 0 14px }`) still wins and drops the side insets with it: add `var(--shell-inset-left, 0px)` and `var(--shell-inset-right, 0px)` to it to keep the bar's content inside the notch. A `<ShellPage mode="fill">` still clears the side notch (the canvas keeps the insets as its only padding). With no titlebar, no topbar and no mobile header nothing is at the top edge, so the canvas (a fill page's too) takes the top inset itself, its background still reaching the screen's edge: `--shell-canvas-inset-top` is `env(safe-area-inset-top)` then and `0px` when a bar is at the top edge, and `--shell-sticky-top` and the root's `scroll-padding-top` are that inset too (instead of `0px`), so an app's own sticky element in such a canvas is still `top: var(--shell-sticky-top)` and sticks under the notch, and anchors and `scrollIntoView` land clear of it. The canvas is the containing block for an app's own overlay pinned to its edge (`<DetailDrawer>`, or a `position: absolute; right: 0` child of a `<ShellPage mode="fill">`), and the canvas's padding is not inside that box: the overlay sits at the screen's edge, under a landscape phone's notch. ShellLayout does not move it; keep it inside the inset with the shell's variables, which are `0px` without `viewport-fit=cover` and for an embedded shell: `right: var(--shell-inset-right, 0px)`, `left: var(--shell-content-inset-left, 0px)`, `top: var(--shell-canvas-inset-top, 0px)` and `bottom: var(--shell-main-inset-bottom, 0px)` (not `env(safe-area-inset-right)`, which would also move an embedded shell's overlay). Do not add safe-area padding around the shell. A shell that fills the window (one not given `--shell-height`) also styles the page's root, with a `<style>` it renders (so it is in server-rendered HTML and goes when the shell unmounts): `scroll-padding-top` and `scroll-padding-bottom` for its chrome (the bottom one is the home-indicator inset when there is no statusbar), so anchors, `scrollIntoView` and focus land between the topbar and statusbar, gives `html` the shell's background, and colours the window's scrollbar (`scrollbar-color`, thumb `--shell-border-2`) in the shell's colours: the canvas's own scrollers keep the platform's. An embedded shell touches none of these. Focus that moves into the sticky chrome (Tab, Shift+Tab, `element.focus()`) does not scroll the window, though the scroll-padding would make the browser do it: the shell puts the scroll back. The chrome sits at z-index 20. `Modal`, `ConfirmDialog`, `Drawer` and `CommandPalette` render in a portal on `document.body`, so one opened from a titlebar, topbar or sidebar slot is above all of the shell. A component in the canvas whose children use a z-index above 20 should be `isolation: isolate`, or it paints over the sticky bars as the page scrolls under them. Give an embedded shell its `--shell-height` in `style`, not a class: only `style` is known on the server, and a shell without it renders the root's `<style>` there (a class is read after mounting, and the `<style>` then comes out). Under a Content-Security-Policy that blocks inline `<style>` elements, pass the policy's nonce as `nonce` to `ShellLayout`, or the root's rules (scroll-padding, background, scrollbar colour) are blocked.
- **Bar heights are set through four variables, not a rule on the bar.** `--shell-titlebar-height` (default `48px`), `--shell-topbar-height` (`48px`), `--shell-mobile-header-height` (`56px`: the header drawn in place of the topbar on a phone with a sidebar and no topbar) and `--shell-statusbar-height` (`27px`) each hold the bar's own height, a length, without the safe-area inset. ShellLayout builds `--shell-titlebar-h`, `--shell-topbar-h`, `--shell-statusbar-h` and `--shell-sticky-top` from them and adds the inset on top, so the bars, the sidebar column, `--shell-sticky-top` and the root's scroll-padding all follow: `:root { --shell-statusbar-height: 26px }` is a 26px statusbar everywhere. Set them on `:root` (or `html`), which the shell inherits and so does the root's scroll-padding; set on `.shell-layout` or an element under `:root`, the bars, the sidebar column and `--shell-sticky-top` follow but the root's scroll-padding cannot see them. An embedded shell (given `--shell-height`) can have them on itself. They are not the `-h` variables: `--shell-*-h` and `--shell-sticky-top` are computed and set inline on the shell, so a stylesheet rule cannot override them (setting one in CSS has no effect, and a `style` prop that does would leave the root's scroll-padding behind); read them, set the `-height` ones. A value is a length with a unit: a bare `26` leaves the bar's height unset. The titlebar, topbar and statusbar height rules are at the specificity of `.shell-layout > .statusbar`, so a single-class `height` on one of them (`.statusbar { height: 26px }`) does not win: use the variable.
- The canvas already has padding (`22px 26px 32px`, `18px 20px 28px` at ≤1024px, `14px 16px 24px` at ≤640px) and an 8px top-left radius. Do not add outer padding or a `<main>` of your own. It is a plain block (normal margin collapsing and `margin: auto`), `position: relative`, as tall as its page and at least as tall as the room left, so a short page still reaches the statusbar. An absolutely positioned element in a page is positioned against it; the page grows to hold it.
- Anything with `height: 100%` (`SplitPane`, `GraphCanvas`, `BranchMap`, `MapCanvas`, `PaneRail`, `KanbanBoard`, `TraceViewer`, `LogStream`, `InspectorPanel`, `Calendar`), and `DetailDrawer` (positioned against the canvas), needs a parent with a height. In document flow the canvas has none, so a page built on them is `<ShellPage mode="fill">`: see ShellPage below. Never `calc(100vh - …)`: the shell's chrome changes, the calc does not.
- A `Panel` or `Table` clips its content with `overflow: clip`, not `hidden`, so it is not a scroll container and a `position: sticky` descendant (a table header) sticks to the window under the topbar. A sticky `.table__header` has no background of its own: give it `background: rgb(var(--canvas-card))` or rows scroll visibly under it.
- Content wider than the canvas no longer scrolls inside it: it spills past the canvas and scrolls the window sideways, with the chrome. Wrap wide content (a wide table, a code block) in its own `overflow-x: auto` box.
- A page that is edge to edge or needs a region the height of the window (a board, a map, a chat, a split view) wraps itself in `<ShellPage mode="fill">`, not CSS on `.shell-layout__*`. Never select `.shell-layout__canvas` or another `.shell-layout__*` class from an app.
- **Migrating from the fixed-height canvas** (before this, the canvas was a fixed-height scroller): move a page that was a fixed-height region (absolutely positioned against the canvas, or `height: 100%`) into `<ShellPage mode="fill">`; replace `top: 0` on sticky elements inside the canvas with `top: var(--shell-sticky-top)`; delete `html, body, #root { height: 100% }`, `body { overflow: hidden }`, any `overflow: visible` or `overflow: clip` workaround that let a sticky header escape the canvas, and any rule on `.shell-layout__canvas`; read window scroll (`window.scrollY`, `scrollTo`) where code read the canvas's `scrollTop`.
- A region renders only when its config object is passed and `hide` is not `true`; `hide` is stripped before props reach the child. Topbar actions go in the `children` key of the `topbar` config.
- `appTitle` with a sidebar becomes the sidebar's header (it overrides `sidebar.appTitle`), the collapse toggle moves into its action slot, and its `collapsed` follows the sidebar. Without a sidebar (`sidebar` left out, `false`, or `{ hide: true }`) there is no left rail: only its `mark` is drawn, at the start of the topbar (named for the app, `role="img"`), and the name and version are not, so put the name in the breadcrumb. With no topbar nothing is drawn. `appTitle={{ hide: true }}` needs no `title`.
- ShellLayout holds no collapse state: the sidebar's toggle works on its own (seed it with `defaultCollapsed`), or pass `collapsed` and `onCollapse` in the `sidebar` config to control it.
- At or below `mobileBreakpoint` (viewport `max-width`):
  - The sidebar column is removed. A menu button (`aria-label="Open sidebar menu"`) is prepended to the topbar's `leadingContent`, or shown in a 56px header row when there is no topbar.
  - The button opens a 280px left `Drawer` holding the sidebar with `collapsed` forced to `false` and `showCollapseToggle` forced to `false`. Focus is trapped, Escape and backdrop clicks close it, and body scroll is locked. The drawer stays mounted, so expansion state survives. With `viewport-fit=cover` the drawer's band beside and below the Sidebar (the left and bottom insets) is the Sidebar's surface; the band above, joined to the close button's row, is the shell surface.
  - Selecting a leaf item calls `onSelectItem` and then closes the drawer; toggling a parent does not. Clicking a link in the drawer (a sidebar item with `href`, or an `<a href>` in the sidebar `footer`) closes it too, unless it opens elsewhere: a modifier or middle click, or a link with `target="_blank"`. A click your router `preventDefault`s still closes it.
  - Widening past the breakpoint closes the drawer. The consumer's `collapsed` value is ignored while mobile and applies again on desktop.
  - The breakpoint is forwarded to `Topbar` (search box hides, breadcrumbs truncate) and `Statusbar` (labels truncate) unless their configs set their own `mobileBreakpoint`.
- With `appTitle` set, the drawer's AppTitle still shows the collapse caret (Sidebar ignores `showCollapseToggle` when it hosts an AppTitle). Clicking it calls `onCollapse(true)` but the drawer stays expanded.
- `mobileBreakpoint={false}` disables drawer mode; the sidebar stays inline at every width.
- The root carries `data-mobile="true" | "false"` for styling once the viewport is known on the client. Server rendering (SSR, static generation) and hydration render the desktop layout with no `data-mobile`, so the HTML hydrates without a mismatch; ShellLayout's CSS `@media (max-width: 768px)` hides the sidebar column (and Topbar's the search box) until hydration swaps in the drawer layout. With a custom `mobileBreakpoint`, those pre-hydration rules still use 768px. The same query gives the topbar and canvas the left safe-area inset until `data-mobile` is set (the mobile header is drawn only after hydration, so it reads `--shell-content-inset-left` as set), because the content is then the leftmost thing: the server HTML of a landscape phone under 768px with `viewport-fit=cover` is already clear of the notch, and the content takes the left inset exactly when the column is hidden. With a custom breakpoint, or `false`, that holds before hydration only as far as the 768px rules do (the column, and so the inset, follow 768px, not your breakpoint), and is right for the breakpoint once hydrated. A client-only render (`createRoot`) gets the right layout on its first render.
- For a static site, give sidebar items `href` so navigation works before (and without) hydration; see Sidebar in heimdall-navigation.

## ShellPage

A page inside `ShellLayout`'s canvas that declares how it sits there. The default, `mode="scroll"`, is the canvas as it is: a padded block as tall as the page, with the window scrolling. `mode="fill"` makes the page a region exactly the window tall (less the chrome), edge to edge: the shell is the window's height, the canvas drops its padding (keeping the device's safe-area insets, which are 0 without `viewport-fit=cover`), the page fills it, and the page's own regions scroll. The page declares this itself, so a route can switch it (a chat that is edge to edge, a settings page that scrolls) with nothing on the shell. Switching resets the window's scroll position to the top.

```tsx
import { ShellPage } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `mode` | `'scroll' \| 'fill'` | `'scroll'` | `'fill'` makes the shell exactly the window tall and the page fill the canvas edge to edge, with no padding beyond the safe-area insets; it must be a direct child of `ShellLayout` |
| `...divProps` | | | Remaining props spread onto the `<div>` (ref forwarded) |

### Usage

```tsx
// An image board: a header strip, then a grid and a detail pane that each scroll.
<ShellLayout sidebar={false} appTitle={{ title: 'Image board' }} topbar={{ breadcrumbs: [{ label: 'Board' }] }}>
  <ShellPage mode="fill">
    <header className="board-header">…</header>
    <div style={{ flex: 1, minHeight: 0, display: 'flex' }}>
      <div style={{ flex: 1, minWidth: 0, overflow: 'auto' }}>…grid…</div>
      <aside style={{ width: 320, overflow: 'auto' }}>…detail…</aside>
    </div>
  </ShellPage>
</ShellLayout>

// A split view: a body that is `flex: 1; min-height: 0` holds a `height: 100%` SplitPane.
<ShellPage mode="fill">
  <div style={{ flex: 1, minHeight: 0 }}>
    <SplitPane first={…} second={…} />
  </div>
</ShellPage>
```

### Gotchas

- A fill page is a flex column. Give each region that should take the rest of the height `flex: 1; min-height: 0` (and `min-width: 0` in a row); without `min-height: 0` a region grows to its content and the page overflows instead of scrolling inside it.
- A direct child of a fill page keeps its natural height (`flex-shrink: 0`, zero specificity), so a header strip stays as tall as it is.
- A fill page has no padding (beyond the safe-area insets): give a region its own if it needs it. The canvas's rounded top-left corner stays.
- The shell switches to the window's height when its canvas has a `.shell-page--fill` child, so wrap the whole page, not a part of it; a `display: contents` wrapper hides it. It needs `:has()` (Chrome 105, Safari 15.4, Firefox 121); where `:has()` is missing a fill page does not get the window's height and its regions collapse.
- `mode="scroll"` adds nothing but a block wrapper: use it to give the page a ref or class, or leave the wrapper out and put the content straight in `ShellLayout`.
