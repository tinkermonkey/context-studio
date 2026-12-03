import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { AdvocatesPage } from "@/components/advocates/AdvocatesPage";

interface AdvocatesSearchParams {
  selected?: string;
}

function AdvocatesRoute() {
  const { selected } = Route.useSearch();
  const navigate = useNavigate();
  return (
    <AdvocatesPage
      selectedId={selected}
      onSelectedIdChange={(id) =>
        navigate({ to: "/app/advocates", search: id ? { selected: id } : {}, replace: true })
      }
    />
  );
}

export const Route = createFileRoute("/app/advocates")({
  validateSearch: (search: Record<string, unknown>): AdvocatesSearchParams => ({
    selected: typeof search.selected === "string" && search.selected ? search.selected : undefined,
  }),
  component: AdvocatesRoute,
});
