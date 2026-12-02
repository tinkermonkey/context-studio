import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { WorkspaceSwitcher } from "@/components/workspace/WorkspaceSwitcher";
import { setWorkspacePath } from "@/lib/workspaceStorage";

export const Route = createFileRoute("/welcome")({
  component: WelcomePage,
});

function WelcomePage() {
  const navigate = useNavigate();

  const handleWorkspaceSelect = (path: string) => {
    setWorkspacePath(path);
    navigate({ to: "/app" });
  };

  return (
    <div className="welcome-page" data-testid="welcome-page">
      <WorkspaceSwitcher onSelect={handleWorkspaceSelect} />
    </div>
  );
}
