import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ErrorState } from "./ErrorState";

describe("ErrorState", () => {
  it("renders default title and error message inside an alert region", () => {
    render(<ErrorState message="Could not reach air quality service." />);

    const alert = screen.getByRole("alert");
    expect(alert).toBeInTheDocument();
    expect(screen.getByText("Unable to load data")).toBeInTheDocument();
    expect(screen.getByText("Could not reach air quality service.")).toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("renders custom title, action label, and invokes onRetry when clicked", () => {
    const onRetry = vi.fn();
    render(
      <ErrorState
        title="Sensor Offline"
        message="Upstream API timed out."
        onRetry={onRetry}
        actionLabel="Try Again"
      />
    );

    expect(screen.getByText("Sensor Offline")).toBeInTheDocument();
    const button = screen.getByRole("button", { name: /Try Again/i });
    fireEvent.click(button);

    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
