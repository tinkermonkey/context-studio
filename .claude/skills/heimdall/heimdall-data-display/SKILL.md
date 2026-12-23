---
name: heimdall-data-display
description: Heimdall component guide for Data Display: StatTile, StatGrid, Table, Pagination, KVGrid, InspectorPanel, ResultCard, AssetCard, AssetGrid, MapCanvas, EmptyState
---

Import all components from `@tinkermonkey/heimdall-ui`. Import the CSS once at your app entry point:

```tsx
import '@tinkermonkey/heimdall-ui/css'
```

## StatTile

KPI tile with a colored left bar, optional delta, sparkline, icon and meta line.

```tsx
import { StatTile } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `label` | `string` | `''` | Monospace eyebrow label, rendered uppercase |
| `value` | `string \| number` | `''` | Primary metric value |
| `color` | `'emerald' \| 'amber' \| 'rose' \| 'cyan' \| 'violet' \| 'neutral'` | `'cyan'` | Left bar and sparkline color (`StatusColor`) |
| `delta` | `{ value: number; label?: string; direction?: 'up' \| 'down' }` | — | Trend line under the value |
| `icon` | `IconName` | — | 14px icon in the header, right of the label |
| `sparkData` | `number[]` | — | Sparkline data points (88×28) |
| `meta` | `ReactNode` | — | Secondary text in the footer |
| `metaIcon` | `IconName` | — | 12px icon before `meta` |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Usage

```tsx
<StatTile label="UPTIME" value="99.9%" />
```

```tsx
<StatTile
  label="LATENCY"
  value="42 ms"
  color="violet"
  icon="clock"
  delta={{ value: 3, label: 'vs yesterday', direction: 'down' }}
  sparkData={[55, 48, 52, 44, 42, 45, 42]}
  meta="p95, last 30 days"
  metaIcon="clock"
/>
```

### Gotchas

- `delta.direction` decides both the sign and the color: `'up'` (the default) renders `+` in emerald, `'down'` renders `−` in rose. The sign of `delta.value` is ignored (`Math.abs`). There is no "down is good" option, so a falling latency still reads rose.
- `aria-label` defaults to `` `${label}: ${value}` ``; pass `aria-label` to override.
- The footer only renders when `delta` or `meta` is set; `metaIcon` without `meta` renders nothing.
- The sparkline uses the tile's `color`; it cannot be colored separately.

---

## StatGrid

Responsive grid for a row of `StatTile`s (14px gap).

```tsx
import { StatGrid } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `columns` | `number` | `4` | Column count at full width (1–6) |
| `children` | `ReactNode` | required | `StatTile` elements |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Usage

```tsx
<StatGrid>
  <StatTile label="CPU" value="42%" color="cyan" />
  <StatTile label="MEMORY" value="62%" color="violet" />
  <StatTile label="REQUESTS" value="1.2M" color="emerald" />
  <StatTile label="ERRORS" value="3" color="rose" />
</StatGrid>
```

```tsx
<StatGrid columns={2}>
  <StatTile label="STORAGE_USED" value="4.2 TB" color="emerald" />
  <StatTile label="STORAGE_FREE" value="8.1 TB" color="cyan" />
</StatGrid>
```

### Gotchas

- Only `columns` 1–6 have CSS (`stat-grid--cols-N`); any other value leaves the grid without `grid-template-columns`, so tiles stack in one column.
- Columns collapse responsively: at ≤1400px 4/5/6 become 3/4/5; at ≤1024px 3–6 become 2; at ≤640px everything is 1 column.

---

## Table

Generic data table with sortable headers, checkbox selection, clickable rows, a loading state and custom cell rendering.

