import type { Page } from "@playwright/test";
import { test, expect } from "../../fixtures/app-test";
import { apiRequest } from "../../fixtures/api-client";
import {
  clearTestData,
  createClass,
  createConceptScheme,
  createTaxonomy,
  type ConceptScheme,
  type OntologyClass,
  type Taxonomy,
} from "../../fixtures/test-helpers";
import type {
  Advocate,
  Opinion,
  PipelineRun,
  ProposalOpinions,
} from "../../../src/api/services/advocates";

/**
 * Advocate opinions in the proposal review (GitHub #1784).
 * Plan: e2e/documentation/specs/advocate-opinions-in-review.md.
 *
 * Opinions exist only as the output of an advocate_review run, which calls an
 * LLM the e2e backend does not have. So the taxonomy, advocates, panel and
 * proposal are seeded through the real API, and only the three advocate
 * endpoints (start a run, read the run, read the opinions) are mocked with
 * page.route, scoped to the seeded proposal and run ids. Seeding goes through
 * page.request, which page.route does not intercept.
 */

const TEXT = "The Billing Service sends mail through the Mail Gateway.";
const RATIONALE_SUPPORT = "The Billing Service is a service the application exposes.";
const RATIONALE_OPPOSE = "This looks like a duplicate of an existing service.";
const RATIONALE_STALE = "The gateway is infrastructure, not a service.";
const RATIONALE_PROPOSAL = "Too much at once.";
const SUGGESTION = "Add a definition.";
const STALE_TEXT = "given before the last amendment";
const RUN_TIMEOUT = 10_000;

interface Dataset {
  id: string;
}

interface Source {
  id: string;
  status: string;
}

interface SourceText {
  start: number;
  text: string;
}

interface ProposedOperation {
  id: string;
  seq: number;
  status: string;
}

interface ChangeProposal {
  id: string;
  operations: ProposedOperation[];
}

interface AdvocateSeed {
  taxonomy: Taxonomy;
  scheme: ConceptScheme;
  appService: OntologyClass;
  ontologist: Advocate;
  architect: Advocate;
  proposal: ChangeProposal;
  ops: { billing: string; gateway: string };
}

/** Advocates created by the current test; retired in afterEach (names stay reserved). */
let createdAdvocateIds: string[] = [];

/**
 * Seed a pending proposal with two elements on a taxonomy whose panel seats two
 * advocates (unless `seat` is false). The dataset and source copy the shape of
 * proposal-review-page.spec.ts, which is known to render review rows.
 */
