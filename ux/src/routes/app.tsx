import { useState, useEffect, useRef } from "react";
import {
  createFileRoute,
  Outlet,
  useNavigate,
  redirect,
  retainSearchParams,
  useRouterState,
} from "@tanstack/react-router";
import { ShellLayout, ShellPage, Icon, Badge } from "@tinkermonkey/heimdall-ui";
import { APP_VERSION_LABEL } from "@/appVersion";
import { ErrorBoundary } from "@/components/ui/ErrorBoundary";
import { useCommandPaletteActions } from "@/hooks/useCommandPaletteActions";
import { createStaticPaletteActions } from "@/config/staticPaletteActions";
import { getWorkspacePath } from "@/lib/workspaceStorage";
import { useCommandPaletteStore } from "@/stores/commandPalette";
import { handTopbarSearchToPalette } from "@/components/shell/topbarSearch";
import { TopbarActions } from "@/components/shell/TopbarActions";
import { StatusBarSync } from "@/components/shell/StatusBarSync";
import { LlmKeyBanner } from "@/components/shell/LlmKeyBanner";
import { useCanvasStore } from "@/stores/canvas";
import { useBreadcrumbStore } from "@/stores/breadcrumbs";
import { useNavigatorStore } from "@/stores/navigator";
import { useChatPanelStore } from "@/stores/chatPanel";
import { ChatPanel } from "@/components/chat/ChatPanel";
import { useChatEntryPoints } from "@/components/chat/useChatEntryPoints";
import { useHealth, useConfig } from "@/api/hooks/admin";
import { API_PORT } from "@/api/client/axios";
import { useEntityCounts } from "@/api/hooks/ontology/useEntityCounts";
import { useQueryClient } from "@tanstack/react-query";
import { useChangeProposals } from "@/api/hooks/proposals";
import { QUERY_KEYS } from "@/api/config";
import { parseDatasetParam, type DatasetSearch } from "@/lib/datasetSearch";
import {
  DATA_AREA_CRUMB,
  NAV_ACTIONS,
  SIDEBAR_PATH_MAP,
  getActiveItemId,
  getBreadcrumbLabels,
  isFillPage,
  isSharedEntityPage,
} from "./-app-navigation";

export const Route = createFileRoute("/app")({
  // The chosen dataset applies to every page under /app and stays in the URL
  // as the user moves between them (clear it by setting `dataset: undefined`).
  validateSearch: (search: Record<string, unknown>): DatasetSearch => ({
    dataset: parseDatasetParam(search.dataset),
  }),
  search: { middlewares: [retainSearchParams<DatasetSearch>(["dataset"])] },
  beforeLoad: () => {
    const workspacePath = getWorkspacePath();
    if (!workspacePath) {
      throw redirect({ to: "/welcome" });
    }
  },
  component: AppShell,
});

interface SidebarUserFooterProps {
  workspaceName: string;
}

