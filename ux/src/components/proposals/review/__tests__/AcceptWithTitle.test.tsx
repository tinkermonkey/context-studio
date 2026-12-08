/** OR ANOTHER TITLE (#2069): the corrected title, with or without another class. */
import { describe, it, expect, vi } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { render } from "@/test/test-utils";
import { AcceptWithTitle } from "../AcceptWithTitle";

function renderForm(onAccept = vi.fn()) {
  render(
    <AcceptWithTitle
      title="Mastodon server"
      classes={[{ id: "c-app" }, { id: "c-svc" }]}
      classLabel={(id) => (id === "c-app" ? "Application" : "Service")}
      busy={false}
      onAccept={onAccept}
    />,
  );
  return onAccept;
}

describe("AcceptWithTitle", () => {
  it("sends the corrected title alone, on Enter", async () => {
    const user = userEvent.setup();
    const onAccept = renderForm();
    await user.click(screen.getByTestId("review-title-open"));
    const input = screen.getByTestId("review-title-input");
    expect(input).toHaveValue("Mastodon server");
    await user.clear(input);
    await user.type(input, "  Mastodon {Enter}");
    expect(onAccept).toHaveBeenCalledWith("Mastodon", undefined);
  });

  it("sends the class picked with it", async () => {
    const user = userEvent.setup();
    const onAccept = renderForm();
    await user.click(screen.getByTestId("review-title-open"));
    await user.type(screen.getByTestId("review-title-input"), "s");
    await user.selectOptions(screen.getByTestId("review-title-class"), "Service");
    await user.click(screen.getByTestId("review-title-submit"));
    expect(onAccept).toHaveBeenCalledWith("Mastodon servers", "c-svc");
  });

  it("sends nothing while the title is unchanged or empty, and Escape closes it", async () => {
    const user = userEvent.setup();
    const onAccept = renderForm();
    await user.click(screen.getByTestId("review-title-open"));
    expect(screen.getByTestId("review-title-submit")).toBeDisabled();
    await user.clear(screen.getByTestId("review-title-input"));
    expect(screen.getByTestId("review-title-submit")).toBeDisabled();
    await user.keyboard("{Escape}");
    expect(screen.queryByTestId("review-title-form")).not.toBeInTheDocument();
    expect(onAccept).not.toHaveBeenCalled();
  });
});