```tsx
import { Table, type Column, type TableSort } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `columns` | `Column<T>[]` | required | Column definitions |
| `data` | `T[]` | required | Row objects |
| `rowKey` | `keyof T \| ((row: T, index: number) => string \| number)` | required | Field or function giving a unique row key |
| `selectable` | `boolean` | `false` | Adds a checkbox column and select-all header |
| `selectedRows` | `(string \| number)[]` | `[]` | Selected row keys (controlled) |
| `onSelectRows` | `(rowKeys: (string \| number)[]) => void` | — | Called with the next selected keys |
| `onRowClick` | `(row: T, rowKey: string \| number, event?: MouseEvent) => void` | — | Makes rows clickable and focusable. For a row with `rowHref`, called for plain clicks only, with the event |
| `rowHref` | `(row: T, index: number) => string \| undefined` | — | Makes a row a real link: an anchor in the first data cell covers the row and is its tab stop. Return `undefined` for a row with no link |
| `sort` | `TableSort \| null` | — | The sorted column and direction (controlled); `null` is no sort. Without it the table holds the sort itself |
| `defaultSort` | `TableSort \| null` | `null` | The sort the table starts with when `sort` is not given |
| `onSortChange` | `(sort: TableSort \| null) => void` | — | Called with the next sort when a sortable header is activated; `null` when it clears |
| `onSort` | `(key: string, direction: 'asc' \| 'desc' \| null) => void` | — | **Deprecated**, use `onSortChange`. Still called when a sortable header is activated |
| `rowProps` | `(row: T, index: number) => TableRowAttributes \| undefined` | — | Per-row attributes: `className` (added to the row's classes), `data-*`, `aria-*`, `style`, `id`. `onClick`, `onKeyDown` and `tabIndex` stay the table's (use `onRowClick`) |
| `loading` | `boolean` | `false` | Draws `loadingRows` skeleton rows in place of the rows and sets `aria-busy`; `emptyState` is not shown |
| `loadingRows` | `number` | `5` | Skeleton rows drawn while `loading` |
| `emptyState` | `ReactNode` | — | Single full-width row shown when `data` is empty (and not `loading`) |
| `footer` | `ReactNode` | — | Drawn below the rows in a `<tfoot>` row that spans every column, e.g. a `Pagination`. The table draws the border between the rows and the footer. Nothing is drawn for `null`, `false` or a component that renders nothing |
| `className` | `string` | `''` | Extra class on the `<table>` |

`TableProps` also takes the `<table>`'s own attributes (`data-testid`, `aria-label`, `id`, `style`, ...), put on the `<table>`.

`TableSort` (exported) is `{ key: string; direction: 'asc' | 'desc' }`.

### Data types

`Column<T>` (exported):

| Field | Type | Description |
| ----- | ---- | ----------- |
| `key` | `keyof T` | Field read from each row |
| `label` | `string` | Header text, rendered uppercase mono |
| `sortable` | `boolean` | Header becomes clickable and focusable |
| `width` | `string` | CSS width for the header cell |
| `render` | `(value: T[keyof T], row: T, index: number) => ReactNode` | Custom cell content |

### Usage

```tsx
type Host = { id: string; name: string; status: string; cpu: string }

const hosts: Host[] = [
  { id: 'svc_ingest', name: 'nyx-01', status: 'running', cpu: '34%' },
  { id: 'svc_query', name: 'helios-01', status: 'stopped', cpu: '0%' },
]

<Table
  columns={[
    { key: 'name', label: 'Host' },
    { key: 'status', label: 'Status' },
  ]}
  data={hosts}
  rowKey="id"
/>
```

```tsx
const STATUS_COLOR: Record<string, 'emerald' | 'amber' | 'neutral'> = {
  running: 'emerald',
  degraded: 'amber',
  stopped: 'neutral',
}

const columns: Column<Host>[] = [
  {
    key: 'name',
    label: 'Host',
    sortable: true,
    render: (v) => <span className="font-mono">{String(v)}</span>,
  },
  {
    key: 'status',
    label: 'Status',
    render: (v) => <Chip variant={STATUS_COLOR[String(v)] ?? 'neutral'}>{String(v)}</Chip>,
  },
  { key: 'cpu', label: 'CPU', sortable: true, width: '96px' },
]

function HostTable() {
  const [selected, setSelected] = useState<(string | number)[]>([])
  const [sort, setSort] = useState<TableSort | null>(null)

  const rows = sort
    ? [...hosts].sort((a, b) => {
        const key = sort.key as keyof Host
        const cmp = String(a[key]).localeCompare(String(b[key]))
        return sort.direction === 'asc' ? cmp : -cmp
      })
    : hosts

  return (
    <Table
      columns={columns}
      data={rows}
      rowKey="id"
      selectable
      selectedRows={selected}
      onSelectRows={setSelected}
      onRowClick={(row) => console.log(row.id)}
      sort={sort}
      onSortChange={setSort}
      emptyState="No hosts match these filters."
    />
  )
}
```

```tsx
// Loading, attributes, and a server-sorted, paged list that keeps its selection across pages
<Table
  columns={columns}
  data={pageRows}
  rowKey="id"
  loading={isFetching}
  aria-label="Hosts"
  data-testid="hosts"
  rowProps={(host) => ({ className: host.status === 'stopped' ? 'is-stopped' : undefined, 'data-host': host.id })}
  sort={sort}                    // from the URL; set it to null to reset
  onSortChange={setSortInUrl}
  selectable
  selectedRows={selected}        // may hold keys of rows on other pages
  onSelectRows={setSelected}     // select-all adds or removes only the rows on this page
