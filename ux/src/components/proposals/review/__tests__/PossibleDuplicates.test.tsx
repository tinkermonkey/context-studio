/**
 * A pending individual create shows what it may duplicate in the dataset as it
 * is now, and one click applies it as that individual (#2067). A create that
 * failed on an exact title clash offers the clashing one.
 */
import { describe, it, expect, vi, afterEach } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { render } from "@/test/test-utils";
import type { ProposedOperation } from "@/api/services/proposals";
import { createProposedOperation } from "@/api/services/__tests__/fixtures/proposals.fixtures";
import { MAX_SHOWN, PossibleDuplicates, matchText } from "../PossibleDuplicates";

vi.mock("@tanstack/react-router", async () => {
  const actual = await vi.importActual("@tanstack/react-router");
  return { ...actual, useNavigate: () => vi.fn() };
});

type Flag = NonNullable<ProposedOperation["possible_duplicates"]>[number];

function flag(extra: Partial<Flag> = {}): Flag {
  return {
    individual_id: "ind-1",
    title: "Mastodon",
    class_ids: ["c-1"],
    class_titles: ["Product"],
    matched_by: "key",
    similarity: null,
    same_class: true,
    offered: false,
    created_at: "2026-12-08T11:50:00Z",
    proposal_id: "prop-landed",
    proposal_title: "First extraction",
    ...extra,
  };
}

function create(flags: Flag[], status: ProposedOperation["status"] = "pending") {
  return createProposedOperation({
    id: "op-create",
    op: "create",
    kind: "individual",
    target_id: null,
    ref: "i1",
    fields: { title: "Mastodon server", class_ids: ["c-1"] },
    status,
    possible_duplicates: flags,
  });
}

afterEach(() => vi.useRealTimers());

describe("PossibleDuplicates", () => {
  it("shows the match, why it matched and where it came from", () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-08T12:00:00Z"));
    render(<PossibleDuplicates operation={create([flag()])} onUse={vi.fn()} />);

    const callout = screen.getByTestId("review-possible-duplicates");
    expect(callout).toHaveTextContent("Possible duplicate");
    expect(callout).toHaveTextContent("Mastodon");
    expect(callout).toHaveTextContent("same name once case, plurals and suffixes are ignored");
    expect(screen.getByTestId("review-possible-duplicate-origin-ind-1")).toHaveTextContent(
      "landed 10m ago from proposal First extraction",
    );
    expect(screen.getByRole("link", { name: "First extraction" })).toHaveAttribute(
      "href",
      expect.stringContaining("prop-landed"),
    );
  });

  it("leaves out a match the card already offers while it awaits a decision", () => {
    const { rerender } = render(
      <PossibleDuplicates operation={create([flag({ offered: true })])} onUse={vi.fn()} />,
    );
    expect(screen.queryByTestId("review-possible-duplicates")).not.toBeInTheDocument();

    rerender(
      <PossibleDuplicates
        operation={create([flag({ offered: true, matched_by: "title" })], "failed")}
        onUse={vi.fn()}
      />,
    );
    expect(screen.getByTestId("review-use-possible-duplicate-ind-1")).toHaveTextContent(
      "Use the existing one",
    );
  });

  it("applies the create as that individual when Use this one is pressed", async () => {
    const onUse = vi.fn();
    render(<PossibleDuplicates operation={create([flag()])} onUse={onUse} />);

    await userEvent.click(screen.getByTestId("review-use-possible-duplicate-ind-1"));

    expect(onUse).toHaveBeenCalledWith("ind-1");
    expect(screen.getByTestId("review-use-possible-duplicate-ind-1")).toHaveTextContent(
      "Use this one",
    );
  });

  it("offers the clashing individual of a failed create as the existing one", () => {
    const clash = flag({ matched_by: "title", individual_id: "ind-2" });
    render(<PossibleDuplicates operation={create([clash], "failed")} onUse={vi.fn()} />);

    expect(screen.getByTestId("review-use-possible-duplicate-ind-2")).toHaveTextContent(
      "Use the existing one",
    );
  });

  it("does not press anything while busy", () => {
    render(<PossibleDuplicates operation={create([flag()])} onUse={vi.fn()} busy />);

    expect(screen.getByTestId("review-use-possible-duplicate-ind-1")).toBeDisabled();
  });

  it("is absent without flags", () => {
    render(<PossibleDuplicates operation={create([])} onUse={vi.fn()} />);

    expect(screen.queryByTestId("review-possible-duplicates")).not.toBeInTheDocument();
  });

  it("lists the strongest few and counts the rest", () => {
    const many = Array.from({ length: MAX_SHOWN + 2 }, (_, i) =>
      flag({ individual_id: `ind-${i}`, title: `Match ${i}`, proposal_id: null }),
    );
    render(<PossibleDuplicates operation={create(many)} onUse={vi.fn()} />);

    expect(screen.getAllByRole("listitem")).toHaveLength(MAX_SHOWN);
    expect(screen.getByTestId("review-possible-duplicates")).toHaveTextContent("and 2 more");
  });
});

describe("matchText", () => {
  it("says a title in another class is another class", () => {
    expect(
      matchText(flag({ matched_by: "title", same_class: false, class_titles: ["Place"] })),
    ).toBe("same title, but in Place: another class");
  });

  it("gives a similarity to two places", () => {
    expect(matchText(flag({ matched_by: "similarity", similarity: 0.9312 }))).toBe(
      "similar title (similarity 0.93), in Product",
    );
  });
});
