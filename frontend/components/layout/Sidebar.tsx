"use client";

import {
  Activity,
  BarChart3,
  BookOpen,
  CheckCircle2,
  LayoutDashboard,
  PanelLeftClose,
  PanelLeftOpen,
  ScrollText,
  Settings,
  ShieldCheck,
  Siren,
  Ticket,
  UserRound,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { isActive, NAV_GROUPS } from "./nav";

const ICONS: Record<string, LucideIcon> = {
  "/dashboard": LayoutDashboard,
  "/tickets": Ticket,
  "/approvals": CheckCircle2,
  "/customers": UserRound,
  "/knowledge": BookOpen,
  "/escalations": Siren,
  "/agents": Activity,
  "/analytics": BarChart3,
  "/policies": ShieldCheck,
  "/audit": ScrollText,
  "/settings": Settings,
};

type Props = { collapsed?: boolean; onToggle?: () => void; onNavigate?: () => void };

/** The navigation list. Collapsed shows icons only; the label stays as the tooltip and the accessible name. */
export function SidebarContent({ collapsed = false, onToggle, onNavigate }: Props) {
  const pathname = usePathname();
  return (
    <>
      <div className={`mb-6 flex items-center ${collapsed ? "flex-col gap-3" : "justify-between"}`}>
        <Link href="/" onClick={onNavigate} className="flex items-center gap-3 text-lg font-extrabold tracking-tight" aria-label="CogniDesk AI home">
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-white/15">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 17.5 12 4l7 13.5M8 13h8M7 17.5h10" stroke="white" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </span>
          {!collapsed && "CogniDesk AI"}
        </Link>
        {onToggle && (
          <button
            type="button"
            onClick={onToggle}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!collapsed}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="rounded-lg p-1.5 text-emerald-100/80 transition hover:bg-white/10"
          >
            {collapsed ? <PanelLeftOpen size={18} aria-hidden="true" /> : <PanelLeftClose size={18} aria-hidden="true" />}
          </button>
        )}
      </div>
      <div className="flex-1 space-y-5 overflow-y-auto">
        {NAV_GROUPS.map((group) => (
          <section key={group.label} aria-label={group.label}>
            {!collapsed && (
              <h2 className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-emerald-100/55">{group.label}</h2>
            )}
            <ul className="space-y-1">
              {group.items.map((item) => {
                const active = isActive(pathname, item.href);
                const Icon = ICONS[item.href] ?? LayoutDashboard;
                return (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      onClick={onNavigate}
                      aria-current={active ? "page" : undefined}
                      aria-label={collapsed ? item.label : undefined}
                      title={collapsed ? item.label : undefined}
                      className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition duration-200 ${
                        collapsed ? "justify-center" : ""
                      } ${active ? "bg-white text-brand-700 shadow-soft" : "text-emerald-100/90 hover:bg-white/10"}`}
                    >
                      <Icon size={17} aria-hidden="true" className="shrink-0" />
                      {!collapsed && item.label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </section>
        ))}
      </div>
      {!collapsed && (
        <p className="mt-4 px-2 text-[11px] leading-relaxed text-emerald-100/60">
          Human-controlled decisions. Every action is recorded.
        </p>
      )}
    </>
  );
}

const FRAME = "flex-col bg-gradient-to-b from-brand-900 to-[#0e5a45] p-4 text-emerald-50";

/** The fixed desktop sidebar (md and up). */
export function Sidebar({ collapsed, onToggle }: { collapsed: boolean; onToggle: () => void }) {
  return (
    <nav
      aria-label="Main"
      className={`sticky top-0 hidden h-screen shrink-0 transition-[width] duration-200 md:flex ${FRAME} ${collapsed ? "w-[4.5rem]" : "w-60"}`}
    >
      <SidebarContent collapsed={collapsed} onToggle={onToggle} />
    </nav>
  );
}

/** The same list in a drawer for narrow screens. Closes on a link, the backdrop or Escape. */
export function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 md:hidden" onKeyDown={(e) => e.key === "Escape" && onClose()}>
      <button type="button" aria-label="Close menu" className="absolute inset-0 bg-black/40" onClick={onClose} />
      <nav aria-label="Main" className={`relative flex h-full w-64 max-w-[80vw] ${FRAME}`}>
        <SidebarContent onNavigate={onClose} />
      </nav>
    </div>
  );
}