/>
```

```tsx
// Rows that are links: cmd/ctrl-click opens a new tab; a plain click calls onRowClick, then follows the link
<Table
  columns={columns}
  data={hosts}
  rowKey="id"
  rowHref={(host) => `/hosts/${host.id}`}
  onRowClick={(host, _key, event) => {
    event?.preventDefault() // route client-side instead of following the link
    navigate(`/hosts/${host.id}`)
  }}
/>
```

### Gotchas

- **The table never sorts `data`.** It only tracks which header is active and draws the arrow; sort the array yourself in `onSortChange`. Clicking the same header cycles asc → desc → none (`null`).
- Sort is controllable: pass `sort` (`null` for none) and the table shows it and only reports clicks, so a list can start sorted from the URL and be reset by its owner; without `sort` the table holds it, from `defaultSort`. `onSort(key, direction)` still works but is deprecated.
- Selection is fully controlled: without `onSelectRows`, checkboxes do not change. Select-all is about the rows in `data`: it adds their keys to `selectedRows` (or removes only those) and leaves other keys alone, so a paged table keeps the selection from other pages. The header checkbox is checked when every rendered row is selected and indeterminate when only some are; keys not in `data` are not counted.
- `loading` replaces the rows with skeleton rows (hidden from assistive technology; the table carries `aria-busy`), keeps the header, disables select-all, and hides `emptyState`. A screen reader is told "Loading" by a visually hidden `role="status"` element the table renders after the `<table>` while `loading` is set (outside the table, because `aria-busy` holds back announcements from inside it); nothing more is drawn, so the table is the same size and look, though the container holds one extra child element after the `<table>` while `loading` (a `:last-child` or `> * + *` rule on the container sees it). Skeleton rows are as tall as a one-line row. The rows are hidden while `loading`, whatever `data` holds.
- With `onRowClick`, rows get `tabIndex={0}` and Enter/Space trigger the click. Clicking a checkbox does not fire `onRowClick`.
- With `rowHref`, a linked row is not a tab stop itself: its anchor is (Enter follows the link). Other buttons and links in the row stay clickable above the covering anchor. A row `rowHref` returns `undefined` for keeps the `onRowClick` behaviour.
- The `rowHref` anchor wraps the first data cell's content and gives the link its name, so that column's `render` must return text or non-interactive content (no links or buttons: they would nest inside the anchor), and a first cell with no text is a link with no name. Put actions in another column.
- When `data` is empty and `emptyState` is unset, the body renders nothing — no placeholder row.
- `TableProps` extends the `<table>`'s attributes and they go on the `<table>`; `rowProps` does the same for a row. A `ref` is forwarded to the `<table>`.
- `footer` takes the whole footer content, not a row: pass `<Pagination />` (or any node) and the table wraps it in the `<tfoot>` row and draws the divider, so the content needs no border or background of its own. A footer stays while `loading` and under an `emptyState`.
- The table has `overflow: hidden` and `width: 100%`; wrap it in a scroll container for wide data.

---

## Pagination

Pager for a list shown a page at a time: "51–100 of 208", "Page 2 of 5", previous and next buttons and an optional "Rows" size picker. Page-based (`page` counts from 1). It keeps no state: the owner holds `page` and `pageSize`.

```tsx
import { Pagination } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `page` | `number` | — | Current page, from 1. A page past the last is shown as the last |
| `pageSize` | `number` | — | Rows on a page |
| `total` | `number` | — | Rows in all. With `0` nothing is rendered |
| `onPageChange` | `(page: number) => void` | — | Called with the page previous or next asks for (from 1) |
| `pageSizes` | `number[]` | — | Sizes for the "Rows" picker. It shows only together with `onPageSizeChange`, and not with `compact`. The current `pageSize` is offered even when it is not listed |
| `onPageSizeChange` | `(pageSize: number) => void` | — | Called with the size the picker chose (a number) |
| `compact` | `boolean` | `false` | For a narrow card: drops "Page X of Y" and the size picker |
| `aria-label` | `string` | `'Pagination'` | Name of the `<nav>`; give each pager its own name when a page holds more than one |
| `className` | `string` | `''` | Extra class on the `<nav>` |

`PaginationProps` also takes the `<nav>`'s own attributes (`id`, `data-testid`, `style`, ...). A `ref` is forwarded to the `<nav>`.

### Example

