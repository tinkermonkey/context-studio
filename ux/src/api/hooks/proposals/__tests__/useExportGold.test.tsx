import { ReactNode } from "react";
import { describe, it, expect, vi, afterEach } from "vitest";
import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import { proposalsService } from "@/api/services/proposals";
import { handleMutationError, setGlobalErrorHandler } from "@/api/utils/queryClient";
import { ToastProvider, useToasts } from "@/components/ui/Toast";
import * as download from "@/lib/download";
import { useExportGold } from "../useExportGold";

function setup() {
  const queryClient = new QueryClient({
    mutationCache: new MutationCache({ onError: handleMutationError }),
    defaultOptions: { mutations: { retry: false } },
  });
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>{children}</ToastProvider>
    </QueryClientProvider>
  );
  return renderHook(() => ({ exportGold: useExportGold(), toasts: useToasts().toasts }), {
    wrapper,
  });
}

describe("useExportGold", () => {
  afterEach(() => vi.restoreAllMocks());

  it("downloads the gold as gold-<taxonomy id>.jsonl", async () => {
    const save = vi.spyOn(download, "downloadText").mockImplementation(() => {});
    vi.spyOn(proposalsService, "exportGold").mockResolvedValue('{"id":"d1"}\n');
    const { result } = setup();

    result.current.exportGold.mutate("tax-1");

    await waitFor(() => expect(result.current.exportGold.isSuccess).toBe(true));
    expect(save).toHaveBeenCalledWith("gold-tax-1.jsonl", '{"id":"d1"}\n', "application/x-ndjson");
  });

  it("shows one titled error toast of its own instead of the global one", async () => {
    const globalToast = vi.fn();
    setGlobalErrorHandler(globalToast);
    vi.spyOn(proposalsService, "exportGold").mockRejectedValue(new Error("refused"));
    const save = vi.spyOn(download, "downloadText").mockImplementation(() => {});
    const { result } = setup();

    result.current.exportGold.mutate("tax-1");

    await waitFor(() => expect(result.current.exportGold.isError).toBe(true));
    expect(result.current.toasts).toMatchObject([
      { type: "error", title: "Gold export failed", sub: "refused" },
    ]);
    expect(globalToast).not.toHaveBeenCalled();
    expect(save).not.toHaveBeenCalled();
  });
});