async function seedAdvocateReview(
  page: Page,
  { seat = true }: { seat?: boolean } = {},
): Promise<AdvocateSeed> {
  const unique = `${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
  const taxonomy = await createTaxonomy(page, { title: "E2E Advocates Taxonomy" });
  const scheme = await createConceptScheme(page, taxonomy.id, { title: "E2E Advocates Layer" });
  const appService = await createClass(page, scheme.id, {
    title: "E2E Advocates Application Service",
    description: "A service an application exposes to its users.",
  });
  const dataset = await apiRequest<Dataset>(page, "/api/datasets", {
    method: "POST",
    body: { taxonomy_id: taxonomy.id, identifier: "e2e-advocates", title: "E2E Advocates" },
  });

  const source = await apiRequest<Source>(page, "/api/sources", {
    method: "POST",
    body: {
      taxonomy_id: taxonomy.id,
      dataset: "e2e-advocates",
      title: "E2E Advocate Notes",
      text: TEXT,
    },
  });
  expect(source.status, "pasted text is ready at once").toBe("ready");
  const sourceText = await apiRequest<SourceText>(page, `/api/sources/${source.id}/text`);
  const passage = (quote: string) => {
    const at = sourceText.text.indexOf(quote);
    expect(at, `"${quote}" is in the source text`).toBeGreaterThanOrEqual(0);
    const start = sourceText.start + at;
    return { source_id: source.id, page: 1, start, end: start + quote.length, quote };
  };

  const makeAdvocate = async (label: string) => {
    const advocate = await apiRequest<Advocate>(page, "/api/advocates", {
      method: "POST",
      body: {
        name: `E2E ${label} ${unique}`,
        constituent: `The ${label.toLowerCase()} users`,
        perspective: `Judges proposals as a ${label.toLowerCase()} would.`,
      },
    });
    createdAdvocateIds.push(advocate.id);
    return advocate;
  };
  const ontologist = await makeAdvocate("Ontologist");
  const architect = await makeAdvocate("Architect");
  if (seat) {
    await apiRequest(page, `/api/taxonomies/${taxonomy.id}/advocates`, {
      method: "PUT",
      body: { advocate_ids: [ontologist.id, architect.id] },
    });
  }

  const proposal = await apiRequest<ChangeProposal>(page, "/api/proposals", {
    method: "POST",
    body: {
      taxonomy_id: taxonomy.id,
      dataset_id: dataset.id,
      title: "E2E advocate review",
      source: "pipeline",
      source_detail: "e2e seed: individual_extraction",
      client_metadata: { source_id: source.id },
      operations: [
        {
          seq: 1,
          op: "create",
          kind: "individual",
          fields: { title: "Billing Service", class_ids: [appService.id] },
          evidence: [passage("Billing Service")],
          probability: 0.9,
        },
        {
          seq: 2,
          op: "create",
          kind: "individual",
          fields: { title: "Mail Gateway", class_ids: [appService.id] },
          evidence: [passage("Mail Gateway")],
          probability: 0.8,
        },
      ],
    },
  });
  expect(proposal.operations.map((o) => o.status)).toEqual(["pending", "pending"]);
  const idOf = (seq: number) => {
    const operation = proposal.operations.find((o) => o.seq === seq);
    expect(operation, `operation #${seq} was created`).toBeDefined();
    return operation!.id;
  };
  return {
    taxonomy,
    scheme,
    appService,
    ontologist,
    architect,
    proposal,
    ops: { billing: idOf(1), gateway: idOf(2) },
  };
}

const EMPTY_OPINIONS = (proposalId: string): ProposalOpinions => ({
  proposal_id: proposalId,
  proposal: [],
  operations: [],
  total: 0,
  stale: 0,
});

/** The mocked opinions an advocate_review run would have left (oldest first). */
function opinionsAfterRun(seed: AdvocateSeed, runId: string): ProposalOpinions {
  const { ontologist, architect, appService, ops, proposal } = seed;
  const created_at = new Date().toISOString();
  const base = (
    id: string,
    advocate: Advocate,
    stance: Opinion["stance"],
    rationale: string,
  ): Opinion => ({
    id,
    advocate_id: advocate.id,
    advocate_name: advocate.name,
    advocate_version: advocate.version,
    advocate_digest: advocate.digest,
    run_id: runId,
    operation_id: null,
    seq: null,
    stance,
    rationale,
    cited_ids: [],
    suggested_change: null,
    tool_calls: [],
    created_at,
    stale: false,
    stale_reasons: [],
  });
  const opn1: Opinion = {
    ...base("opn-1", ontologist, "support", RATIONALE_SUPPORT),
    operation_id: ops.billing,
    seq: 1,
    cited_ids: [appService.id],
    suggested_change: SUGGESTION,
    tool_calls: [
      {
        name: "search_entities",
        input: { query: "billing" },
        summary: "3 matches",
        is_error: false,
      },
    ],
  };
  const opn2: Opinion = {
    ...base("opn-2", architect, "oppose", RATIONALE_OPPOSE),
    operation_id: ops.billing,
    seq: 1,
  };
  const opn3: Opinion = {
    ...base("opn-3", ontologist, "concern", RATIONALE_STALE),
    operation_id: ops.gateway,
    seq: 2,
    stale: true,
    stale_reasons: ["operation_amended"],
  };
  const opn4 = base("opn-4", architect, "concern", RATIONALE_PROPOSAL);
  return {
    proposal_id: proposal.id,
    proposal: [opn4],
    operations: [
      { operation_id: ops.billing, seq: 1, opinions: [opn1, opn2] },
      { operation_id: ops.gateway, seq: 2, opinions: [opn3] },
    ],
    total: 4,
    stale: 1,
  };
}

