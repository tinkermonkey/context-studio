import type { SourceSpan } from "@/api/services/pipeline";

/** A provenance span tagged with the key of the item it belongs to. */
export interface KeyedSpan extends SourceSpan {
  key: string;
}

export interface LocatedSpan extends KeyedSpan {
  start: number;
  end: number;
}

export interface TextSegment {
  start: number;
  end: number;
  covering: LocatedSpan[];
}

export const isLocated = (s: SourceSpan): s is SourceSpan & { start: number; end: number } =>
  s.start != null && s.end != null;

/**
 * Split text at every span boundary. Overlapping spans produce segments covered
 * by several keys; spans without offsets (unlocated) are skipped here and shown
 * only in the inspector's provenance list.
 */
export function segmentText(text: string, spans: KeyedSpan[]): TextSegment[] {
  const located = spans.filter(
    (s): s is LocatedSpan => isLocated(s) && s.start < s.end && s.end <= text.length,
  );
  const cuts = Array.from(
    new Set([0, text.length, ...located.flatMap((s) => [s.start, s.end])]),
  ).sort((a, b) => a - b);
  const segments: TextSegment[] = [];
  for (let i = 0; i < cuts.length - 1; i++) {
    const start = cuts[i];
    const end = cuts[i + 1];
    segments.push({
      start,
      end,
      covering: located.filter((s) => s.start <= start && s.end >= end),
    });
  }
  return segments;
}
