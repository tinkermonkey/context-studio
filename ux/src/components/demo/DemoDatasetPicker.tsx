import { Drawer } from "@/components/ui/Drawer";
import { useDemoDatasets } from "@/api/hooks/admin/useDemoDataset";
import { DemoDatasetList } from "@/components/demo/DemoDatasetList";

export interface DemoDatasetPickerProps {
  open: boolean;
  onClose: () => void;
}

/** Every demo dataset, for users and developers, in a drawer. */
export function DemoDatasetPicker({ open, onClose }: DemoDatasetPickerProps) {
  const { data: datasets, isLoading, error } = useDemoDatasets();

  return (
    <Drawer open={open} onClose={onClose} title="Load Demo Dataset">
      <div className="demo-dataset-picker" data-testid="demo-dataset-picker">
        {isLoading && (
          <div className="empty-state compact" data-testid="demo-dataset-loading">
            <div className="empty-state-content">
              <div className="empty-state-title">Loading available datasets…</div>
            </div>
          </div>
        )}

        {error && (
          <div className="empty-state compact" data-testid="demo-dataset-error">
            <div className="empty-state-content">
              <div className="empty-state-title">Failed to load demo datasets</div>
              <div className="empty-state-description">{(error as Error).message}</div>
            </div>
          </div>
        )}

        {datasets && datasets.length === 0 && (
          <div className="empty-state compact">
            <div className="empty-state-content">
              <div className="empty-state-title">No demo datasets available</div>
            </div>
          </div>
        )}

        {datasets && <DemoDatasetList datasets={datasets} onLoaded={onClose} />}
      </div>
    </Drawer>
  );
}
