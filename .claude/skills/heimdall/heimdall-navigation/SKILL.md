---
name: heimdall-navigation
description: Heimdall component guide for Navigation: NavItem, Sidebar, Topbar, TabBar
---

Import all components from `@tinkermonkey/heimdall-ui`. Import the CSS once at your app entry point:

```tsx
import '@tinkermonkey/heimdall-ui/css'
```

## NavItem

Single shell-surface navigation button (or link, with `href`) with optional icon, count, and active marker; use it to build a custom nav column when `Sidebar` does not fit.

```tsx
import { NavItem } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `label` | `string` | required | Display text; truncates with ellipsis |
| `icon` | `IconName` | — | 16px icon left of label; top level only |
| `count` | `number` | — | Mono count, right-aligned |
| `active` | `boolean` | `false` | Amber left marker, surface background, `aria-current="page"` |
| `depth` | `0 \| 1` | `0` | `1` indents as a sub-item and drops the icon |
| `href` | `string` | — | Renders an `<a href>` with the same classes instead of a `<button>`; the remaining props are anchor props |
| `type` | `'button' \| 'submit' \| 'reset'` | `'button'` | Native button type; button variant only |
| `...buttonProps` | | | Remaining props spread onto the root `<button>`, or `<a>` with `href` (ref forwarded) |

### Usage

```tsx
<NavItem
  icon="dashboard"
  label="Dashboard"
  active={activeId === 'dashboard'}
  onClick={() => setActiveId('dashboard')}
/>
```

```tsx
// Custom nav column: parent item with counts and depth-1 children
<div style={{ background: 'rgb(var(--shell-bg-2))', padding: '10px 8px', width: 256 }}>
  <NavItem
    icon="schema"
    label="Schema"
    count={128}
    active={activeId === 'schema'}
    onClick={() => setActiveId('schema')}
  />
  <NavItem
    label="life.organism"
    depth={1}
    count={42}
    active={activeId === 'cls_organism'}
    onClick={() => setActiveId('cls_organism')}
  />
  <NavItem label="life.cell" depth={1} count={18} disabled />
</div>
```

```tsx
// Links for a routed or static site: real <a href>, so middle-click and crawlers work
<NavItem icon="dashboard" label="Dashboard" href="/dashboard" active={pathname === '/dashboard'} />
```

### Gotchas

- `icon` is ignored when `depth={1}`.
- The active marker is drawn at `left: -8px`, outside the button. Give the container at least 8px horizontal padding or the marker is clipped.
- Colors use shell tokens (`--shell-fg-*`, `--shell-surface`). On a light canvas the text has poor contrast; place NavItem on a shell-colored container.
- The button is `width: 100%`; constrain width with the container.
- `disabled` renders at 40% opacity with `pointer-events: none`. It is a button prop; a link (`href`) has no disabled state.
- With `href` the type is `NavItemLinkProps` and the ref is the `<a>`; without it, `NavItemButtonProps` and the `<button>`. The ref type is `HTMLButtonElement | HTMLAnchorElement`.
- The link variant resets `text-decoration` against a site's `a` / `a:hover` rules. A site rule as specific as `a:visited { color }` still wins over the item colour.
- `Sidebar` renders its own item buttons, not `NavItem`. Use one or the other.

---

## Sidebar

Left navigation column with titled sections, expandable parent items, a 256px/64px collapse toggle, an optional `AppTitle` header, and a footer slot.

```tsx
import { Sidebar } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `sections` | `SidebarSection[]` | required | Titled groups of items |
| `activeItemId` | `string` | — | Id of the highlighted item or child |
| `collapsed` | `boolean` | — | Controlled collapsed state (icon-only 64px mode). When omitted, the sidebar keeps its own state |
| `defaultCollapsed` | `boolean` | `false` | Initial collapsed state when `collapsed` is not provided (uncontrolled) |
| `onCollapse` | `(collapsed: boolean) => void` | — | Toggle clicked; receives the next value, controlled or not |
| `onSelectItem` | `(itemId: string, event: React.MouseEvent) => void` | — | Leaf item or child clicked. For a link, plain clicks only (not cmd/ctrl/shift/alt or middle clicks, or ones already `preventDefault`ed), before the browser follows it |
| `defaultExpandedIds` | `string[]` | — | Parents expanded on first render (uncontrolled) |
| `expandedIds` | `string[]` | — | Controlled set of expanded parents |
| `onExpandedChange` | `(ids: string[]) => void` | — | Called with the next expanded set |
| `showCollapseToggle` | `boolean` | `true` | Built-in toggle; ignored when `appTitle` is set |
| `appTitle` | `AppTitleProps` | — | Renders an `AppTitle` header hosting the toggle |
| `footer` | `ReactNode` | — | Content pinned to the bottom edge |
| `...divProps` | | | Remaining props spread onto the root `<div>` (ref forwarded) |

