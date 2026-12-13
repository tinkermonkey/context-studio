import { useState } from "react";
import { Button, Chip } from "@tinkermonkey/heimdall-ui";
import { useToasts } from "@/components/ui/Toast";
import { useLoadDemoDataset } from "@/api/hooks/admin/useDemoDataset";
import type { components } from "@/api/types";

export type DemoDataset = components["schemas"]["DemoDatasetDescriptorResponse"];

export interface DemoDatasetListProps {
  datasets: DemoDataset[];
  /** Called once a dataset has loaded */
  onLoaded?: () => void;
}

interface InlineError {
  name: string;
  message: string;
}

/**
 * Demo datasets as cards, each with a Load button. A dataset for developers
 * carries a "For developers" chip.
 */
export function DemoDatasetList({ datasets, onLoaded }: DemoDatasetListProps) {
  const loadMutation = useLoadDemoDataset();
  const { toast } = useToasts();
  const [inlineError, setInlineError] = useState<InlineError | null>(null);
  const [pendingName, setPendingName] = useState<string | null>(null);

  const handleLoad = (name: string) => {
    setInlineError(null);
    setPendingName(name);
    loadMutation.mutate(name, {
      onSuccess: (result) => {
        setPendingName(null);
        toast(
          "success",
          "Demo dataset loaded",
          [
            `${result.taxonomies} taxonomy`,
            `${result.concept_schemes} schemes`,
            `${result.classes} classes`,
            ...(result.advocates > 0 ? [`${result.advocates} advocates`] : []),
          ].join(" · "),
        );
        onLoaded?.();
      },
      onError: (err: unknown) => {
        setPendingName(null);
        // ApiError normalizes status into `status` and message; treat 409 as already-loaded
        const apiError = err as { status?: number; message?: string };
        if (apiError.status === 409) {
          setInlineError({
            name,
            message: apiError.message || "This demo dataset is already loaded.",
          });
        } else {
          toast(
            "error",
            "Failed to load demo dataset",
            apiError.message || "An unexpected error occurred.",
          );
        }
      },
    });
  };

  return (
    <>
      {datasets.map((dataset) => {
        const isPending = pendingName === dataset.name && loadMutation.isPending;
        const conflict = inlineError && inlineError.name === dataset.name;
        return (
          <article
            key={dataset.name}
            className="demo-dataset-card"
            data-testid={`demo-dataset-card-${dataset.name}`}
          >
            <header className="demo-dataset-card-head">
              <span className="demo-dataset-card-title">{dataset.title}</span>
              {dataset.audience === "developers" && (
                <Chip variant="neutral" data-testid={`demo-dataset-audience-${dataset.name}`}>
                  For developers
                </Chip>
              )}
            </header>
            <span
              className="demo-dataset-card-meta"
              data-testid={`demo-dataset-meta-${dataset.name}`}
            >
              {dataset.paper_count > 0 && `${dataset.paper_count} papers · `}
              {dataset.taxonomy_count} taxonomy · {dataset.class_count} classes
            </span>
            <p className="demo-dataset-card-description">{dataset.description}</p>
            {conflict && (
              <div
                className="demo-dataset-card-error"
                role="alert"
                data-testid={`demo-dataset-error-${dataset.name}`}
              >
                {inlineError?.message}
              </div>
            )}
            <div className="demo-dataset-card-actions">
              <Button
                variant="primary"
                size="sm"
                onClick={() => handleLoad(dataset.name)}
                disabled={isPending || loadMutation.isPending}
                aria-label={`Load ${dataset.title}`}
                data-testid={`demo-dataset-load-${dataset.name}`}
              >
                {isPending ? "Loading…" : "Load"}
              </Button>
            </div>
          </article>
        );
      })}
    </>
  );
}
