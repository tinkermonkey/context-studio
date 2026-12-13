import { Page } from "@playwright/test";

/**
 * Simple API request helper for E2E tests
 */
export async function apiRequest<T>(
  page: Page,
  endpoint: string,
  options?: {
    method?: string;
    body?: unknown;
  },
): Promise<T> {
  const fetchOptions: Parameters<typeof page.request.fetch>[1] = {
    method: options?.method || "GET",
    headers: {
      "Content-Type": "application/json",
    },
  };

  if (options?.body) {
    fetchOptions.data = options.body;
  }

  const response = await page.request.fetch(`http://localhost:8888${endpoint}`, fetchOptions);

  if (!response.ok()) {
    const error = await response.text();
    throw new Error(`API request failed: ${response.status()} ${error}`);
  }

  // 204 No Content (e.g. DELETE) and other empty bodies have no JSON to parse.
  if (response.status() === 204) {
    return undefined as T;
  }
  const text = await response.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

export class APIError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

interface ProposalForCleanup {
  id: string;
  status: string;
  operations: { id: string; status: string }[];
}

/**
 * Close a proposal for test clean-up: an open one is withdrawn (what it
 * applied undone, its pending operations withdrawn), a decided one that
 * applied something reverted (its reversal proposed, then applied whole, #2078).
 */
export async function undoProposal(page: Page, id: string): Promise<void> {
  const proposal = await apiRequest<ProposalForCleanup>(page, `/api/proposals/${id}`);
  if (proposal.status === "open") {
    await apiRequest(page, `/api/proposals/${id}/withdraw`, { method: "POST", body: {} });
    return;
  }
  if (proposal.status !== "done" || !proposal.operations.some((o) => o.status === "applied")) {
    return;
  }
  const reversal = await apiRequest<ProposalForCleanup>(page, `/api/proposals/${id}/reversal`, {
    method: "POST",
  });
  await apiRequest(page, `/api/proposals/${reversal.id}/apply`, {
    method: "POST",
    body: { operation_ids: reversal.operations.map((o) => o.id) },
  });
}