### Data types

#### SidebarSection

| Field | Type | Description |
| ----- | ---- | ----------- |
| `title` | `string` | Mono uppercase eyebrow, also the React key when set, so keep unique. Optional: leave it out for a section with no heading |
| `items` | `SidebarItem[]` | Items in the section |

#### SidebarItem

| Field | Type | Description |
| ----- | ---- | ----------- |
| `id` | `string` | Passed to `onSelectItem`; matched against `activeItemId` |
| `label` | `string` | Display text; becomes the `title` tooltip when collapsed |
| `icon` | `IconName` | 18px icon on top-level items; the only thing visible when collapsed |
| `count` | `number` | Mono count, right-aligned |
| `href` | `string` | Renders the item as `<a href>` (same classes, `aria-current="page"` when active). On a parent with `children`, the label is the link and the chevron is a separate expand/collapse button |
| `children` | `SidebarItem[]` | Sub-items, nested to any depth, each level indented one step further; makes the item an expandable parent. Without `href` or `selectable` the whole parent is the toggle. Collapsed, only the top level shows |
| `selectable` | `boolean` | A parent without `href` that also selects: its label calls `onSelectItem` (and `activeItemId` can highlight it) and its chevron, a separate button, expands and collapses. A parent with `href` already does this. No effect without `children` |
| `kind` | `'item' \| 'status'` | `'status'` makes the row polite status text (`role="status"`) such as "Loading…": `label` is the text; no icon, count, chevron or click; `children` ignored. Hidden when collapsed. Default `'item'` |
| `title` | `string` | Tooltip for the row; defaults to `label` while collapsed |
| `ariaLabel` | `string` | Accessible name when it should say more than `label` ("Containers, 3 parts"). The chevron button of a link or selectable parent still names `label` |
| `attributes` | `SidebarItemAttributes` | `data-*` attributes set on the row's link or button (its text element for a status row), e.g. `{ 'data-testid': 'nav-home' }` |

### Usage

```tsx
<Sidebar
  sections={[
    {
      title: 'Workspace',
      items: [
        { id: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
        { id: 'pipelines', label: 'Pipelines', icon: 'pipeline', count: 17 },
      ],
    },
  ]}
  activeItemId={activeId}
  onSelectItem={setActiveId}
  showCollapseToggle={false}
/>
```

```tsx
// AppTitle header, collapse, controlled expansion, footer
<div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
  <Sidebar
    appTitle={{ title: 'Heimdall', version: 'v0.9.0' }}
    sections={[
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
        ],
      },
      {
        title: 'Tools',
        items: [{ id: 'settings', label: 'Settings', icon: 'settings' }],
      },
    ]}
    activeItemId={activeId}
    onSelectItem={setActiveId}
    collapsed={collapsed}
    onCollapse={setCollapsed}
    expandedIds={expandedIds}
    onExpandedChange={setExpandedIds}
    footer={<span className="font-mono text-xs">usr_ops_admin</span>}
  />
</div>
```

```tsx
// Links (static or server-rendered site): items render <a href>, so navigation works before
// any JavaScript loads. onSelectItem is optional.
<Sidebar
  sections={[
    {
      title: 'Notes',
      items: [
        { id: 'home', label: 'Home', icon: 'dashboard', href: '/' },
        {
          id: 'topics',
          label: 'Topics',
          icon: 'schema',
          children: [
            { id: 'graphs', label: 'Graphs', href: '/topics/graphs' },
            { id: 'layout', label: 'Layout', href: '/topics/layout' },
          ],
        },
      ],
    },
  ]}
  activeItemId={currentPageId}
  defaultExpandedIds={['topics']}
  showCollapseToggle={false}
/>
```

### Gotchas

