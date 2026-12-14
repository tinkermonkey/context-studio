# ux: front-end guide

Claude Code loads this file when you work in `ux/`. The repo-wide rules are in the root `CLAUDE.md`.

## Technology Stack

- **Language**: TypeScript
- **Build Tool**: Vite
- **Framework**: React
- **Components**: Heimdall (`@tinkermonkey/heimdall-ui`), TanStack Tables, TanStack Forms
- **Routing**: TanStack Router
- **State Management**: TanStack Query
- **UI State**: Zustand for complex UI state management
- **CSS Framework**: Tailwind CSS
- **Icons**: Lucide React
- **API Client**: Type-safe API client built with Axios and OpenAPI
- **Testing**: Vitest and React Testing Library; Playwright for E2E

## Code Structure

```text
/ux/
├── .env                            # Dev environment variables (not in git)
├── .env.example                    # Environment variables example (in git)
├── .env.production                 # Production environment variables (not in git, very sensitive)
├── README.md                       # Project documentation
├── tailwind.config.js              # Tailwind configuration
├── tsconfig.json                   # TypeScript config
├── package.json                    # Project dependencies and scripts
├── node_modules/                   # Managed by npm
├── src/                            # Source code
│   ├── api/                        # API client and services
│   │   ├── services/               # API service files
│   │   ├── hooks/                  # Custom React hooks for API interactions
│   │   └── types/                  # Type definitions for API responses
│   ├── components/                 # Reusable React components
│   │   ├── node_selectors/         # Components for selecting nodes
│   │   ├── node_tables/            # Components for displaying node tables
│   │   ├── ui/                     # UI components (buttons, inputs, etc.)
│   │   └── layout/                 # Layout components
```

## Code Style

- All markdown reports and summaries other than README.md should be placed in `documentation/task_reports/`
- Use `@/` as the base path for imports

## Best Practices

- Write clean, readable, and maintainable code
- When API signatures change, run `npm run generate-types` to regenerate API types, then update hooks and services
- `src/routeTree.gen.ts` is generated: never edit it by hand. The Vite plugin rewrites it on `npm run dev` and `npm run build`; after adding, renaming or removing a file in `src/routes/`, run `npm run generate-routes` to rewrite it without a build. `@tanstack/router-cli` is pinned to the release that uses the same `@tanstack/router-generator` as `@tanstack/router-plugin`, so both write the same file; move them together
- **UX design reference**: `ux/design/Context Studio.html` is the authoritative prototype — open in a browser and compare before implementing any page. The source is in `ux/design/cs/pages.jsx` (pages) and `ux/design/cs/app.jsx` (shell). Every JSX tag maps 1:1 to a `@tinkermonkey/heimdall-ui` import. Run `/context-studio-ux` for the full guide.

## CSS Architecture

### Cascade Layer Ordering

`src/index.css` declares an explicit layer order at the top that **must be preserved**:

```css
@layer properties, theme, base, components, utilities, heimdall, app, graph;
```

This ensures Heimdall component styles and app overrides win over Tailwind's base reset. The order matters because CSS cascade layers registered later have higher priority. If Tailwind's `@layer base` (which resets `border: 0px solid` on all elements) is registered after `heimdall`, it will override every Heimdall component border, background, and shadow. Always keep the explicit `@layer` declaration as the first rule in `index.css`.

### Heimdall Token Usage

Heimdall CSS variables store **raw RGB channel values** (e.g., `--canvas-fg-1: 11 18 32`), not complete color values. They **must** be wrapped in `rgb()` to produce valid CSS:

```css
/* correct */
color: rgb(var(--canvas-fg-1));
background: rgb(var(--canvas-bg));
border: 1px solid rgb(var(--canvas-border));

/* broken — produces invalid CSS: "color: 11 18 32" */
color: var(--canvas-fg-1);
```

This applies to all shell and canvas tokens (`--shell-bg`, `--canvas-fg-*`, `--canvas-border`, `--canvas-border-strong`, `--accent-primary`, `--status-*`, etc.). The only tokens that are already rgb()-wrapped and can be used directly are the aliases defined in `app-overrides.css` (e.g., `--accent-cyan`, `--accent-amber`).

### Heimdall Accent Color

Heimdall's native `--accent-primary` is **amber** (`#fbbf24`). The app's cyan palette is exposed via `--status-cyan` and aliased as `--accent-cyan` in `app-overrides.css`. Do not assume `--accent-primary` is cyan — use the explicit alias when you want cyan.

### Heimdall Component Skills

Before using any `@tinkermonkey/heimdall-ui` component, read the relevant skill file from `.claude/skills/heimdall/`. Each skill covers props, usage examples, and gotchas for a component group:

