import { useMemo } from "react";
import { CommandPalette as HeimdallCommandPalette, type Command } from "@tinkermonkey/heimdall-ui";
import { useCommandPaletteStore } from "@/stores/commandPalette";
import { useKeyboardShortcut } from "@/hooks/useKeyboardShortcut";

export function CommandPalette() {
  const { open, query, actions, closePalette, togglePalette, setQuery } = useCommandPaletteStore();

  useKeyboardShortcut({ key: "k", modifiers: ["meta"], onKeydown: togglePalette });
  useKeyboardShortcut({ key: "Escape", onKeydown: closePalette, enabled: open });

  const filtered = useMemo(() => {
    if (!query.trim()) return actions;
    const q = query.toLowerCase();
    return actions.filter(
      (a) => a.label.toLowerCase().includes(q) || a.description?.toLowerCase().includes(q),
    );
  }, [query, actions]);

  const commands: Command[] = useMemo(
    () =>
      filtered.map((action) => ({
        id: action.id,
        label: action.label,
        description: action.description,
        icon: action.icon,
        onSelect: () => {
          action.onSelect();
          closePalette();
        },
      })),
    [filtered, closePalette],
  );

  // The store holds the query, so text typed in the topbar search can start
  // the palette with it and entity actions can be searched server-side.
  return (
    <HeimdallCommandPalette
      open={open}
      onClose={closePalette}
      commands={commands}
      placeholder="Search or run command…"
      query={query}
      onQueryChange={setQuery}
    />
  );
}
