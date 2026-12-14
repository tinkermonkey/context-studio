# Test Plan: Schema Graph View

## Overview

The `/app/graph/schema` page (`ux/src/routes/app/graph/schema.tsx`, issue #1319) renders the
ontology alone, built from `GET /api/graph/schema-view` (`GraphAnalysisService.get_schema_view`).
**Only classes become nodes**; individuals and asserted relationships are left out. Concept schemes
are layers (lanes) and edges are property definitions with both a domain and a range class
(`edge_type: schema`, domain to range) and class to parent (`subclass_of`). The page shows one
taxonomy at a time.

This plan covers five flows: the default view and its counts, switching taxonomy, narrowing schemes,
selecting a class (inspector and "Properties with no range class"), and navigation between the data
graph and the schema graph (header links and the sidebar's Graph group).

### Behaviour verified in the source (drives the assertions)

- **Default taxonomy** (`ux/src/components/graph/schemaGraph.ts`, `defaultTaxonomyId`): the
  taxonomy with the most concept schemes **among taxonomies that have classes**; all of its schemes
  are shown (`schemeIds === null`). Layout defaults to `layered`.
- **Taxonomy dropdown** (`SchemaGraphToolbar.tsx`): Heimdall `FilterDropdown` in radio mode,
  searchable. It offers only taxonomies with at least one class (`taxonomiesWithClasses`). Picking a
  taxonomy resets the schemes to all and clears the selection. A radio pick closes the panel.
- **Scheme dropdown**: checkbox mode, searchable, every scheme of the taxonomy selected by default.
  Trigger summary: `All` when every scheme is selected, the scheme's title when exactly one is,
  else `<n> selected` (so `0 selected` when none is). The checkbox panel stays open after a click.
- **Slice** (`schemaSlice`): nodes are the taxonomy's classes in the chosen schemes; an edge is
  kept only when both endpoints are in the slice.
- **Counts**: `schema-graph-visible-counts` text is `"<n> classes · <m> edges"` (always `edges`,
  no singular form).
- **Empty slice**: `graph-canvas-empty` shows "No classes in the chosen schemes. Select more schemes."
- **Inspector** (`GraphNodeInspector`, no `onFocus` on this page, so there is no focus button):
  kind badge `Class`, Layer and Taxonomy rows. Its relationships come from **all** edges of the
  schema view (not just the slice), sorted by predicate. A schema edge's predicate is the property's
  `canonical_predicate`, else its `title` (the factory sends no `canonical_predicate`, so it is the
  title); a subclass edge's predicate is `subclass of`. Clicking a relationship target
  (`aria-label` starting `Navigate to <title>`) selects it and, if its scheme is filtered out, adds
  that scheme back (`navigateTo`).
- **Hidden selection**: a selected class whose scheme is filtered out is no longer shown as selected
  and the inspector returns to its empty text; `class-open-properties` is unmounted.
- **Open properties** (`ClassOpenProperties.tsx`, `data-testid="class-open-properties"`): heading
  "Properties with no range class"; lists title and identifier of each property whose domain is the
  class and which has no `range_class_id` (`GET /api/properties?domain_class_id=`); when there are
  none it reads "None: every property is drawn as an edge."
- **Legend** (`GraphCanvas` with `graphKind="schema"`): `graph-legend-layer` per scheme with
  visible classes, `graph-legend-property-count`, `graph-legend-subclass-count`. No
  `graph-legend-cross-layer-count` on this page.
- **Navigation**: data graph header link `graph-schema-link` ("Schema graph") goes to
  `/app/graph/schema`; schema graph header link `schema-graph-data-link` ("Data graph") goes to
  `/app/graph`. Sidebar Graph group (`ux/src/routes/app.tsx`, expanded by default) has children
  "Data graph" (`graph-data`) and "Schema graph" (`graph-schema`); the active item has
  `aria-current="page"` (`-app-navigation.ts` maps `/app/graph/schema` to `graph-schema` before
  `/app/graph`).

### DOM notes for the generator

- Same canvas DOM as the data graph (see `layered-graph-view.md`). Locate class nodes by role inside
  `graph-canvas`: `getByRole("button", { name: "Business Service (class)" })`; selection is
  `aria-pressed`. Do not use Heimdall's `graph-node-*` / `graph-edge-*` ids (not registered).
- Lanes (layered layout only): `graph-canvas` `.graph-lane[data-layer-id="<scheme id>"]`, reusing
  the `layerLane(page, schemeId)` helper pattern of `layered-graph-view.spec.ts`. Lane text is the
  **upper-cased** title then the class count, so match the title case-insensitively.
- Taxonomy options: `role="radio"` with `aria-checked`, inside `schema-graph-taxonomy-filter-panel`
  (opened by clicking `schema-graph-taxonomy-filter`, which has `aria-expanded`). Search box:
  `getByRole("textbox", { name: "Search taxonomies" })` inside the panel. Option accessible names
  start with the taxonomy title (identifier appended), so match `{ name: /^Enterprise Model/ }`.
- Scheme options: `role="option"` with `aria-selected`, inside `schema-graph-scheme-filter-panel`.
  Search box: `getByRole("textbox", { name: "Search schemes" })`. Names start with the scheme title.
  Close the panel by clicking the trigger again or pressing Escape.
- Search is a case-insensitive substring match on the label; non-matching options are removed from
  the DOM (count 0).
- `schema-graph-layout-toggle` is a radiogroup with radios Layered/Organic/Clustered/Orthogonal.
- Sidebar items carry **no** `data-testid` (see Open Questions). Locate them by role:
  `page.getByRole("navigation", { name: "Sidebar navigation" }).getByRole("button", { name: "Schema graph", exact: true })`.
  Labels are fixed nav copy, not mutable content.
- The inspector region is `node-inspector`; `class-open-properties` is its sibling inside the
  inspector column (not inside `node-inspector`).

## Scope

- **Entities involved**: Taxonomy, ConceptScheme (layers), Class, PropertyDefinition (with
  `domain_class_id` / `range_class_id`), Individual (seeded only to prove it is excluded)
- **Pages involved**: `/app/graph/schema`, `/app/graph`
- **External dependencies**: isolated backend on :8888 (`ux/e2e/global-setup.ts`, fresh DB);
  `GET /api/graph/schema-view`, `GET /api/graph/view` (data graph), `GET /api/properties?domain_class_id=`;
  seed endpoints `POST /api/taxonomies`, `/api/taxonomies/{id}/schemes`, `/api/schemes/{id}/classes`,
  `/api/properties`, `/api/individuals`. The `app-test` fixture wipes ontology data
  (`clearTestData`) before each test.

## Seed Data (shared `beforeEach`, all via factories)

| Var               | Factory call                                                                                                                     | Notes                                       |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| `ent`             | `createTaxonomy(page, { title: "Enterprise Model" })`                                                                            | default taxonomy (2 schemes with classes)   |
| `app`             | `createConceptScheme(page, ent.id, { title: "Application" })`                                                                    | lane A                                      |
| `biz`             | `createConceptScheme(page, ent.id, { title: "Business" })`                                                                       | lane B                                      |
| `appComponent`    | `createClass(page, app.id, { title: "Application Component" })`                                                                  |                                             |
| `bizService`      | `createClass(page, biz.id, { title: "Business Service" })`                                                                       |                                             |
| `bizProcess`      | `createClass(page, biz.id, { title: "Business Process" })`                                                                       |                                             |
| `customerService` | `createClass(page, biz.id, { title: "Customer Service", parent_class_id: bizService.id })`                                       | `subclass_of` edge                          |
| `realizes`        | `createPropertyDefinition(page, { identifier: "realizes", title: "Realizes", domain_class_id: appComponent.id, range_class_id: bizService.id })` | schema edge, across schemes                 |
| `triggers`        | `createPropertyDefinition(page, { identifier: "triggers", title: "Triggers", domain_class_id: bizProcess.id, range_class_id: bizService.id })`   | schema edge, within Business                |
| `ownerName`       | `createPropertyDefinition(page, { identifier: "owner-name", title: "Owner name", domain_class_id: appComponent.id })`             | **no range**: open property, never an edge  |
| `crm`             | `createIndividual(page, { title: "CRM System", class_ids: [appComponent.id] })`                                                  | must not appear on the schema graph         |
| `cat`             | `createTaxonomy(page, { title: "Product Catalog" })`                                                                             | second taxonomy with classes (1 scheme)     |
| `products`        | `createConceptScheme(page, cat.id, { title: "Products" })`                                                                       |                                             |
| `product`         | `createClass(page, products.id, { title: "Product" })`                                                                           |                                             |
| `category`        | `createClass(page, products.id, { title: "Category" })`                                                                          |                                             |
| `belongsTo`       | `createPropertyDefinition(page, { identifier: "belongs-to", title: "Belongs to", domain_class_id: product.id, range_class_id: category.id })`    | schema edge                                 |
| `draft`           | `createTaxonomy(page, { title: "Draft Model" })`                                                                                 | **no classes**                              |
| `draftSchemes`    | `createConceptScheme(page, draft.id, { title: "Draft One" })`, `"Draft Two"`, `"Draft Three"`                                    | 3 schemes: most schemes, yet not offered    |

Then `page.goto("/app/graph/schema")`, wait for `schema-graph-page` and `graph-canvas` visible and
`schema-graph-visible-counts` to have text `4 classes · 3 edges`.

### Expected views (from `get_schema_view` and `schemaSlice`)

Schema view edges (4): Realizes (App Component to Business Service), Triggers (Business Process to
Business Service), subclass of (Customer Service to Business Service), Belongs to (Product to
Category). `Owner name` has no range, so it is not an edge. `CRM System` is not a node.

| View                                     | Visible class nodes                                   | `schema-graph-visible-counts` | property / subclass legend |
| ---------------------------------------- | ----------------------------------------------------- | ----------------------------- | -------------------------- |
| Default (Enterprise Model, all schemes)  | App Component, Business Service, Business Process, Customer Service | `4 classes · 3 edges` | `2` / `1`                  |
| Enterprise Model, Business only          | Business Service, Business Process, Customer Service  | `3 classes · 2 edges`         | `1` / `1`                  |
| Enterprise Model, no schemes             | none (`graph-canvas-empty`)                           | `0 classes · 0 edges`         | legend absent              |
| Product Catalog (all schemes)            | Product, Category                                     | `2 classes · 1 edges`         | `1` / `0`                  |

## Test Cases

### Test Case 1: Default view opens on the taxonomy with the most schemes, in layered lanes, with counts

- **Preconditions**: seed data; on `/app/graph/schema`.
- **Steps**:
  1. Wait for `schema-graph-toolbar` and `graph-canvas` visible.
  2. Read the toolbar, canvas, legend and inspector without interacting.
- **Expected Result**:
  - `schema-graph-taxonomy-filter` contains "Enterprise Model" (not "Draft Model", which has more
    schemes but no classes); `schema-graph-scheme-filter` contains "All".
  - `schema-graph-layout-toggle` radio "Layered" has `aria-checked="true"`; `graph-canvas` has
    `data-layout="layered"`.
  - `schema-graph-visible-counts` has text `4 classes · 3 edges`.
  - In `graph-canvas`, buttons "Application Component (class)", "Business Service (class)",
    "Business Process (class)", "Customer Service (class)" are visible.
  - Count 0 in `graph-canvas`: "CRM System (individual)" (individuals excluded), "Product (class)"
    and "Category (class)" (other taxonomy).
  - `lane(<app.id>)` visible, matches `/application/i` and contains `1`; `lane(<biz.id>)` visible,
    matches `/business/i` and contains `3`.
  - `graph-layer-legend` visible; `graph-legend-layer` has count 2; `graph-legend-property-count`
    has text `2`; `graph-legend-subclass-count` has text `1`; `graph-legend-cross-layer-count` has
    count 0.
  - `schema-graph-shell` visible; `node-inspector` contains
    "Select a class to see its properties and relationships"; `class-open-properties` count 0.
- **Selectors Used**: `schema-graph-page`, `schema-graph-toolbar`, `schema-graph-taxonomy-filter`,
  `schema-graph-scheme-filter`, `schema-graph-layout-toggle`, `schema-graph-visible-counts`,
  `schema-graph-shell`, `graph-canvas`, `graph-layer-legend`, `graph-legend-layer`,
  `graph-legend-property-count`, `graph-legend-subclass-count`, `graph-legend-cross-layer-count`,
  `node-inspector`, `class-open-properties`, the lane (`.graph-lane[data-layer-id]`) (+ role locators)
- **Invariants Verified**: only classes are nodes (no individuals, taxonomies or schemes); schemes
  are lanes; schema edges need both domain and range; subclass_of edges are drawn; the default
  taxonomy is the one with the most schemes among taxonomies with classes; every scheme is shown
  by default; the layered layout is the default.

### Test Case 2: Switching taxonomy through the searchable taxonomy dropdown

- **Preconditions**: seed data; default view.
- **Steps**:
  1. Click "Business Service (class)" in `graph-canvas` (to prove the switch clears the selection).
  2. Click `schema-graph-taxonomy-filter`; assert `schema-graph-taxonomy-filter-panel` visible and
     the trigger has `aria-expanded="true"`.
  3. In the panel, assert radios `/^Enterprise Model/` (`aria-checked="true"`) and
     `/^Product Catalog/` (`aria-checked="false"`) are visible, radio `/^Draft Model/` has count 0,
     and the panel holds exactly 2 radios.
  4. Fill the "Search taxonomies" textbox with `catalog`.
  5. Click radio `/^Product Catalog/`.
- **Expected Result**:
  - After 4: radio `/^Product Catalog/` visible; radio `/^Enterprise Model/` count 0.
  - After 5: `schema-graph-taxonomy-filter-panel` hidden (radio pick closes it);
    `schema-graph-taxonomy-filter` contains "Product Catalog"; `schema-graph-scheme-filter`
    contains "All"; `schema-graph-visible-counts` = `2 classes · 1 edges`; "Product (class)" and
    "Category (class)" visible; "Business Service (class)" count 0; `lane(<products.id>)` visible,
    matches `/products/i` and contains `2`; `graph-legend-layer` count 1;
    `graph-legend-property-count` = `1`; `graph-legend-subclass-count` = `0`; `node-inspector`
    contains "Select a class to see its properties and relationships" (selection cleared).
  - Re-open the dropdown: the search box is empty (query resets on close) and both radios are
    listed again, `/^Product Catalog/` now `aria-checked="true"`.
- **Selectors Used**: `schema-graph-taxonomy-filter`, `schema-graph-taxonomy-filter-panel`,
  `schema-graph-scheme-filter`, `schema-graph-visible-counts`, `graph-canvas`,
  `graph-legend-layer`, `graph-legend-property-count`, `graph-legend-subclass-count`,
  `node-inspector`, the lane (+ role locators)
- **Invariants Verified**: one taxonomy at a time; only taxonomies with classes are offered;
  changing taxonomy resets schemes to all and clears the selection; search filters options.

### Test Case 3: Narrowing schemes hides their classes and edges; inspector navigation restores them

- **Preconditions**: seed data; default view.
- **Steps**:
  1. Click "Application Component (class)" in `graph-canvas`; assert it has `aria-pressed="true"`
     and `class-open-properties` is visible.
  2. Click `schema-graph-scheme-filter`; assert `schema-graph-scheme-filter-panel` visible with
     options `/^Application/` and `/^Business/`, both `aria-selected="true"`.
  3. Fill the "Search schemes" textbox with `app`; assert option `/^Application/` visible and
     option `/^Business/` count 0. Clear the textbox; both options visible again.
  4. Click option `/^Application/`; assert `aria-selected="false"`. Close the panel (Escape).
  5. Click "Business Service (class)" in `graph-canvas`; in `node-inspector` click the button
     named `/^Navigate to Application Component/`.
  6. Open the scheme panel again; click options `/^Application/` and `/^Business/` (both off);
     close the panel.
- **Expected Result**:
  - After 4: `schema-graph-scheme-filter` contains "Business";
    `schema-graph-visible-counts` = `3 classes · 2 edges`; "Application Component (class)" count 0;
    `lane(<app.id>)` count 0; `lane(<biz.id>)` visible; `graph-legend-layer` count 1;
    `graph-legend-property-count` = `1`; `graph-legend-subclass-count` = `1`. The hidden class is no
    longer selected: `node-inspector` contains
    "Select a class to see its properties and relationships" and `class-open-properties` count 0.
  - After 5: Application is added back by the navigation: `schema-graph-scheme-filter` contains
    "All"; counts `4 classes · 3 edges`; "Application Component (class)" visible with
    `aria-pressed="true"`; "Business Service (class)" `aria-pressed="false"`; `node-inspector`
    contains "Application Component".
  - After 6: `schema-graph-scheme-filter` contains "0 selected"; `graph-canvas-empty` visible and
    contains "No classes in the chosen schemes"; no class buttons in `graph-canvas`;
    `graph-layer-legend` count 0; `schema-graph-visible-counts` = `0 classes · 0 edges`.
- **Selectors Used**: `schema-graph-scheme-filter`, `schema-graph-scheme-filter-panel`,
  `schema-graph-visible-counts`, `graph-canvas`, `graph-canvas-empty`, `graph-layer-legend`,
  `graph-legend-layer`, `graph-legend-property-count`, `graph-legend-subclass-count`,
  `node-inspector`, `class-open-properties`, the lane (+ role locators)
- **Invariants Verified**: hiding a scheme removes its classes and every edge touching them; a
  class hidden by the filter is not selected; inspector navigation to a filtered-out class brings
  its scheme back; an empty scheme selection shows an explicit status, not a blank canvas.

### Test Case 4: Selecting a class shows the inspector and its properties with no range class

- **Preconditions**: seed data; default view.
- **Steps**:
  1. Click "Application Component (class)" in `graph-canvas`.
  2. Click "Business Service (class)".
  3. In `node-inspector`, click the button named `/^Navigate to Customer Service/`.
- **Expected Result**:
  - After 1: the button has `aria-pressed="true"`. `node-inspector` contains
    "Application Component", "Class", "Application" (Layer row), "Enterprise Model" (Taxonomy
    row) and "Realizes"; `node-inspector-relationship-count` = `1 relationship`; button
    `/^Navigate to Business Service/` visible; `node-inspector-open-page-link` visible;
    `node-inspector-focus-button` count 0 (no focus mode on this page).
    `class-open-properties` visible and contains "Properties with no range class",
    "Owner name" and "owner-name"; it does not contain "Realizes" (that property has a range).
  - After 2: Application Component `aria-pressed="false"`, Business Service `aria-pressed="true"`;
    `node-inspector` contains "Business Service", "Business", "Realizes", "Triggers",
    "subclass of"; `node-inspector-relationship-count` = `3 relationships`; buttons
    `/^Navigate to Application Component/`, `/^Navigate to Business Process/`,
    `/^Navigate to Customer Service/` visible. `class-open-properties` contains
    "None: every property is drawn as an edge." and no longer contains "Owner name".
  - After 3: "Customer Service (class)" `aria-pressed="true"`; `node-inspector` contains
    "Customer Service" and "subclass of"; `node-inspector-relationship-count` = `1 relationship`;
    `class-open-properties` contains "None: every property is drawn as an edge.";
    `schema-graph-visible-counts` still `4 classes · 3 edges`.
- **Selectors Used**: `graph-canvas`, `node-inspector`, `node-inspector-relationship-count`,
  `node-inspector-open-page-link`, `node-inspector-focus-button`, `class-open-properties`,
  `schema-graph-visible-counts` (+ role locators)
- **Invariants Verified**: the inspector reflects exactly one selected class; relationships include
  both directions and subclass_of; layer and taxonomy resolve from the scheme; a property with a
  domain and no range is listed under "Properties with no range class" and not drawn as an edge.

### Test Case 5: Navigation between the data graph and the schema graph

- **Preconditions**: seed data; start on `/app/graph` (wait for `graph-page` visible).
- **Steps**:
  1. Assert sidebar button "Data graph" has `aria-current="page"` and "Schema graph" has none.
  2. Click `graph-schema-link`.
  3. Click `schema-graph-data-link`.
  4. Click sidebar button "Schema graph".
  5. Click sidebar button "Data graph".
- **Expected Result**:
  - After 2: URL ends with `/app/graph/schema`; `schema-graph-page` visible; `graph-page` count 0;
    `schema-graph-visible-counts` = `4 classes · 3 edges`; sidebar "Schema graph" has
    `aria-current="page"`, "Data graph" has none.
  - After 3: URL ends with `/app/graph` (not `/schema`); `graph-page` visible; `schema-graph-page`
    count 0; sidebar "Data graph" has `aria-current="page"`.
  - After 4: URL ends with `/app/graph/schema`; `schema-graph-page` visible; sidebar "Schema graph"
    `aria-current="page"`.
  - After 5: URL ends with `/app/graph`; `graph-page` visible.
- **Selectors Used**: `graph-page`, `graph-schema-link`, `schema-graph-page`,
  `schema-graph-data-link`, `schema-graph-visible-counts`; sidebar items by role (see Open Questions)
- **Invariants Verified**: each graph's header links to the other; the sidebar Graph group reaches
  both pages and marks the active one; the schema graph is reachable without the data graph.

## Coverage Analysis

### CRUD Coverage

- **Create**: taxonomies, schemes, classes, property definitions (with and without range) and one
  individual via factories (setup only; the schema graph is read-only).
- **Read**: TC1-TC4 read `GET /api/graph/schema-view` (taxonomies, layers, class nodes, schema and
  subclass edges) and `GET /api/properties?domain_class_id=`; TC5 reads both graph pages.
- **Update / Delete**: not applicable; the page has no mutation UI. Out of scope.

### Edge Cases

- A taxonomy with the most schemes but no classes is neither the default nor offered (TC1, TC2).
- A property with a domain and no range is not an edge but is listed in the inspector (TC1, TC4).
- Individuals exist in the data but never appear (TC1).
- Empty scheme selection shows `graph-canvas-empty` (TC3).
- A selected class hidden by the scheme filter is deselected in the view (TC3).
- Inspector navigation into a filtered-out scheme re-adds it (TC3).
- Not covered (keep the suite small): inspector navigation to a class in another taxonomy (switches
  taxonomy), the error banner, the empty state with no classes at all, and layouts other than
  layered (covered by the data graph spec's TC5 on the same canvas).
- Concurrency / cascade deletes / orphaned relationships / reference integrity: not applicable to a
  read-only view (the backend drops edges whose endpoints are not nodes; leave to backend tests).

### Anti-Pattern Validations

- ✓ No fixed timeouts without conditions: every step waits on a DOM condition (visibility,
  `aria-checked`, `aria-selected`, `aria-pressed`, `aria-expanded`, `aria-current`, `data-layout`,
  counts text, URL).
- ✓ No hardcoded UUIDs: lane ids come from factory-returned scheme ids.
- ✓ No invented selectors: only registered test ids; Heimdall-internal ids (`graph-node-*`,
  `graph-edge-*`, `inspector-*`) unused; nodes, dropdown options and sidebar items located by role.
- ✓ No vacuous assertions: every step asserts a concrete count, attribute or text.
- ✓ No text selectors for mutable content: text only targets fixed seed titles and static copy.
- ✓ Cleanup: the `app-test` fixture runs `clearTestData` before each test; also call
  `clearTestData(page)` in `afterEach` per CRUD convention (it drains properties before classes).

## Open Questions

Non-blocking; the plan proceeds with role locators.

1. **Sidebar test ids are registered but not emitted.** `ux/selector-registry.yaml` lists `sidebar`
   and `sidebar-item-*` against `components/shell/Sidebar.tsx`, which no longer exists. The sidebar
   is Heimdall's `Sidebar` (via `ShellLayout` in `ux/src/routes/app.tsx`) and its items carry no
   `data-testid`. TC5 uses `getByRole("navigation", { name: "Sidebar navigation" })` and item
   buttons by name. Either remove the stale registry entries or pass `attributes: { "data-testid":
   "sidebar-item-<id>" }` on each nav item so `sidebar-item-graph-schema` exists.
2. **A filtered-out selection comes back when its scheme is re-shown.** `SchemaGraphPage` only
   hides the selection (`visibleSelectedId`); `selectedNodeId` keeps the class, so re-checking its
   scheme re-selects it. TC3 does not assert that state. If "drop hidden selections" (commit
   cfa57272) means the selection should be cleared, it is a small behaviour change for the page
   owner to decide.
3. **Lanes have no `data-testid`** (Heimdall's `layer-lanes` layout emits `.graph-lane`), as in
   the data graph spec: located by class and `data-layer-id`, scoped to `graph-canvas`.
4. **Planner inputs missing in this tree**: `ux/e2e/documentation/app-context.md` (only under
   `legacy/`) and `ux/e2e/reports/*.json` (only `index.html`). Invariants were taken from
   `get_schema_view`, `schemaGraph.ts`, `SchemaGraphToolbar.tsx`, `schema.tsx` and
   `ClassOpenProperties.tsx`.

## Factory Usage

From `ux/e2e/fixtures/factories.ts`: `createTaxonomy`, `createConceptScheme`, `createClass` (with
`parent_class_id`), `createPropertyDefinition` (with `identifier`, `title`, `domain_class_id`,
`range_class_id`), `createIndividual` (with `class_ids`), `clearTestData`. Fixture:
`import { test, expect } from "../../fixtures/app-test"`. No new factories. Suggested test file:
`ux/e2e/tests/graph/schema-graph-view.spec.ts`.