interface AdvocateMock {
  /** Paths of every POST made to the runs endpoint. */
  asked: string[];
  /** The run has ended: the opinions are populated and the run reports its end status. */
  release: () => void;
}

/**
 * Mock the three advocate endpoints for one proposal and run id; nothing else
 * is intercepted. Until released the opinions are empty and the run is running.
 */
async function mockAdvocateEndpoints(
  page: Page,
  seed: AdvocateSeed,
  options: {
    released?: boolean;
    ask?: "accepted" | "unavailable";
    endStatus?: "completed" | "failed";
  } = {},
): Promise<AdvocateMock> {
  const proposalId = seed.proposal.id;
  const runId = `e2e-advocate-run-${proposalId}`;
  const state = { released: options.released ?? false };
  const asked: string[] = [];
  const endStatus = options.endStatus ?? "completed";

  const run = (status: string): PipelineRun => ({
    id: runId,
    batch_run_id: `e2e-advocate-batch-${proposalId}`,
    pipeline_type: "advocate_review",
    implementation_id: "advocate_review",
    configuration_ref: "default",
    configuration_slug: "default",
    configuration_version: 1,
    status,
    failure_reason: status === "failed" ? "The advocate model was unavailable." : null,
  });

  await page.route(new RegExp(`/api/proposals/${proposalId}/opinions/runs$`), async (route) => {
    if (route.request().method() !== "POST") return route.fallback();
    asked.push(new URL(route.request().url()).pathname);
    if (options.ask === "unavailable") {
      return route.fulfill({
        status: 503,
        json: { detail: "Background pipeline runs are not available" },
      });
    }
    return route.fulfill({ status: 202, json: run("pending") });
  });
  await page.route(new RegExp(`/api/pipelines/runs/${runId}(\\?.*)?$`), async (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    return route.fulfill({ json: run(state.released ? endStatus : "running") });
  });
  await page.route(new RegExp(`/api/proposals/${proposalId}/opinions(\\?.*)?$`), async (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    return route.fulfill({
      json: state.released ? opinionsAfterRun(seed, runId) : EMPTY_OPINIONS(proposalId),
    });
  });

  return {
    asked,
    release: () => {
      state.released = true;
    },
  };
}

/** Open the proposal page and wait for its rows to settle into the seeded layer's group. */
async function openProposal(page: Page, seed: AdvocateSeed, selected?: string): Promise<void> {
  const query = selected ? `?selected=${selected}` : "";
  await page.goto(`/app/proposals/${seed.proposal.id}${query}`);
  await page.waitForLoadState("networkidle");
  await expect(page.getByTestId("proposal-page")).toBeVisible();
  await expect(page.getByTestId(`review-group-${seed.scheme.id}`)).toBeVisible();
}

const chip = (page: Page, operationId: string, advocateId: string) =>
  page.getByTestId(`opinion-chip-${operationId}-${advocateId}`);

