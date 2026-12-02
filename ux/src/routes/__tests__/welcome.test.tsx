import { describe, it, expect, vi } from "vitest";
import type React from "react";
import { render } from "@testing-library/react";

vi.mock("@tanstack/react-router", () => ({
  createFileRoute: () => (options: object) => ({ options }),
  useNavigate: () => vi.fn(),
}));
vi.mock("@/components/workspace/WorkspaceSwitcher", () => ({
  WorkspaceSwitcher: () => <div className="modal__header" />,
}));

import { Route } from "../welcome";

describe("welcome page", () => {
  it("wraps the workspace picker in the welcome-page scope that draws the logo in its header", () => {
    const WelcomePage = (Route as unknown as { options: { component: () => React.ReactElement } }).options
      .component;
    const { getByTestId } = render(<WelcomePage />);
    const page = getByTestId("welcome-page");
    expect(page).toHaveClass("welcome-page");
    expect(page.querySelector(".modal__header")).not.toBeNull();
  });
});
