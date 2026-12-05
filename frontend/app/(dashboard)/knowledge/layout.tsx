"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

const TABS = [
  { href: "/knowledge", label: "Overview", exact: true },
  { href: "/knowledge/documents", label: "Documents" },
  { href: "/knowledge/jobs", label: "Ingestion jobs" },
  { href: "/knowledge/playground", label: "Retrieval playground" },
  { href: "/knowledge/config", label: "RAG configuration" },
];

export default function KnowledgeLayout({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Knowledge Hub</h1>
      <nav aria-label="Knowledge Hub sections" className="flex flex-wrap gap-1 border-b border-sand-200">
        {TABS.map((t) => {
          const active = t.exact ? pathname === t.href : pathname.startsWith(t.href);
          return (
            <Link
              key={t.href}
              href={t.href}
              aria-current={active ? "page" : undefined}
              className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium ${
                active ? "border-brand-500 text-brand-900" : "border-transparent text-slate-600 hover:text-brand-900"
              }`}
            >
              {t.label}
            </Link>
          );
        })}
      </nav>
      {children}
    </div>
  );
}
