import { describe, expect, it } from "vitest";
import { isActive, NAV_ITEMS } from "@/components/layout/nav";

describe("nav", () => {
  it("lists every console page exactly once", () => {
    const hrefs = NAV_ITEMS.map((i) => i.href);
    expect(hrefs).toEqual([
      "/dashboard",
      "/tickets",
      "/approvals",
      "/customers",
      "/escalations",
      "/knowledge",
      "/agents",
      "/analytics",
      "/policies",
      "/audit",
      "/settings",
    ]);
    expect(new Set(hrefs).size).toBe(hrefs.length);
  });

  it("gives every item a label", () => {
    expect(NAV_ITEMS.every((i) => i.label.length > 0)).toBe(true);
  });

  it("marks a page and its sub-pages active, but not a page that only shares a prefix", () => {
    expect(isActive("/tickets/abc", "/tickets")).toBe(true);
    expect(isActive("/ticketsX", "/tickets")).toBe(false);
  });
});
