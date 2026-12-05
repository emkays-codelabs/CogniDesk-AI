export type NavItem = { href: string; label: string };
export type NavGroup = { label: string; items: readonly NavItem[] };

/** The one place navigation is declared; the sidebar renders these groups. Only pages that exist are listed. */
export const NAV_GROUPS: readonly NavGroup[] = [
  { label: "Overview", items: [{ href: "/dashboard", label: "Dashboard" }] },
  {
    label: "Customer support",
    items: [
      { href: "/tickets", label: "Tickets" },
      { href: "/approvals", label: "Approvals" },
      { href: "/customers", label: "Customers" },
      { href: "/escalations", label: "Escalations" },
    ],
  },
  {
    label: "AI intelligence",
    items: [
      { href: "/knowledge", label: "Knowledge" },
      { href: "/agents", label: "Agents" },
      { href: "/analytics", label: "Analytics" },
      { href: "/policies", label: "Tools and policies" },
    ],
  },
  {
    label: "Administration",
    items: [
      { href: "/audit", label: "Audit" },
      { href: "/settings", label: "Settings" },
    ],
  },
];

/** Every item in display order (the groups, flattened). */
export const NAV_ITEMS: readonly NavItem[] = NAV_GROUPS.flatMap((g) => g.items);

export function isActive(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}