| Skill file | Components covered |
|---|---|
| `.claude/skills/heimdall/heimdall-shell/SKILL.md` | AppTitle, Titlebar, Statusbar, ShellLayout |
| `.claude/skills/heimdall/heimdall-primitives/SKILL.md` | Icon, Button, Chip, Badge, StatusBadge, VersionPill, SegmentedControl |
| `.claude/skills/heimdall/heimdall-navigation/SKILL.md` | NavItem, Sidebar, Topbar, TabBar |
| `.claude/skills/heimdall/heimdall-layout/SKILL.md` | Panel, SplitPane, PaneRail |
| `.claude/skills/heimdall/heimdall-inputs/SKILL.md` | TextInput, TextArea, NumberInput, Select, TriState, Field, FilterDropdown, EntityPicker, KeyValueEditor, OrderedList, RelationshipBuilder |
| `.claude/skills/heimdall/heimdall-overlays/SKILL.md` | Modal, ConfirmDialog, Toast, CommandPalette, WorkspaceSwitcherDialog, Drawer |
| `.claude/skills/heimdall/heimdall-data-display/SKILL.md` | StatTile, StatGrid, Table, KVGrid, InspectorPanel |
| `.claude/skills/heimdall/heimdall-page-patterns/SKILL.md` | PageHeader, FilterBar, ActivityTimeline, AlertStrip, QuickAccessGrid, QuickAccessTile, ConfigTile, PipelineCard, FormCallout, RowMenu |
| `.claude/skills/heimdall/heimdall-charts/SKILL.md` | Sparkline, LineChart, BarChart, BarV, BarH, StackedBar, Donut, PieChart, Heatmap, StatusTimeline, ProgressBar, MetricRow |
| `.claude/skills/heimdall/heimdall-graph/SKILL.md` | GraphCanvas (layouts: organic, orthogonal, force-clustered, radial-tree, galaxy, …), GraphNode, GraphEdge, GraphEdgeShape, GraphInspector, TopologyNode, HierarchyRow, HierarchyTree |
| `.claude/skills/heimdall/heimdall-chat/SKILL.md` | ChatMessage, ToolBlock, ThinkingBlock, ChatDivider, ChatSuggestions, ChatComposer, ChatContainer |
| `.claude/skills/heimdall/heimdall-observability/SKILL.md` | TraceViewer, LogStream, DiffViewer, HashSetDiff, SideBySideDiff, VersionTimeline, LineageRail |
| `.claude/skills/heimdall/heimdall-planning/SKILL.md` | Calendar, MiniCalendar, KanbanBoard |

The skill files are copied from the installed package (`ux/node_modules/@tinkermonkey/heimdall-ui/agent-skills/`); refresh them whenever Heimdall is upgraded.

## API Client Architecture

- Prefer type-safe clients generated from OpenAPI specs
- Use TanStack Query for state management and caching
- Implement proper error handling with custom error classes
- Structure API code in services layer with React hooks

## UI Architecture

1. **React**: All UX must be React components
2. **Heimdall**: Use Heimdall (`@tinkermonkey/heimdall-ui`) components for interface elements where possible
3. **Promote User Focus**: UX should be clean and focused without extraneous elements and decoration
4. **Error Handling**: Implement error catching within user workflows utilizing tools like useButterToast to communicate errors
5. **Asynchronous**: Where possible, user interactions should be asynchronous to maintain performance and statelessness
6. **CSS over inline styles**: Style with classes from `src/design-system/`. Before adding `style={{}}`, check for an existing utility class. If a pattern recurs more than once, add a class. Inline styles are only acceptable for values computed at runtime.
7. **New component checklist**: Every new interactive component must have: CSS class-based styling, `data-testid` on the root element, and ARIA roles (`role`, `aria-selected`, `aria-controls`, etc.) on any interactive element. A new `data-testid` fails the commit hook (`validate-selectors`) until it is registered: run `npm run validate-selectors -- --write` in `ux/`, replace the TODO descriptions it adds to `selector-registry.yaml`, and stage that file.

## Layout Patterns

**Pages with a detail drawer must use `SchemaPageLayout`.**  Every page that opens a detail panel when a row is selected must wrap its table and drawer in `SchemaPageLayout`, which applies the `split-2` CSS grid (`1fr 380px`). Never render the drawer as stacked content below the table. This applies to all data and schema pages — not just Phase 4 schema pages.

```tsx
<SchemaPageLayout
  data={filteredData}
  selectedId={selectedId}
  renderInspectorContent={(entity) => <MyDrawer ... />}
>
  <MyTable ... />
</SchemaPageLayout>
```

## Form Validation Behavior

**Validation errors must clear on `onChange`, not only on `onBlur`.**  After a failed submit reveals an error, the user expects it to disappear the moment they start correcting the field — not after they click away. Always clear field errors in the `onChange` handler:

```tsx
onChange={(e) => {
  setValue(e.target.value);
  setFieldError(undefined);  // required — do not leave this only in onBlur
}}
```

## Testing Strategy

- Unit tests for services and utilities
- Integration tests for React hooks and components
- Mock external dependencies (APIs, native modules)
- Separate test configs for different test types (API vs integration)
- Component unit tests must assert: correct CSS class names per variant, `data-testid` presence, and ARIA roles on interactive elements
- E2E tests: never use `waitForTimeout` — assert the expected DOM condition (class presence, attribute value, element visibility) and let Playwright poll
- **Drawer layout**: populated-state tests for pages with drawers must assert `container.querySelector('[data-testid="schema-page-layout"]')` is present when a row is selected
- **Validation error absence**: tests that verify error clearing must assert `expect(screen.queryByText("...error...")).not.toBeInTheDocument()` — asserting only that the input value changed is not sufficient

## Visual QA

**Run `/frontend-visual-qa` after implementing any new page, drawer, or form.** The skill takes screenshots in both light and dark canvas modes, verifies layout composition, tests form validation timing interactively, and audits test assertion completeness. It produces a structured pass/fail report. Do not consider frontend work done until this check passes.

<!-- generated-agents-section -->