test.describe("Advocate opinions in the proposal review", () => {
  test.beforeEach(() => {
    createdAdvocateIds = [];
  });

  test.afterEach(async ({ page }) => {
    await clearTestData(page);
    for (const id of createdAdvocateIds) {
      try {
        await apiRequest(page, `/api/advocates/${id}`, { method: "DELETE" });
      } catch {
        // Best effort: a retired advocate cannot be retired twice.
      }
    }
  });

  test("asking the advocates follows the run and shows opinions on the rows", async ({ page }) => {
    const seed = await seedAdvocateReview(page);
    const { ontologist, architect, ops, proposal } = seed;
    const mock = await mockAdvocateEndpoints(page, seed);

    await openProposal(page, seed);
    const seated = page.getByTestId("advocate-panel-seated");
    await expect(seated).toContainText(ontologist.name);
    await expect(seated).toContainText(architect.name);
    const ask = page.getByTestId("ask-advocates");
    await expect(ask).toBeEnabled();
    await expect(page.getByTestId("advocate-panel-summary")).toHaveCount(0);
    await expect(chip(page, ops.billing, ontologist.id)).toHaveCount(0);
    await expect(page.getByTestId(`opinion-chips-${ops.billing}`)).toHaveCount(0);

    await ask.click();
    await expect(page.getByTestId("advocate-panel-running")).toBeVisible();
    await expect(ask).toBeDisabled();

    mock.release();
    await expect(page.getByTestId("advocate-panel-running")).toBeHidden({ timeout: RUN_TIMEOUT });

    expect(mock.asked).toHaveLength(1);
    expect(mock.asked[0]).toContain(proposal.id);
    await expect(ask).toBeEnabled();
    await expect(page.getByTestId("advocate-panel-failure")).toHaveCount(0);

    const billingChip = chip(page, ops.billing, ontologist.id);
    await expect(billingChip).toHaveAttribute("data-stance", "support");
    await expect(chip(page, ops.billing, architect.id)).toHaveAttribute("data-stance", "oppose");
    const billingRow = page.getByTestId(`review-row-${ops.billing}`);
    await expect(
      billingRow.getByTestId(`opinion-chip-${ops.billing}-${ontologist.id}`),
    ).toBeVisible();
    await expect(
      billingRow.getByTestId(`opinion-chip-${ops.billing}-${architect.id}`),
    ).toBeVisible();

    await expect(page.getByTestId("advocate-panel-summary")).toContainText("2 advocates");
    await expect(page.getByTestId("advocate-panel-count-support")).toHaveText("1 supports");
    await expect(page.getByTestId("advocate-panel-count-oppose")).toHaveText("1 opposes");
    await expect(page.getByTestId("advocate-panel-count-concern")).toHaveText("1 concerned");
    await expect(page.getByTestId("advocate-panel-count-stale")).toHaveText("1 stale");
  });

  test("the inspector shows rationale, citations, suggested change and lookups", async ({
    page,
  }) => {
    const seed = await seedAdvocateReview(page);
    const { appService, ops } = seed;
    await mockAdvocateEndpoints(page, seed, { released: true });

    await openProposal(page, seed, ops.billing);
    const advocates = page.getByTestId("review-advocates");
    await expect(advocates).toBeVisible();

    await expect(advocates.getByTestId("opinion-rationale-opn-1")).toHaveText(RATIONALE_SUPPORT);
    await expect(advocates.getByTestId("opinion-cites-opn-1")).toContainText(appService.id);
    await expect(advocates.getByTestId("opinion-suggestion-opn-1")).toContainText(SUGGESTION);
    await expect(advocates.getByTestId("opinion-stance-opn-1")).toBeVisible();
    await expect(advocates.getByTestId("opinion-stance-opn-2")).toBeVisible();

    const lookups = advocates.getByTestId("opinion-lookups-opn-1");
    await expect(lookups).toContainText("1 lookup");
    await lookups.locator("summary").click();
    await expect(lookups).toContainText("search_entities");
    await expect(lookups).toContainText("3 matches");

    // Newest first: the API's oldest-first list is reversed, so opn-2 sits above opn-1.
    const newest = await advocates.getByTestId("opinion-opn-2").boundingBox();
    const oldest = await advocates.getByTestId("opinion-opn-1").boundingBox();
    expect(newest, "opn-2 is laid out").not.toBeNull();
    expect(oldest, "opn-1 is laid out").not.toBeNull();
    expect(newest!.y).toBeLessThan(oldest!.y);

    // Opinions on the whole proposal sit in the panel, not the inspector.
    await expect(
      page.getByTestId("advocate-panel-proposal-opinions").getByTestId("opinion-rationale-opn-4"),
    ).toHaveText(RATIONALE_PROPOSAL);

    // The inspector follows the selection: the gateway shows only its own opinion.
    await page.getByTestId(`review-row-${ops.gateway}`).click();
    await expect(page.getByTestId(`review-row-${ops.gateway}`)).toHaveAttribute(
      "aria-selected",
      "true",
    );
    await expect(advocates.getByTestId("opinion-rationale-opn-3")).toHaveText(RATIONALE_STALE);
    await expect(advocates.getByTestId("opinion-opn-1")).toHaveCount(0);
    await expect(advocates.getByTestId("opinion-opn-2")).toHaveCount(0);
  });

  test("a stale opinion is dimmed and says why", async ({ page }) => {
    const seed = await seedAdvocateReview(page);
    const { ontologist, ops } = seed;
    await mockAdvocateEndpoints(page, seed, { released: true });

    await openProposal(page, seed, ops.gateway);
    await expect(page.getByTestId("review-advocates")).toBeVisible();

    await expect(chip(page, ops.gateway, ontologist.id)).toHaveAttribute("data-stale", "true");
    await expect(page.getByTestId("opinion-opn-3")).toHaveAttribute("data-stale", "true");
    await expect(page.getByTestId("opinion-stale-opn-3")).toContainText(STALE_TEXT);
    // A current opinion carries no stale mark.
    await expect(chip(page, ops.billing, ontologist.id)).not.toHaveAttribute("data-stale", /.*/);
    await expect(page.getByTestId("advocate-panel-count-stale")).toHaveText("1 stale");
  });

  test("opinions never disable or change a decision", async ({ page }) => {
    const seed = await seedAdvocateReview(page);
    const { architect, ops, proposal } = seed;
    await mockAdvocateEndpoints(page, seed, { released: true });

    await openProposal(page, seed, ops.billing);
    await expect(chip(page, ops.billing, architect.id)).toHaveAttribute("data-stance", "oppose");
    await expect(page.getByTestId("review-correct")).toBeEnabled();
    await expect(page.getByTestId("proposal-tally")).toHaveText("2 of 2 need a decision");

    await page.getByTestId("review-correct").click();
    await expect
      .poll(async () => {
        const current = await apiRequest<ChangeProposal>(page, `/api/proposals/${proposal.id}`);
        return current.operations.find((o) => o.id === ops.billing)?.status;
      })
      .toBe("applied");
    await expect(page.getByTestId("proposal-tally")).toHaveText("1 of 2 need a decision");

    // A decided row leaves the default filter; under All its chip is still there.
    await page
      .getByTestId("proposal-operation-filter")
      .getByRole("radio", { name: /^All/ })
      .click();
    await expect(chip(page, ops.billing, architect.id)).toHaveAttribute("data-stance", "oppose");
  });

  test("an empty panel offers nothing to ask", async ({ page }) => {
    const seed = await seedAdvocateReview(page, { seat: false });
    const mock = await mockAdvocateEndpoints(page, seed);

    await openProposal(page, seed);
    const empty = page.getByTestId("advocate-panel-empty");
    await expect(empty).toBeVisible();
    await expect(empty.getByRole("link")).toHaveAttribute("href", "/app/advocates");
    await expect(page.getByTestId("ask-advocates")).toBeDisabled();
    await expect(page.getByTestId("advocate-panel-seated")).toHaveCount(0);
    expect(mock.asked).toHaveLength(0);

    await empty.getByRole("link").click();
    await expect(page).toHaveURL(/\/app\/advocates$/);
  });

  test.describe("when asking is refused", () => {
    test.use({ allowedConsoleErrors: [/status of 503/] });

    test("the page says why and is not left busy", async ({ page }) => {
      const seed = await seedAdvocateReview(page);
      await mockAdvocateEndpoints(page, seed, { ask: "unavailable" });

      await openProposal(page, seed);
      const ask = page.getByTestId("ask-advocates");
      await expect(ask).toBeEnabled();
      await ask.click();

      await expect(page.getByTestId("advocate-panel-failure")).toContainText(
        "Background pipeline runs are not available",
      );
      await expect(page.getByTestId("advocate-panel-running")).toHaveCount(0);
      await expect(ask).toBeEnabled();
    });
  });

  test("a failed run reports its reason", async ({ page }) => {
    const seed = await seedAdvocateReview(page);
    const mock = await mockAdvocateEndpoints(page, seed, { endStatus: "failed" });

    await openProposal(page, seed);
    const ask = page.getByTestId("ask-advocates");
    await expect(ask).toBeEnabled();
    await ask.click();
    await expect(page.getByTestId("advocate-panel-running")).toBeVisible();

    mock.release();
    await expect(page.getByTestId("advocate-panel-running")).toBeHidden({ timeout: RUN_TIMEOUT });
    await expect(page.getByTestId("advocate-panel-failure")).toContainText(
      "The advocate model was unavailable.",
    );
  });
});
