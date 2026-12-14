import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { createGraphView } from "@/api/services/__tests__/fixtures/graph.fixtures";
import { useSchemaGraphView } from "..";

let requests = 0;

const server = setupServer(
  http.get("*/api/graph/schema-view", () => {
    requests += 1;
    return HttpResponse.json(createGraphView());
  }),
);

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => {
  server.resetHandlers();
  requests = 0;
});
afterAll(() => server.close());

describe("useSchemaGraphView", () => {
  it("refetches on every mount, past the app's default stale time", async () => {
    // As the app's client: answers stay fresh for five minutes unless a query says otherwise.
    const client = new QueryClient({
      defaultOptions: { queries: { retry: false, staleTime: 5 * 60 * 1000 } },
    });
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    );

    const first = renderHook(() => useSchemaGraphView(), { wrapper });
    await waitFor(() => expect(first.result.current.isSuccess).toBe(true));
    first.unmount();

    const second = renderHook(() => useSchemaGraphView(), { wrapper });
    await waitFor(() => expect(requests).toBe(2));
    await waitFor(() => expect(second.result.current.isFetching).toBe(false));
  });
});
