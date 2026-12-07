import { Link } from "@tanstack/react-router";
import { Icon } from "@tinkermonkey/heimdall-ui";
import { useHealth } from "@/api/hooks/admin";

/**
 * Shown on every page while no Anthropic API key is configured: the app runs,
 * but anything that calls a model is off until a key is added in Settings.
 */
export function LlmKeyBanner() {
  const { data: health } = useHealth();
  if (!health || (health.llm_providers_available ?? []).length > 0) return null;

  return (
    <div className="llm-key-banner" role="status" data-testid="llm-key-banner">
      <Icon name="info" size={14} />
      <span>
        No Anthropic API key is set, so extraction and chat are off. Browsing and editing your
        ontology work without one.
      </span>
      <Link to="/app/settings" className="llm-key-banner__link" data-testid="llm-key-banner-link">
        Add a key in Settings
      </Link>
    </div>
  );
}