- Clicking a parent (an item with `children`) toggles its expansion and does **not** call `onSelectItem`. Parents are not selectable, and stay buttons even with `href`; give the overview page its own leaf item if one is needed.
- A link item (`href`) calls `onSelectItem` on a plain click and lets the browser navigate; it does not call `preventDefault` itself. Modifier and middle clicks (open in a new tab) don't call `onSelectItem`. For client-side routing keep `href` (so the link still works without JavaScript and in a new tab) and route in the callback: `onSelectItem={(id, event) => { event.preventDefault(); navigate(hrefOf(id)) }}`.
- Without JavaScript (server HTML before hydration), parent items can't expand. Pass the parent of the current page in `defaultExpandedIds` so its children render in the server HTML.
- Expansion is uncontrolled by default. `defaultExpandedIds` is read once on mount. Passing `expandedIds` switches to controlled mode: the component only reflects that prop, so update it in `onExpandedChange` or toggles do nothing.
- `collapsed` is optional-controlled. Without it the sidebar holds its own state (seeded from `defaultCollapsed`) and the toggle works with no handler; with it, the toggle only calls `onCollapse(!collapsed)`. `onCollapse` is called either way. Hide the toggle with `showCollapseToggle={false}`.
- Collapsed mode hides section titles, labels, counts, chevrons, and child items. Items without an `icon` render as empty buttons, so give every top-level item an icon when collapse is enabled. Clicking a parent while collapsed still flips its expansion state, which shows up after expanding the sidebar.
- With `appTitle`: when expanded, the toggle sits in the AppTitle `action` slot; when collapsed, the AppTitle shows the mark only and the toggle renders below it. The AppTitle's `collapsed` always follows the sidebar's. Passing `appTitle.action` replaces the toggle while expanded, which leaves no collapse control in that state.
- The root uses `flex: 1; min-height: 0` with a fixed `width` (200ms width transition). Place it in a flex **column** container that has a height, as above. As a direct child of a flex row it grows past 256px to fill the free width.
- The nav area scrolls internally (`overflow-y: auto`); `footer` stays pinned below it with a top border.
- Inside `ShellLayout`, pass the brand through ShellLayout's `appTitle` prop rather than `sidebar.appTitle`; ShellLayout's value wins.

---

## Topbar

48px bar above the canvas with breadcrumbs, a leading slot, an optional search box with a shortcut hint, and a right-side actions slot.

```tsx
import { Topbar } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `breadcrumbs` | `BreadcrumbItem[]` | — | Trail separated by `/`; last item is current |
| `searchPlaceholder` | `string` | `'Search…'` | Search placeholder and its `aria-label` |
| `onSearch` | `(query: string) => void` | — | Fires per change of the search input. The box is drawn when this, `onSearchSubmit`, `searchValue` or `defaultSearchValue` is given |
| `searchValue` | `string` | — | Controls the search text; clear it with `searchValue=""` |
| `defaultSearchValue` | `string` | — | Starting text when uncontrolled |
| `onSearchSubmit` | `(query: string) => void` | — | Enter in the search input (not while an IME is composing) |
| `searchRef` | `Ref<HTMLInputElement>` | — | The search `<input>`, to focus it from a shortcut; null while the box is not drawn |
| `searchInputProps` | `InputHTMLAttributes & data-*` | — | Other attributes for the search input (`data-testid`, `name`, `aria-*`, `className`, `onKeyDown`); not `type`, `value`, `defaultValue` or `onChange` |
| `leadingContent` | `ReactNode` | — | Content before the breadcrumbs, e.g. workspace switcher |
| `searchHint` | `ReactNode` | — | Shortcut glyph inside the search box, e.g. `⌘K` |
| `mobileBreakpoint` | `number \| false` | `768` | Max-width in px for mobile mode; `false` disables |
| `children` | `ReactNode` | — | Actions in the right slot |
| `...divProps` | | | Remaining props spread onto the root `<div>` (ref forwarded) |

### Data types

#### BreadcrumbItem

| Field | Type | Description |
| ----- | ---- | ----------- |
| `label` | `string` | Display text |
| `href` | `string` | Renders an `<a>`; takes precedence over `onClick` |
| `onClick` | `() => void` | Renders a `<button>` when `href` is absent |

An item with neither `href` nor `onClick` renders as a static `<span>`.

### Usage

```tsx
<Topbar
  breadcrumbs={[
    { label: 'Workspace' },
    { label: 'Schema' },
    { label: 'life.organism' },
  ]}
/>
```

```tsx
// Leading slot, linked breadcrumbs, search with hint, actions
<Topbar
  leadingContent={
    <Button variant="ghost" size="sm" onClick={openWorkspaceSwitcher}>
      ws_production
    </Button>
  }
  breadcrumbs={[
    { label: 'Workspace', href: '/' },
    { label: 'Individuals', onClick: () => navigate('/individuals') },
    { label: 'ind_4f3a' },
  ]}
  searchPlaceholder="Filter individuals…"
  searchHint="⌘K"
  onSearch={setQuery}
>
  <Button variant="primary" size="sm">
    <Icon name="plus" size={14} /> Create
  </Button>
</Topbar>
```

```tsx
// Controlled search: clear it, submit it with Enter, focus it from a shortcut
const [search, setSearch] = useState('')
const searchRef = useRef<HTMLInputElement>(null)

<Topbar
  searchValue={search}
  onSearch={setSearch}
  onSearchSubmit={(q) => { openPalette(q); setSearch('') }}
  searchRef={searchRef}
  searchInputProps={{ 'data-testid': 'topbar-search' }}
