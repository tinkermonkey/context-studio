import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SourceText } from "../SourceText";

const MARKS = {
  className: "source",
  markClassName: (keys: string[], active: boolean) =>
    ["span", active ? "span--active" : "", keys.length > 1 ? "span--overlap" : ""]
      .filter(Boolean)
      .join(" "),
  markLabel: () => undefined,
  markTestId: "mark",
};

const TEXT = "Alpha beta gamma delta";
// "beta gamma" (a) overlaps "gamma delta" (b); "zeta" (c) is unlocated.
const SPANS = [
  { key: "a", quote: "beta gamma", start: 6, end: 16 },
  { key: "b", quote: "gamma delta", start: 11, end: 22 },
  { key: "c", quote: "zeta", start: null, end: null },
];

describe("SourceText", () => {
  it("renders the full text with a data-testid root", () => {
    const { container } = render(
      <SourceText
        {...MARKS}
        text={TEXT}
        spans={SPANS}
        onSelectKey={vi.fn()}
        data-testid="source-root"
      />,
    );
    expect(screen.getByTestId("source-root")).toHaveClass("source");
    expect(container.textContent).toBe(TEXT);
  });

  it("highlights located spans as buttons and splits overlaps", () => {
    render(<SourceText {...MARKS} text={TEXT} spans={SPANS} onSelectKey={vi.fn()} />);
    const marks = screen.getAllByTestId("mark");
    expect(marks.map((m) => m.textContent)).toEqual(["beta ", "gamma", " delta"]);
    marks.forEach((m) => {
      expect(m).toHaveAttribute("role", "button");
      expect(m).toHaveAttribute("tabindex", "0");
      expect(m).toHaveClass("span");
    });
    expect(marks[1]).toHaveClass("span--overlap");
    expect(marks[1]).toHaveAttribute("data-span-keys", "a b");
    expect(marks[0]).not.toHaveClass("span--overlap");
  });

  it("does not render unlocated spans", () => {
    render(<SourceText {...MARKS} text={TEXT} spans={SPANS} onSelectKey={vi.fn()} />);
    const keys = screen.getAllByTestId("mark").map((m) => m.getAttribute("data-span-keys"));
    expect(keys.join(" ")).not.toContain("c");
  });

  it("marks segments of the active item with the active class and aria-current", () => {
    render(<SourceText {...MARKS} text={TEXT} spans={SPANS} activeKey="b" onSelectKey={vi.fn()} />);
    const [beta, gamma, delta] = screen.getAllByTestId("mark");
    expect(beta).not.toHaveClass("span--active");
    expect(gamma).toHaveClass("span--active");
    expect(delta).toHaveClass("span--active");
    expect(delta).toHaveAttribute("aria-current", "true");
    expect(beta).not.toHaveAttribute("aria-current");
  });

  it("selects the linked item on click and cycles through overlapping items", async () => {
    const onSelect = vi.fn();
    const { rerender } = render(
      <SourceText {...MARKS} text={TEXT} spans={SPANS} onSelectKey={onSelect} />,
    );
    await userEvent.click(screen.getAllByTestId("mark")[1]);
    expect(onSelect).toHaveBeenLastCalledWith("a");

    rerender(
      <SourceText {...MARKS} text={TEXT} spans={SPANS} activeKey="a" onSelectKey={onSelect} />,
    );
    await userEvent.click(screen.getAllByTestId("mark")[1]);
    expect(onSelect).toHaveBeenLastCalledWith("b");
  });

  it("selects with the keyboard (Enter)", async () => {
    const onSelect = vi.fn();
    render(<SourceText {...MARKS} text={TEXT} spans={SPANS} onSelectKey={onSelect} />);
    screen.getAllByTestId("mark")[2].focus();
    await userEvent.keyboard("{Enter}");
    expect(onSelect).toHaveBeenCalledWith("b");
  });

  it("takes its container class, highlight classes, labels and test id from the caller", () => {
    render(
      <SourceText
        text={TEXT}
        spans={SPANS}
        activeKey="a"
        onSelectKey={vi.fn()}
        className="review-source__text"
        markClassName={(keys, active) => `mark-${keys.join("-")}${active ? " mark--on" : ""}`}
        markLabel={(keys, chunk) => `${chunk}: ${keys.join(", ")}`}
        markTestId="review-mark"
        data-testid="review-source-text"
      />,
    );
    expect(screen.getByTestId("review-source-text")).toHaveClass("review-source__text");
    const marks = screen.getAllByTestId("review-mark");
    expect(marks[0]).toHaveClass("mark-a", "mark--on");
    expect(marks[1]).toHaveClass("mark-a-b");
    expect(marks[1]).toHaveAttribute("aria-label", "gamma: a, b");
  });

  describe("bringing the active item into view (#2066)", () => {
    // "one" twice in the text; its evidence lists the later passage first.
    const LONG = "one two three four five six one seven";
    const TWICE = [
      { key: "x", quote: "one", start: 30, end: 33 },
      { key: "x", quote: "one", start: 0, end: 3 },
      { key: "y", quote: "four", start: 14, end: 18 },
    ];
    // jsdom has no layout: each mark sits at 100px per character offset, the box shows 100px.
    function layout(container: HTMLElement) {
      const box = container.querySelector("p") as HTMLParagraphElement;
      Object.defineProperty(box, "clientHeight", { value: 100, configurable: true });
      const scrollTo = vi.fn();
      box.scrollTo = scrollTo as unknown as typeof box.scrollTo;
      box.querySelectorAll<HTMLElement>("mark").forEach((mark) => {
        const start = Number(mark.dataset.start);
        Object.defineProperty(mark, "offsetTop", { value: start * 100, configurable: true });
        Object.defineProperty(mark, "offsetHeight", { value: 20, configurable: true });
      });
      return scrollTo;
    }

    it("scrolls to the highlight at activeStart (the first evidence passage), not the first in the text", () => {
      const { container, rerender } = render(
        <SourceText {...MARKS} text={LONG} spans={TWICE} activeKey="y" onSelectKey={vi.fn()} />,
      );
      const scrollTo = layout(container);
      rerender(
        <SourceText
          {...MARKS}
          text={LONG}
          spans={TWICE}
          activeKey="x"
          activeStart={30}
          onSelectKey={vi.fn()}
        />,
      );
      expect(scrollTo).toHaveBeenLastCalledWith({ top: 3000 - 100 / 3, behavior: "smooth" });
    });

    it("without activeStart, scrolls to the item's first highlight in the text", () => {
      const { container, rerender } = render(
        <SourceText {...MARKS} text={LONG} spans={TWICE} activeKey="y" onSelectKey={vi.fn()} />,
      );
      const scrollTo = layout(container);
      rerender(
        <SourceText {...MARKS} text={LONG} spans={TWICE} activeKey="x" onSelectKey={vi.fn()} />,
      );
      // The first "one" is at the top: in view only if scrolled there.
      expect(scrollTo).not.toHaveBeenCalledWith(expect.objectContaining({ top: 2900 }));
    });

    it("stays put when the item was selected by a click on one of its highlights", async () => {
      const onSelect = vi.fn();
      const { container, rerender } = render(
        <SourceText {...MARKS} text={LONG} spans={TWICE} activeKey="y" onSelectKey={onSelect} />,
      );
      const scrollTo = layout(container);
      await userEvent.click(container.querySelector('mark[data-start="0"]') as HTMLElement);
      expect(onSelect).toHaveBeenLastCalledWith("x");
      rerender(
        <SourceText
          {...MARKS}
          text={LONG}
          spans={TWICE}
          activeKey="x"
          activeStart={30}
          onSelectKey={onSelect}
        />,
      );
      expect(scrollTo).not.toHaveBeenCalled();
    });
  });
});