```tsx
function HostList() {
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(50)
  const { rows, total, isFetching } = useHosts({ page, pageSize })

  return (
    <Table
      columns={columns}
      data={rows}
      rowKey="id"
      loading={isFetching}
      footer={
        <Pagination
          page={page}
          pageSize={pageSize}
          total={total}
          onPageChange={setPage}
          pageSizes={[25, 50, 100]}
          onPageSizeChange={(size) => {
            setPageSize(size)
            setPage(1)
          }}
        />
      }
    />
  )
}

// In a narrow card, outside a table
<Pagination compact page={page} pageSize={20} total={total} onPageChange={setPage} />
```

### Gotchas

- **It is page-based, not offset-based.** For a server that takes an offset, send `(page - 1) * pageSize`.
- **Reset the page when the size changes.** A new `pageSize` changes the page count; the component does not call `onPageChange` for you, so set `page` back to 1 in `onPageSizeChange` (or wherever the new size lands).
- The range ("51–100 of 208") is a polite live region, read whole, so a screen reader announces it when the page changes. "Page 2 of 5" is not announced.
- Previous and next are native buttons with `aria-label`s "Previous page" and "Next page", disabled at the ends. When the one just used becomes disabled, focus moves to the other, so a keyboard user is not dropped on the page. There are no first or last buttons.
- The `<nav>` is labelled "Pagination" by default. With two pagers on one page, pass `aria-label` ("Hosts pages", "Events pages") so the landmarks differ.
- It draws no border and no padding of its own: `Table`'s `footer` slot supplies both, and in a card the card does.
- Render the pager only with data you have a `total` for. While the first page loads, `total` is unknown: pass `0` (nothing renders) or keep the last known total, rather than a guess.
- The size picker is a `Select`; its panel renders in a portal, opening upward, so the table's clipping does not cut it off.

---

## KVGrid

Two-column key/value list for entity metadata, rendered as `<dl>`/`<dt>`/`<dd>`.

```tsx
import { KVGrid, type KVGridRow } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `rows` | `KVGridRow[]` | `[]` | Key/value pairs |
| `keyWidth` | `number \| string` | `130px` (CSS) | Key column width; number is px |
| `...dlProps` | | | Remaining props spread onto the root `<dl>` |

### Data types

`KVGridRow`:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `key` | `string` | Key label; also the React key, so must be unique |
| `value` | `ReactNode` | Value content |

### Usage

```tsx
<KVGrid
  rows={[
    { key: 'hostname', value: 'nyx-01.internal' },
    { key: 'ip_address', value: '192.168.1.100' },
    { key: 'cpu_cores', value: '16' },
  ]}
/>
```

```tsx
<KVGrid
  keyWidth="30%"
  rows={[
    { key: 'class_id', value: <code>cls_4f3a</code> },
    { key: 'status', value: <Chip variant="emerald">running</Chip> },
  ]}
/>
```

### Gotchas

- Keys render uppercase mono via CSS; pass lowercase snake_case.
- `keyWidth` sets `grid-template-columns` inline and is merged over any `style` you pass; `keyWidth={0}` is treated as unset.
- Duplicate `key` strings produce duplicate React keys.

---

## InspectorPanel

Full-height details panel for one entity: eyebrow, title, id, version pill, header actions, and a scrolling body of sections.

```tsx
import { InspectorPanel } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `title` | `string` | required | Primary heading |
| `id` | `string` | required | Entity identifier shown under the title |
| `eyebrow` | `string` | `''` | Uppercase mono label above the title |
| `version` | `number` | — | Shown in an amber `VersionPill` next to `id` |
| `actions` | `ReactNode` | — | Header action buttons |
| `children` | `ReactNode` | — | `InspectorPanel.Section` / `InspectorPanel.PropertySection` |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Usage

```tsx
<InspectorPanel eyebrow="CLASS" title="Organism" id="cls_4f3a">
  <InspectorPanel.Section title="Properties">
    <KVGrid rows={[{ key: 'domain', value: 'life' }]} />
  </InspectorPanel.Section>
</InspectorPanel>
```

```tsx
<div style={{ height: 480 }}>
  <InspectorPanel
    eyebrow="SCHEMA"
    title="cls_organism"
    id="cls_4f3a"
    version={2}
    actions={
      <Button variant="ghost" size="sm" icon aria-label="Edit class">
        <Icon name="edit" size={14} />
      </Button>
    }
  >
    <InspectorPanel.PropertySection
      title="Fields"
      count={3}
      actionIcon={<Icon name="plus" size={12} />}
      actionLabel="Add field"
      onAction={() => setAddingField(true)}
      rows={[
        { key: 'name', value: 'string', usageCount: 47 },
        { key: 'status', value: 'enum', usageCount: 47 },
        { key: 'created_at', value: 'datetime', usageCount: 12 },
      ]}
    />
    <InspectorPanel.Section title="Tags" count={2}>
      <div className="flex gap-1">
        <Chip form="id-tag">production</Chip>
        <Chip form="id-tag">critical</Chip>
      </div>
    </InspectorPanel.Section>
  </InspectorPanel>
</div>
```

