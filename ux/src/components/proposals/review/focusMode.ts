/**
 * Focus mode (#1978): the source, list and inspector cover the whole window.
 * The choice is remembered per viewer (#2063), so a reviewer working through a
 * queue stays focused from one proposal to the next; a storage that fails (a
 * private window, blocked site data) just forgets it, as the pane fold does.
 */
import { useCallback, useState } from "react";

export const FOCUS_MODE_KEY = "context-studio.review.focused";

export function readFocusMode(): boolean {
  try {
    return window.localStorage.getItem(FOCUS_MODE_KEY) === "on";
  } catch {
    return false;
  }
}

function writeFocusMode(on: boolean) {
  try {
    if (on) window.localStorage.setItem(FOCUS_MODE_KEY, "on");
    else window.localStorage.removeItem(FOCUS_MODE_KEY);
  } catch {
    // Remembering is a convenience: without storage focus lasts for this page only.
  }
}

/** Focus mode, remembered: setFocused takes a value or an updater, as useState's does. */
export function useFocusMode() {
  const [focused, setFocusedState] = useState<boolean>(readFocusMode);
  const setFocused = useCallback((next: boolean | ((on: boolean) => boolean)) => {
    setFocusedState((on) => {
      const value = typeof next === "function" ? next(on) : next;
      writeFocusMode(value);
      return value;
    });
  }, []);
  return [focused, setFocused] as const;
}
