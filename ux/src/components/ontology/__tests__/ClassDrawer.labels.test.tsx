/**
 * The class drawer's field labels carry `form-group-label`, the one class that
 * gives labels the canvas's text colour in both canvas modes (#1545). jsdom
 * loads no CSS, so the colour itself is checked in the browser (visual QA);
 * here a label that drops the class, and so the colour, fails.
 */
import { describe, it, expect, beforeAll, afterEach, afterAll } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { setupServer } from "msw/node";
import { render } from "@/test/test-utils";
import { component, entityPageHandlers } from "@/test/entityPageHandlers";
import { ClassDrawer } from "../ClassDrawer";

const server = setupServer(...entityPageHandlers);

beforeAll(() => server.listen({ onUnhandledRequest: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe("ClassDrawer field labels", () => {
  it("styles ID, Description, Domain and Parent Class with the shared label class", async () => {
    const user = userEvent.setup();
    render(<ClassDrawer classData={component} />);

    await user.click(await screen.findByTestId("inline-inspector-edit-button"));

    for (const text of ["ID", "Description", "Domain", "Parent Class"]) {
      const label = await screen.findByText(text, { selector: "label" });
      expect(label).toHaveClass("form-group-label");
    }
  });
});