### Compound subcomponents

#### InspectorPanel.Section

Generic titled section; the title line shows `· count` when `count` is set.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `title` | `string` | required | Section heading |
| `count` | `number` | — | Shown after the title as `· N` |
| `actions` | `ReactNode` | — | Right-aligned header actions |
| `children` | `ReactNode` | — | Section content |
| `...divProps` | | | Remaining props spread onto the section `<div>` |

#### InspectorPanel.PropertySection

Section that renders `rows` as key / value / usage lines, with an optional icon button in the header.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `title` | `string` | required | Section heading |
| `rows` | `PropertyRow[]` | required | Rows to list |
| `count` | `number` | — | Count shown after the title |
| `actionIcon` | `ReactNode` | — | Content of the header button |
| `actionLabel` | `string` | — | `aria-label` of the header button |
| `onAction` | `() => void` | — | Header button handler; button renders only when set |
| `...divProps` | | | Remaining props spread onto the section `<div>` |

### Data types

`PropertyRow` (exported):

| Field | Type | Description |
| ----- | ---- | ----------- |
| `key` | `string` | Property name; also the React key |
| `value` | `string` | Property value or type |
| `usageCount` | `number` | Renders `used N` when set |

### Gotchas

- `InspectorPanel.Section` and `InspectorPanel.PropertySection` throw if rendered outside an `<InspectorPanel>`.
- `id` is display text only — it is consumed by the component and **not** set as the DOM `id` attribute.
- The root is `height: 100%` with a scrolling body; give the parent a definite height (e.g. a `SplitPane` pane or fixed-height wrapper) or the body will not scroll.
- `version` renders only when defined, so `version={0}` still shows a pill. The pill shows the number as-is, with no `v` prefix.
- `Section` omits its content wrapper when `children` is falsy; `PropertySection` omits the row list when `rows` is empty.
- Give the `PropertySection` button an `actionLabel` — it is icon-only and that is its only accessible name.

---

## ResultCard

Search or retrieval result: source, version, relevance score bar, snippet, provenance and row actions.

```tsx
import { ResultCard, type ResultCardProvenance } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `domain` | `string` | required | Drives the left bar and dot color; not displayed |
| `source` | `string` | required | Source identifier in the header |
| `snippet` | `ReactNode` | required | Matched content preview |
| `version` | `string` | — | Shown in a `VersionPill` after the source |
| `score` | `number` | — | Relevance 0–1; shows value and bar |
| `provenance` | `ResultCardProvenance` | — | Collection / document / section footer |
| `actions` | `ResultCardAction[]` | — | Ghost buttons in the footer; an action with `href` is a link (see Data types) |
| `onOpen` | `() => void` | — | Makes the card clickable and focusable |
| `selected` | `boolean` | `false` | Amber border and raised background |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Data types

`ResultCardAction` (exported) is a button action or a link action:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `label` | `string` | Button text |
| `icon` | `IconName` | Leading icon |
| `onClick` | `() => void` | Button action: required, called with no arguments |
| `href` | `string` | Link action: renders a link-form Button. `onClick` is then optional, gets the event and runs for plain clicks only |
| `target`, `rel` | `string` | Link action only; `rel` defaults to `noopener noreferrer` for `target="_blank"` |

`ResultCardProvenance` (exported):

| Field | Type | Description |
| ----- | ---- | ----------- |
| `collection` | `string` | Shown as "Collection" |
| `document` | `string` | Shown as "Document" |
| `section` | `string` | Shown as "Section" |

### Usage

```tsx
<ResultCard
  domain="software"
  source="repo/heimdall-ui"
  snippet="export function useWorkspaceContext() { ... }"
