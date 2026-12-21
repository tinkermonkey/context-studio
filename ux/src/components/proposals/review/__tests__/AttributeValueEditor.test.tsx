/** #2228: a value row's editor, one per datatype, with what was proposed and why a value can't be taken. */
import { describe, it, expect, vi } from "vitest";
import { fireEvent, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { render } from "@/test/test-utils";
import { statusAttribute } from "@/test/entityPageHandlers";
import { AttributeValueEditor, type ValueEditing } from "../AttributeValueEditor";

function renderEditor(
  datatype: string,
  allowed: string[] | null,
  editing: Partial<ValueEditing> & { proposed: unknown },
) {
  const onEdit = vi.fn();
  const onUndo = vi.fn();
  const props = { disabled: false, onEdit, onUndo, ...editing };
  const attribute = { ...statusAttribute, identifier: "x", datatype, allowed_values: allowed };
  const view = render(
    <AttributeValueEditor attribute={attribute} identifier="x" editing={props}>
      <span>the value as it stands</span>
    </AttributeValueEditor>,
  );
  return { onEdit, onUndo, attribute, props, ...view };
}

async function open() {
  const user = userEvent.setup();
  const edit = screen.getByTestId("review-attribute-x-edit");
  expect(edit).toHaveClass("review-link");
  expect(edit).toHaveAttribute("aria-expanded", "false");
  await user.click(edit);
  return user;
}

describe("AttributeValueEditor", () => {
  it("shows the value until Edit opens the editor, and Done closes it", async () => {
    renderEditor("string", null, { proposed: "a" });
    expect(screen.getByTestId("review-attribute-x-value")).toHaveClass("review-value");
    expect(screen.getByText("the value as it stands")).toBeInTheDocument();
    const user = await open();
    expect(screen.queryByText("the value as it stands")).not.toBeInTheDocument();
    expect(screen.getByTestId("review-attribute-x-editor")).toHaveAttribute("role", "group");
    await user.click(screen.getByTestId("review-attribute-x-done"));
    expect(screen.getByText("the value as it stands")).toBeInTheDocument();
  });

  it("picks one of the allowed values", async () => {
    const { onEdit } = renderEditor("string", ["open", "done"], { proposed: "open" });
    const user = await open();
    await user.selectOptions(screen.getByTestId("review-attribute-x-select"), "done");
    expect(onEdit).toHaveBeenCalledWith("done");
  });

  it("puts the proposed value back when it is picked again", async () => {
    const { onEdit, onUndo } = renderEditor("string", ["open", "done"], {
      proposed: "open",
      edited: "done",
    });
    const user = await open();
    await user.selectOptions(screen.getByTestId("review-attribute-x-select"), "open");
    expect(onUndo).toHaveBeenCalled();
    expect(onEdit).not.toHaveBeenCalled();
  });

  it("edits text", async () => {
    const { onEdit } = renderEditor("string", null, { proposed: "Rome" });
    await open();
    fireEvent.change(screen.getByTestId("review-attribute-x-input"), {
      target: { value: "Milan" },
    });
    expect(onEdit).toHaveBeenCalledWith("Milan");
  });

  it("edits a number as a number", async () => {
    const { onEdit } = renderEditor("number", null, { proposed: 2 });
    await open();
    const input = screen.getByTestId("review-attribute-x-input");
    expect(input).toHaveAttribute("type", "number");
    fireEvent.change(input, { target: { value: "2.5" } });
    expect(onEdit).toHaveBeenCalledWith(2.5);
  });

  it("says a whole number is needed, and the error clears once the value parses", async () => {
    const { onEdit, rerender, attribute, props } = renderEditor("integer", null, { proposed: 2 });
    await open();
    fireEvent.change(screen.getByTestId("review-attribute-x-input"), {
      target: { value: "2.5" },
    });
    const unparsed = onEdit.mock.calls[0][0];
    expect(unparsed).toEqual({ unparsed: "2.5", problem: "Enter a whole number." });
    rerender(
      <AttributeValueEditor
        attribute={attribute}
        identifier="x"
        editing={{ ...props, edited: unparsed }}
      >
        <span>shown</span>
      </AttributeValueEditor>,
    );
    const input = screen.getByTestId("review-attribute-x-input");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent("Enter a whole number.");
    fireEvent.change(input, { target: { value: "3" } });
    expect(onEdit).toHaveBeenLastCalledWith(3);
    rerender(
      <AttributeValueEditor attribute={attribute} identifier="x" editing={{ ...props, edited: 3 }}>
        <span>shown</span>
      </AttributeValueEditor>,
    );
    expect(screen.queryByText("Enter a whole number.")).not.toBeInTheDocument();
  });

  it("edits true or false", async () => {
    const { onEdit } = renderEditor("boolean", null, { proposed: true });
    const user = await open();
    await user.selectOptions(screen.getByTestId("review-attribute-x-select"), "false");
    expect(onEdit).toHaveBeenCalledWith(false);
  });

  it("edits a date", async () => {
    const { onEdit } = renderEditor("date", null, { proposed: "2026-01-01" });
    await open();
    const input = screen.getByTestId("review-attribute-x-input");
    expect(input).toHaveAttribute("type", "date");
    fireEvent.change(input, { target: { value: "2026-12-21" } });
    expect(onEdit).toHaveBeenCalledWith("2026-12-21");
  });

  it("marks an edited value with what was proposed, and Undo puts it back", async () => {
    const { onUndo } = renderEditor("string", null, { proposed: "Rome", edited: "Milan" });
    expect(screen.getByTestId("review-attribute-x-value")).toHaveClass("review-value--edited");
    expect(screen.getByTestId("review-attribute-x-changed")).toHaveTextContent("Changed from Rome");
    await userEvent.setup().click(screen.getByTestId("review-attribute-x-undo"));
    expect(onUndo).toHaveBeenCalled();
  });

  it("shows the server's refusal on the row", () => {
    renderEditor("string", null, {
      proposed: "Rome",
      edited: "Milan",
      refusal: "data_properties 'x' allows only ['Rome']",
    });
    expect(screen.getByTestId("review-attribute-x-error")).toHaveTextContent("allows only");
  });

  it("has no editor for a list or an object", () => {
    renderEditor("array", null, { proposed: ["a"] });
    expect(screen.getByText("the value as it stands")).toBeInTheDocument();
    expect(screen.queryByTestId("review-attribute-x-edit")).not.toBeInTheDocument();
  });

  it("keeps a decimal as it is typed, though it parses to a whole number", async () => {
    const { onEdit, onUndo } = renderEditor("number", null, { proposed: 3 });
    await open();
    const input = screen.getByTestId("review-attribute-x-input");
    fireEvent.change(input, { target: { value: "3.0" } });
    expect(onUndo).toHaveBeenCalled();
    expect(input).toHaveValue(3);
    expect((input as HTMLInputElement).value).toBe("3.0");
    fireEvent.change(input, { target: { value: "3.05" } });
    expect(onEdit).toHaveBeenCalledWith(3.05);
    expect((input as HTMLInputElement).value).toBe("3.05");
  });

  it("puts focus in the editor as it opens and back on Edit as it closes", async () => {
    renderEditor("string", null, { proposed: "Rome" });
    const user = await open();
    expect(screen.getByTestId("review-attribute-x-input")).toHaveFocus();
    await user.click(screen.getByTestId("review-attribute-x-done"));
    expect(screen.getByTestId("review-attribute-x-edit")).toHaveFocus();
    await user.click(screen.getByTestId("review-attribute-x-edit"));
    await user.keyboard("{Escape}");
    expect(screen.queryByTestId("review-attribute-x-editor")).not.toBeInTheDocument();
    expect(screen.getByTestId("review-attribute-x-edit")).toHaveFocus();
  });
});
