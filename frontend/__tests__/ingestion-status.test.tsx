import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { IngestionStatus, formatBytes } from "@/components/ui/IngestionStatus";

describe("IngestionStatus", () => {
  it("shows the status text with spaces", () => {
    render(<IngestionStatus status="indexed" />);
    expect(screen.getByText("indexed")).toBeTruthy();
  });
  it("formats sizes", () => {
    expect(formatBytes(500)).toBe("500 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(3 * 1024 * 1024)).toBe("3.0 MB");
  });
});