/>
```

```tsx
function ResultList() {
  const [selectedId, setSelectedId] = useState<string>('res_01')
  const results = [
    { id: 'res_01', domain: 'life', source: 'pubmed/reference_genome', version: '2.5.0', score: 0.87, snippet: 'GRCh38 represents the consensus sequence of 3.2 billion base pairs.' },
    { id: 'res_02', domain: 'climate', source: 'noaa/climate_db', score: 0.76, snippet: 'Global mean temperature anomaly 2024: +1.31 °C.' },
  ]

  return (
    <div className="flex flex-col gap-3">
      {results.map((r) => (
        <ResultCard
          key={r.id}
          domain={r.domain}
          source={r.source}
          version={r.version}
          snippet={r.snippet}
          score={r.score}
          provenance={{ collection: 'publications', document: 'genome_assembly_2024.pdf', section: 'Methods' }}
          selected={selectedId === r.id}
          onOpen={() => setSelectedId(r.id)}
          actions={[
            { label: 'Copy', icon: 'copy', onClick: () => copySnippet(r.id) },
            { label: 'Share', icon: 'share', onClick: () => shareResult(r.id) },
          ]}
        />
      ))}
    </div>
  )
}
```

### Gotchas

- `domain` is never shown as text. `life`, `climate`, `software`, `data` and `infrastructure` map to the `--dom-*` tokens for the left bar; any other value falls back to amber. The header dot color is a hash of the string, so it does not match the bar.
- `score` is expected in 0–1: the label is `score.toFixed(2)` and the bar is `score * 100` percent.
- `version` is rendered verbatim — pass `'2.5.0'`, not a number. The `aria-label` becomes `` `${source} v${version}` ``.
- With `onOpen`, the whole card is clickable, gets `tabIndex={0}`, and Enter/Space trigger it. Action buttons stop propagation, so they never trigger `onOpen`.
- An action with `icon` renders an icon-only button (`label` becomes its `title`); without `icon` the `label` text is shown.
- The provenance footer renders only when at least one provenance field is defined.
- Passing `style` replaces the inline `--domain-color` variable and drops the domain bar color; use `className` for styling.

---

## AssetCard

Thumbnail card for a document, image or cover asset, with title, subtitle, meta and an optional corner badge.

```tsx
import { AssetCard, type AssetThumb } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `thumb` | `AssetThumb` | required | Thumbnail descriptor (doc, cover or image) |
| `title` | `string` | required | Asset name, clamped to two lines |
| `subtitle` | `string` | — | Secondary line |
| `meta` | `ReactNode` | — | Footer text (size, updated time) |
| `badge` | `string` | — | Label over the thumbnail corner |
| `selected` | `boolean` | `false` | Amber border; also sets `aria-selected` |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Data types

`AssetThumb` (exported) is a union on `kind`:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `kind: 'doc'` | `{ kind: 'doc'; ext: string }` | Page glyph with an extension tab |
| `kind: 'cover'` | `{ kind: 'cover'; gradient: string; glyph: IconName }` | CSS gradient background with a 32px icon |
| `kind: 'image'` | `{ kind: 'image'; src: string; fallbackGlyph?: IconName }` | Image fill; icon shown if loading fails |

### Usage

```tsx
<AssetCard thumb={{ kind: 'doc', ext: 'pdf' }} title="architecture_guide.pdf" meta="5.2 MB" />
```

```tsx
<AssetCard
  thumb={{ kind: 'image', src: '/assets/ds_ingest_preview.png', fallbackGlyph: 'image' }}
  title="ds_ingest_preview"
  subtitle="Pipeline snapshot"
  meta="Updated 2 hours ago"
  badge="Latest"
  selected={selectedId === 'ast_01'}
  onClick={() => setSelectedId('ast_01')}
/>
```

### Gotchas

- Not interactive by itself: `onClick` works via the spread, but the card has no `tabIndex`, role or key handler. Add `tabIndex={0}`, an `onKeyDown`, and a role that supports `aria-selected` (e.g. `role="option"` inside a `role="listbox"` container) for keyboard selection.
- Doc tab colors exist for `pdf`, `doc`/`docx`, `xls`/`xlsx`, `ppt`/`pptx` and `txt` (case-insensitive); other extensions get a neutral tab. The tab shows `ext` uppercased.
- `cover.gradient` is any CSS `background` value (e.g. `'linear-gradient(135deg, #667eea, #764ba2)'`).
- Image fallback only shows when `fallbackGlyph` is set and the image errors (or `src` is empty); without it a broken image stays. Changing `src` resets the error state.
- The thumbnail is square (`aspect-ratio: 1`) and fills the card width; constrain width with a grid or wrapper.

---

## AssetGrid

Responsive grid container for `AssetCard`s.

```tsx
import { AssetGrid } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `columns` | `number` | `3` | Column count at full width |
| `gap` | `number` | `14` | Gap in px |
| `children` | `ReactNode` | required | `AssetCard` elements |
| `...divProps` | | | Remaining props spread onto the root `<div>` |

### Usage

```tsx
<AssetGrid>
  <AssetCard thumb={{ kind: 'doc', ext: 'pdf' }} title="architecture_guide.pdf" />
  <AssetCard thumb={{ kind: 'doc', ext: 'xlsx' }} title="q2_roadmap.xlsx" />
  <AssetCard thumb={{ kind: 'cover', gradient: 'linear-gradient(135deg, #667eea, #764ba2)', glyph: 'sparkles' }} title="design_tokens" />
