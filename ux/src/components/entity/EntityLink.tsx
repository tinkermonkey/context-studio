import type { MouseEvent, ReactNode } from "react";
import { useNavigate } from "@tanstack/react-router";
import { entityPath, type PageKind } from "@/lib/entityPaths";

interface EntityLinkProps {
  kind: PageKind;
  id: string;
  children: ReactNode;
  /** Query parameters for the page, such as the rule a mapping page highlights. */
  search?: Record<string, string>;
  className?: string;
  "data-testid"?: string;
}

/**
 * A link to an entity page: a real href (so it can open in a new tab) that
 * navigates client-side on a plain click.
 */
export function EntityLink({
  kind,
  id,
  children,
  search,
  className = "entity-link",
  "data-testid": testId,
}: EntityLinkProps) {
  const navigate = useNavigate();
  const path = entityPath(kind, id);
  const query = search ? new URLSearchParams(search).toString() : "";
  const href = query ? `${path}?${query}` : path;

  const handleClick = (event: MouseEvent<HTMLAnchorElement>) => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    navigate({ to: path, search });
  };

  return (
    <a href={href} className={className} onClick={handleClick} data-testid={testId}>
      {children}
    </a>
  );
}
