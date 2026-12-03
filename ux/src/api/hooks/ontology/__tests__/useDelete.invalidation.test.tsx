import { ReactNode } from "react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import { QUERY_KEYS } from "@/api/config";
import { ontologyService } from "@/api/services/ontology";
import { ApiError } from "@/api/client/interceptors";
import { useClassAttributeDefinitions, useDeleteClass } from "../useClasses";
import { useDeleteProperty, useEdgeAttributes } from "../useProperties";

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
      mutations: { retry: false },
    },
  });
  const invalidateSpy = vi.spyOn(queryClient, "invalidateQueries");
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
  return { wrapper, invalidateSpy, queryClient };
}

describe("delete mutation error-path invalidation", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("useDeleteClass invalidates the class and scheme lists when the delete is rejected", async () => {
    vi.spyOn(ontologyService, "deleteClass").mockRejectedValue(
      new ApiError(
        "Cannot delete: it has 2 subclass(es)",
        409,
        "Cannot delete: it has 2 subclass(es)",
      ),
    );
    const { wrapper, invalidateSpy } = createWrapper();

    const { result } = renderHook(() => useDeleteClass(), { wrapper });

    result.current.mutate("class-001");

    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: QUERY_KEYS.classesRoot });
    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: QUERY_KEYS.schemesRoot });
  });

  it("useDeleteProperty invalidates the property list when the delete is rejected", async () => {
    vi.spyOn(ontologyService, "deleteProperty").mockRejectedValue(
      new ApiError(
        "Cannot delete: still referenced by relationships",
        409,
        "Cannot delete: still referenced by relationships",
      ),
    );
    const { wrapper, invalidateSpy } = createWrapper();

    const { result } = renderHook(() => useDeleteProperty(), { wrapper });

    result.current.mutate("prop-001");

    await waitFor(() => expect(result.current.isError).toBe(true));

    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: QUERY_KEYS.properties });
  });
});

describe("a successful delete does not refetch the deleted entity's own queries", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  // A drawer showing the entity stays mounted until the delete settles. If its
  // queries were refetched they would answer 404 and log a console error (#1823).
  it("useDeleteProperty leaves the deleted property's attributes alone and refreshes the others", async () => {
    vi.spyOn(ontologyService, "deleteProperty").mockResolvedValue(undefined as never);
    const listAttributes = vi
      .spyOn(ontologyService, "listEdgeAttributes")
      .mockResolvedValue([] as never);
    const { wrapper } = createWrapper();

    const { result } = renderHook(
      () => ({
        deleted: useEdgeAttributes("prop-deleted"),
        other: useEdgeAttributes("prop-other"),
        remove: useDeleteProperty(),
      }),
      { wrapper },
    );
    await waitFor(() => expect(result.current.deleted.isSuccess).toBe(true));
    await waitFor(() => expect(result.current.other.isSuccess).toBe(true));
    expect(listAttributes).toHaveBeenCalledTimes(2);

    result.current.remove.mutate("prop-deleted");
    await waitFor(() => expect(result.current.remove.isSuccess).toBe(true));

    await waitFor(() => expect(listAttributes).toHaveBeenCalledTimes(3));
    expect(listAttributes.mock.calls.map(([id]) => id)).toEqual([
      "prop-deleted",
      "prop-other",
      "prop-other",
    ]);
  });

  it("useDeleteClass leaves the deleted class's attribute definitions alone and refreshes the others", async () => {
    vi.spyOn(ontologyService, "deleteClass").mockResolvedValue(undefined as never);
    const listDefinitions = vi
      .spyOn(ontologyService, "listClassAttributeDefinitions")
      .mockResolvedValue({ items: [], total: 0 } as never);
    const { wrapper } = createWrapper();

    const { result } = renderHook(
      () => ({
        deleted: useClassAttributeDefinitions("class-deleted"),
        other: useClassAttributeDefinitions("class-other"),
        remove: useDeleteClass(),
      }),
      { wrapper },
    );
    await waitFor(() => expect(result.current.deleted.isSuccess).toBe(true));
    await waitFor(() => expect(result.current.other.isSuccess).toBe(true));

    result.current.remove.mutate("class-deleted");
    await waitFor(() => expect(result.current.remove.isSuccess).toBe(true));

    await waitFor(() => expect(listDefinitions).toHaveBeenCalledTimes(3));
    expect(listDefinitions.mock.calls.map(([id]) => id)).toEqual([
      "class-deleted",
      "class-other",
      "class-other",
    ]);
  });
});