</AssetGrid>
```

```tsx
<AssetGrid columns={4} gap={12} role="listbox" aria-label="Assets">
  {assets.map((a) => (
    <AssetCard
      key={a.id}
      role="option"
      tabIndex={0}
      thumb={a.thumb}
      title={a.title}
      meta={a.meta}
      selected={selectedId === a.id}
      onClick={() => setSelectedId(a.id)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') setSelectedId(a.id)
      }}
    />
  ))}
</AssetGrid>
```

### Gotchas

- Columns collapse responsively regardless of `columns`: at ≤1400px to `max(2, columns − 1)`, at ≤1024px to 2, at ≤640px to 1.
- `columns` and `gap` are applied as inline CSS variables; passing `style` replaces them and the grid loses its column count. Use `className` instead.

---

## MapCanvas

Pan/zoom Web Mercator map that renders pins, a track polyline, or a heatmap, over a grid or optional raster tiles.

```tsx
import { MapCanvas, type MapPin, type MapTrackPoint, type HeatmapDataPoint, type LatLng } from '@tinkermonkey/heimdall-ui'
```

### Props

`MapCanvasProps` is a union discriminated by `mode`; each mode requires its own data prop and types the others as `never`.

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `mode` | `'pins' \| 'track' \| 'heatmap'` | required | Which layer to render |
| `pins` | `MapPin[]` | `[]` | Markers; required when `mode="pins"` |
| `selectedPinId` | `string` | — | Highlighted pin (pins mode only) |
| `onSelectPin` | `(pinId: string \| null) => void` | — | Pin clicked, or `null` on Escape |
| `trackPoints` | `MapTrackPoint[]` | `[]` | Polyline points; required when `mode="track"` |
| `heatmapData` | `HeatmapDataPoint[]` | `[]` | Weighted points; required when `mode="heatmap"` |
| `heatmapColor` | `string` | `'rgb(var(--status-emerald))'` | Heatmap base color; any CSS color. Opacity varies per point, so a color that already has alpha renders fainter |
| `tileUrl` | `string \| ((x: number, y: number, z: number) => string)` | — | Raster tiles; grid pattern when unset |
| `bounds` | `[LatLng, LatLng]` | — | Initial area to frame; defaults to data extent |
| `scaleBar` | `boolean` | `false` | Shows a `Zoom: N.N` readout |
| `minZoom` | `number` | `0` | Minimum pan/zoom scale |
| `maxZoom` | `number` | `18` | Maximum pan/zoom scale |
| `onViewportChange` | `(viewport: { center: { lat: number; lng: number }; zoom: number }) => void` | — | Called on pan or zoom |
| `onModeChange` | `(mode: 'pins' \| 'track' \| 'heatmap') => void` | — | Shows a built-in Pins/Track/Heatmap switch |
| `...divProps` | | | Remaining props spread onto the root `<div>` (`onSelect` omitted) |

### Data types

`LatLng`:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `lat` | `number` | Latitude, decimal degrees |
| `lng` | `number` | Longitude, decimal degrees |

`MapPin`:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `id` | `string` | Unique id; used by `selectedPinId` |
| `lat` | `number` | Latitude |
| `lng` | `number` | Longitude |
| `label` | `string` | Text on the marker and popover title |
| `detail` | `ReactNode` | Popover body |
| `timestamp` | `string` | Popover line and part of the aria-label |

`MapTrackPoint`:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `lat` | `number` | Latitude |
| `lng` | `number` | Longitude |
| `timestamp` | `string` | Accepted but not rendered |

`HeatmapDataPoint`:

| Field | Type | Description |
| ----- | ---- | ----------- |
| `lat` | `number` | Latitude |
| `lng` | `number` | Longitude |
| `value` | `number` | Intensity; normalized min–max across the data set |

### Usage

```tsx
const pins: MapPin[] = [
  { id: 'site_nyc', lat: 40.7128, lng: -74.006, label: 'site_nyc' },
  { id: 'site_lon', lat: 51.5074, lng: -0.1278, label: 'site_lon' },
]

<div style={{ height: 480 }}>
  <MapCanvas mode="pins" pins={pins} />
</div>
```

```tsx
type MapMode = 'pins' | 'track' | 'heatmap'

