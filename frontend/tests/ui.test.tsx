import React from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import { EmptyState, formatMetric, StatusBadge } from "@/components/ui/Primitives";
import LandingPage from "@/app/page";

describe("OpsTwin UI Primitives & Landing Page", () => {
  it("distinguishes unavailable metrics from zero values", () => {
    expect(formatMetric(null, " ms")).toBe("N/A");
    expect(formatMetric(undefined, "%")).toBe("N/A");
    expect(formatMetric(0, "%")).toBe("0.0%");
    expect(formatMetric(12.34, " ms")).toBe("12.3 ms");
  });

  it("renders status badges and empty states cleanly", () => {
    render(
      <div>
        <StatusBadge value="healthy" />
        <EmptyState title="No telemetry" description="Poll services to collect data." />
      </div>
    );
    expect(screen.getByText("healthy")).toBeTruthy();
    expect(screen.getByText("No telemetry")).toBeTruthy();
  });

  it("renders the OpsTwin AI landing page lifecycle sections", () => {
    render(<LandingPage />);
    expect(screen.getByText("OpsTwin AI")).toBeTruthy();
    expect(screen.getByText("01. Design")).toBeTruthy();
    expect(screen.getByText("02. Build")).toBeTruthy();
    expect(screen.getByText("03. Operate")).toBeTruthy();
  });
});