/>
// searchRef.current?.focus()
```

### Gotchas

- The search input is uncontrolled unless `searchValue` is given. Controlled, it shows what you pass and `onSearch` reports each change (the field does not change until you set `searchValue`); `defaultSearchValue` only seeds an uncontrolled input. Debounce `onSearch` in the parent if filtering is expensive.
- The input carries `data-testid="topbar-search"` unless `searchInputProps` sets another. `searchInputProps.onKeyDown` runs before the Enter handling; `event.preventDefault()` there cancels `onSearchSubmit`.
- Mobile mode applies when the viewport is at or below `mobileBreakpoint` (`max-width` media query). The search box unmounts (an uncontrolled input's text is lost and `onSearch` is not called with `''`; a controlled `searchValue` stays in your state, and `searchRef.current` is null), the gap shrinks to 8px, and breadcrumbs truncate with ellipsis. Provide another search entry point, such as a `CommandPalette`, on small screens.
- `mobileBreakpoint={false}` keeps desktop layout at every width; a `data-mobile` attribute on the root overrides the built-in 768px media query, so custom breakpoints work too.
- `searchHint` is visual only (`pointer-events: none`). Register the keyboard shortcut yourself.
- The last breadcrumb gets `aria-current="page"` regardless of whether it is a link.
- Inside `ShellLayout`, below the breakpoint a menu button is prepended to `leadingContent`, and the topbar inherits ShellLayout's `mobileBreakpoint` unless the `topbar` config sets its own.

---

## TabBar

Canvas-surface horizontal tab strip with an amber underline on the active tab, optional count chips, and roving-focus keyboard navigation.

```tsx
import { TabBar } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `tabs` | `Tab[]` | `[]` | Tab definitions, in display order |
| `activeTabId` | `string` | `''` | Id of the selected tab |
| `onSelectTab` | `(tabId: string, event?: MouseEvent) => void` | — | Click or arrow/Home/End key selection. For a tab with `href`, a click passes the event and plain clicks only; keys pass none |
| `...divProps` | | | Remaining props spread onto the root `<div role="tablist">` (ref forwarded) |

### Data types

#### Tab

| Field | Type | Description |
| ----- | ---- | ----------- |
| `id` | `string` | Passed to `onSelectTab`; also the React key |
| `label` | `string` | Display text; does not wrap |
| `count` | `number` | Renders an `id-tag` Chip; `0` still renders |
| `disabled` | `boolean` | Not clickable; skipped by keyboard navigation |
| `href` | `string` | Renders the tab as `<a role="tab" href>`: cmd/ctrl-click opens a new tab without calling `onSelectTab`; a plain click calls it, then follows the link unless it calls `event.preventDefault()` |

### Usage

```tsx
<TabBar
  tabs={[
    { id: 'overview', label: 'Overview' },
    { id: 'details', label: 'Details' },
    { id: 'history', label: 'History' },
  ]}
  activeTabId={activeTabId}
  onSelectTab={setActiveTabId}
/>
```

```tsx
// Counts, a disabled tab, and a panel rendered by the parent
<>
  <TabBar
    aria-label="Service filters"
    tabs={[
      { id: 'all', label: 'All', count: 248 },
      { id: 'running', label: 'Running', count: 12 },
      { id: 'archived', label: 'Archived', disabled: true },
    ]}
    activeTabId={activeTabId}
    onSelectTab={setActiveTabId}
  />
  <div role="tabpanel">{activeTabId === 'running' ? <RunningServices /> : <AllServices />}</div>
</>
```

```tsx
// Tabs that are links; route client-side on a plain click
<TabBar
  tabs={[
    { id: 'overview', label: 'Overview', href: '/classes/cls_organism' },
    { id: 'history', label: 'History', href: '/classes/cls_organism/history' },
  ]}
  activeTabId={activeTabId}
  onSelectTab={(id, event) => {
    event?.preventDefault()
    navigate(tabHref(id))
  }}
/>
```

### Gotchas

- Fully controlled: the active tab only changes when the parent updates `activeTabId`.
- Keyboard selection follows focus: ←/→ (wrapping), Home and End move focus **and** call `onSelectTab`. Disabled tabs are skipped.
- Only the active tab has `tabIndex={0}`. If `activeTabId` matches no enabled tab (including the `''` default), the strip is unreachable with the Tab key; always pass a valid initial id.
- TabBar renders no panels and sets no `aria-controls`; render the content yourself.
- Disabled tabs use `aria-disabled` rather than the native `disabled` attribute and render at 50% opacity.
- Count chips turn amber on the active tab.
- Colors use canvas tokens (`--canvas-border`, `--canvas-fg-*`); TabBar belongs on the canvas, not the shell.
- Tabs do not wrap or scroll; a long tab list overflows its container.