function SiteMap({ pins, track, density }: { pins: MapPin[]; track: MapTrackPoint[]; density: HeatmapDataPoint[] }) {
  const [mode, setMode] = useState<MapMode>('pins')
  const [selectedPinId, setSelectedPinId] = useState<string | null>(null)

  const common = {
    scaleBar: true,
    onModeChange: setMode,
    tileUrl: 'https://tiles.example.internal/{z}/{x}/{y}.png',
  }

  return (
    <div style={{ height: 520 }}>
      {mode === 'pins' && (
        <MapCanvas
          {...common}
          mode="pins"
          pins={pins}
          selectedPinId={selectedPinId ?? undefined}
          onSelectPin={setSelectedPinId}
        />
      )}
      {mode === 'track' && <MapCanvas {...common} mode="track" trackPoints={track} />}
      {mode === 'heatmap' && <MapCanvas {...common} mode="heatmap" heatmapData={density} heatmapColor="#22d3ee" />}
    </div>
  )
}
```

### Gotchas

- Because of the discriminated union, switch modes by rendering a separate `<MapCanvas>` per mode (as above); passing `pins` together with `mode="track"` is a type error.
- The root is `width: 100%; height: 100%; min-height: 360px`. Give the parent a height.
- The initial view is fitted once, from `bounds` or else from the data extent, after the container is first measured: the data is framed with 60px padding (less in small containers) and centred. A single point opens at zoom level 12, and the fit never zooms in past level 16; with no data and no `bounds` the whole world is shown. Later changes to `bounds` or data do not re-fit.
- `minZoom`, `maxZoom` and the `zoom` passed to `onViewportChange` are the pan/zoom scale factor (1 = the fitted initial view), not slippy-map zoom levels. `center` is the map point under the middle of the view. The tile `z` sent to `tileUrl` is the integer slippy-map level nearest the zoom on screen, clamped to 0–28.
- A string `tileUrl` substitutes the first `{x}`, `{y}` and `{z}`. There is no default tile server; without `tileUrl` a grid pattern renders.
- Pin popovers open only from a click on a pin. Setting `selectedPinId` from outside highlights the pin but shows no popover. Escape closes the popover and calls `onSelectPin(null)` (it is on the overlay Escape stack, so inside a Modal the first Escape closes only the popover); clicking the map background does not deselect.
- The popover shows `label`, `timestamp` and `detail`, and traps focus while open.
- The map is focusable (`role="application"`): `+`/`-` zoom in or out by a factor of 1.2 about the view centre, arrow keys pan 20px. Wheel and pinch zoom anchor on the pointer. Passing `onKeyDown` or `onPointerDown` through the spread replaces the built-in keyboard and drag handling.
- `children` are not rendered; overlay your own controls from a positioned parent instead.
- The track line is always cyan. The heatmap draws 8–12px circles, alpha 0.12–1 by value, with a "Density" legend; the track mode shows a "Track" legend.

---

## EmptyState

The empty slot of a list, table, panel or page: an optional icon, a title, a line of text and one action, centred in the box that holds it.

```tsx
import { EmptyState } from '@tinkermonkey/heimdall-ui'
```

### Props

| Prop | Type | Default | Description |
| ---- | ---- | ------- | ----------- |
| `icon` | `IconName \| React.ReactElement` | — | An icon name, or an element, drawn above the title in a bordered square |
| `title` | `React.ReactNode` | — | What is empty, in a few words |
| `description` | `React.ReactNode` | — | One line on why, or what to do next; nodes allowed |
| `action` | `React.ReactNode` | — | A `Button`, or an `<a href>` |
| `compact` | `boolean` | `false` | Smaller padding and type, for a table cell or a panel |
| `...divProps` | | | Remaining props spread onto the root `<div>`; `role` defaults to `"status"` |

### Usage

```tsx
<Table columns={columns} data={[]} emptyState={<EmptyState compact title="No individuals match these filters." />} />
```

```tsx
<Panel title="Pipelines">
  <EmptyState
    icon="pipeline"
    title="No pipelines yet."
    description="A pipeline runs its steps in order on every push."
    action={<Button size="sm" onClick={openCreate}>New pipeline</Button>}
  />
</Panel>
```

### Gotchas

- It fills the width of its container and centres in it; give a full-page one a parent with a height.
- Write the title as a statement, not a greeting: "No individuals match these filters." Terse, no exclamation marks.
- It has `role="status"`, which a screen reader may announce when it appears; support for announcing a live region that is inserted already holding its text varies. If the announcement matters, keep a persistent `role="status"` container around the slot and render the `EmptyState` inside it. Pass `role` to change the default.

- `icon` is `aria-hidden`; the title carries the meaning. The title is a `<div>`, not a heading, so it adds nothing to the page outline.