function SidebarUserFooter({ workspaceName }: SidebarUserFooterProps) {
  const name = "Local User";
  const initials = name
    .split(" ")
    .map((s) => s[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="sidebar-user-footer" data-testid="sidebar-user-footer">
      <div className="sidebar-user-footer__avatar" aria-hidden="true">
        {initials}
      </div>
      <div className="sidebar-user-footer__meta">
        <div className="sidebar-user-footer__name">{name}</div>
        <div className="sidebar-user-footer__context">{workspaceName}</div>
      </div>
      <Icon name="chevronDown" size={14} className="sidebar-user-footer__caret" />
    </div>
  );
}

function AppShell() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const { registerActions, unregisterActions } = useCommandPaletteStore();
  const navigate = useNavigate();
  const { location } = useRouterState();
  useCommandPaletteActions();
  useChatEntryPoints();
  const chatOpen = useChatPanelStore((s) => s.open);
  // Mount the panel the first time it opens, then keep it mounted (hidden when
  // closed) so a streaming answer and the conversation survive closing it.
  const [chatMounted, setChatMounted] = useState(chatOpen);
  useEffect(() => {
    if (chatOpen) setChatMounted(true);
  }, [chatOpen]);

  const { data: health, isError } = useHealth();
  const { data: config } = useConfig();
  // Sidebar counts: limit=1 requests that read each collection's `total`.
  const counts = useEntityCounts();
  const classCount = counts.classes ?? 0;
  const individualCount = counts.individuals ?? 0;
  const taxonomyCount = counts.taxonomies ?? 0;
  const schemeCount = counts.schemes ?? 0;
  const propertyCount = counts.properties ?? 0;
  const relationshipCount = counts.relationships ?? 0;
  // The badge counts open proposals, not pending operations; polling picks up
  // proposals made over MCP or by an import.
  const { data: openProposals } = useChangeProposals(
    { status: "open", limit: 1 },
    { refetchInterval: 30_000 },
  );
  // When the count changes, refresh the queue and entity-page lists that share
  // the (otherwise long-lived) proposal queries.
  const queryClient = useQueryClient();
  const openTotal = openProposals?.total;
  const seenOpenTotal = useRef(openTotal);
  useEffect(() => {
    if (openTotal === undefined) return;
    if (seenOpenTotal.current !== undefined && seenOpenTotal.current !== openTotal) {
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.changeProposalsRoot });
    }
    seenOpenTotal.current = openTotal;
  }, [openTotal, queryClient]);

  const workspaceName = (() => {
    const displayName = config?.sections?.workspace?.display_name;
    if (displayName && String(displayName).trim()) return String(displayName).trim();
    const rawPath = getWorkspacePath() ?? "";
    const base = rawPath.split("/").pop() ?? rawPath;
    return base.replace(/\.db$/i, "") || "workspace";
  })();

  // The canvas mode is the persisted choice from the top bar toggle.
  const darkCanvas = useCanvasStore((s) => s.darkCanvas);
  useEffect(() => {
    document.body.classList.toggle("dark-canvas", darkCanvas);
  }, [darkCanvas]);

  useEffect(() => {
    const navActions = NAV_ACTIONS.map((item) => ({
      id: item.id,
      label: item.label,
      description: item.description,
      onSelect: () => navigate({ to: item.to }),
    }));
    registerActions(navActions);
    return () => {
      unregisterActions(navActions.map((a) => a.id));
    };
  }, [registerActions, unregisterActions, navigate]);

  useEffect(() => {
    const staticActions = createStaticPaletteActions();
    registerActions(staticActions);
    return () => {
      unregisterActions(staticActions.map((a) => a.id));
    };
  }, [registerActions, unregisterActions]);

  const pathname = location.pathname;
  // The window scrolls; a page that fills the window (the graph, or any page
  // while the chat panel is docked) says so, and scrolls its own regions.
  const fillsWindow = chatOpen || isFillPage(pathname);
  const appLayoutClass = [
    "app-chat-layout",
    fillsWindow && "app-chat-layout--fill",
    chatOpen && "app-chat-layout--open",
  ]
    .filter(Boolean)
    .join(" ");
  const navigatorMode = useNavigatorStore((s) => s.mode);
  const activeItemId = getActiveItemId(pathname, navigatorMode);
  const pageCrumbs = useBreadcrumbStore((s) => (s.pathname === pathname ? s.crumbs : null));
  // Taxonomy, scheme and class pages root their breadcrumbs in the Navigator's area.
  const areaCrumbs =
    pageCrumbs && navigatorMode === "data" && isSharedEntityPage(pathname)
      ? [DATA_AREA_CRUMB, ...pageCrumbs.slice(1)]
      : pageCrumbs;
  const crumbs = areaCrumbs
    ? areaCrumbs.map(({ label, to }) => ({
        label,
        onClick: to ? () => navigate({ to }) : undefined,
      }))
    : getBreadcrumbLabels(pathname).map((label) => ({ label }));
  const breadcrumbs = [{ label: workspaceName }, ...crumbs];

  const isHealthy = !isError && health?.status === "healthy";
  const isDegraded = !isError && health?.status === "degraded";
  const apiPulseTone = isError ? "rose" : isDegraded ? "amber" : isHealthy ? "emerald" : "amber";

  const statusbarLeft = (
    <>
      <div className="statusbar__item statusbar__item--pulse">
        <div className={`statusbar__pulse statusbar__pulse--${apiPulseTone}`} />
        <span className="statusbar__label">graph daemon</span>
        {API_PORT && <span className="statusbar__label--mono">:{API_PORT}</span>}
      </div>
      {(classCount > 0 || individualCount > 0 || relationshipCount > 0) && (
        <>
          <div className="statusbar__divider" />
          <div className="statusbar__item">
            <span className="statusbar__label--mono">
              {classCount} cls · {individualCount} ind · {relationshipCount} rel
            </span>
          </div>
        </>
      )}
    </>
  );

  return (
    <ShellLayout
      appTitle={{ title: "Context Studio", version: APP_VERSION_LABEL }}
      topbar={{
        leadingContent: (
          <button
            type="button"
            className="workspace-switcher"
            data-testid="workspace-switcher"
            aria-label="Switch workspace"
          >
            <Badge color="amber" />
            <span className="workspace-switcher__label">{workspaceName}</span>
            <Icon name="chevronDown" size={12} />
          </button>
        ),
        breadcrumbs,
        searchPlaceholder: "Search workspace, run command, jump to…",
        onSearch: handTopbarSearchToPalette,
        searchHint: "⌘K",
        children: <TopbarActions />,
      }}
      sidebar={{
        sections: [
          {
            title: "",
            items: [
              { id: "dashboard", label: "Dashboard", icon: "dashboard" },
              {
                id: "proposals",
                label: "Proposals",
                icon: "gitBranch",
                count: openTotal || undefined,
              },
              { id: "claims", label: "Claims", icon: "check" },
              { id: "advocates", label: "Advocates", icon: "user" },
              {
                id: "schema",
                label: "Schema",
                icon: "schema",
                children: [
                  { id: "schema-taxonomies", label: "Taxonomies", count: taxonomyCount },
                  { id: "schema-schemes", label: "Concept schemes", count: schemeCount },
                  { id: "schema-classes", label: "Classes", count: classCount },
                  { id: "schema-properties", label: "Properties", count: propertyCount },
                  { id: "schema-relationships", label: "Relationships", count: relationshipCount },
                ],
              },
              {
                id: "data",
                label: "Data",
                icon: "data",
                children: [
                  { id: "data-individuals", label: "Individuals" },
                  { id: "data-datasets", label: "Datasets" },
                  { id: "data-sources", label: "Sources" },
                ],
              },
              { id: "external-reference", label: "External Reference", icon: "link" },
              {
                id: "pipelines",
                label: "Pipelines",
                icon: "pipeline",
                children: [
                  { id: "pipelines-types", label: "Pipeline types" },
                  { id: "pipelines-runs", label: "Runs" },
                  { id: "pipelines-gold", label: "Benchmark gold" },
                  { id: "pipelines-review-value", label: "Review value" },
                ],
              },
              {
                id: "graph",
                label: "Graph",
                icon: "graph",
                children: [
                  { id: "graph-data", label: "Data graph" },
                  { id: "graph-schema", label: "Schema graph" },
                ],
              },
              { id: "settings", label: "Configuration", icon: "settings" },
            ],
          },
        ],
        defaultExpandedIds: ["schema", "data", "graph"],
        activeItemId,
        collapsed: sidebarCollapsed,
        onCollapse: setSidebarCollapsed,
        onSelectItem: (itemId: string) => {
          const path = SIDEBAR_PATH_MAP[itemId];
          if (path) {
            navigate({ to: path });
          }
        },
        footer: <SidebarUserFooter workspaceName={workspaceName} />,
      }}
      statusbar={{
        left: statusbarLeft,
        right: <StatusBarSync />,
      }}
    >
      <ShellPage
        mode={fillsWindow ? "fill" : "scroll"}
        className={appLayoutClass}
        data-testid="app-chat-layout"
      >
        <div className="app-chat-layout__page">
          <LlmKeyBanner />
          <ErrorBoundary>
            <Outlet />
          </ErrorBoundary>
        </div>
        {chatMounted && <ChatPanel />}
      </ShellPage>
    </ShellLayout>
  );
}
