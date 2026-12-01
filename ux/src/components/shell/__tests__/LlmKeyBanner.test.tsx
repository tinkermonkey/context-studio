import { describe, it, expect, beforeAll, afterEach, afterAll, vi } from "vitest";
import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { LlmKeyBanner } from "../LlmKeyBanner";

vi.mock("@tanstack/react-router", () => ({
  Link: ({ to, children, ...rest }: { to: string; children: React.ReactNode }) => (
    <a href={to} {...rest}>
      {children}
    </a>
  ),
}));

const server = setupServer();
beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

function health(llm_providers_available: string[]) {
  server.use(
    http.get("*/api/v1/admin/health", () =>
      HttpResponse.json({
        status: llm_providers_available.length ? "healthy" : "degraded",
        database_connected: true,
        nlp_pipeline_ready: true,
        embedding_model_loaded: true,
        llm_providers_available,
        uptime_seconds: 1,
        issues: [],
        checked_at: "2026-12-01T00:00:00Z",
      }),
    ),
  );
}

describe("LlmKeyBanner", () => {
  it("points to Settings when no provider key is configured", async () => {
    health([]);
    render(<LlmKeyBanner />);
    const banner = await screen.findByTestId("llm-key-banner");
    expect(banner).toHaveClass("llm-key-banner");
    expect(banner).toHaveAttribute("role", "status");
    expect(screen.getByTestId("llm-key-banner-link")).toHaveAttribute("href", "/app/settings");
  });

  it("is absent when a provider is available", async () => {
    health(["anthropic"]);
    render(<LlmKeyBanner />);
    await new Promise((r) => setTimeout(r, 50));
    expect(screen.queryByTestId("llm-key-banner")).not.toBeInTheDocument();
  });
});
