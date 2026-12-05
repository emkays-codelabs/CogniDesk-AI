"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { api } from "@/lib/api";
import type { Evidence, SearchMode } from "@/lib/types";

export default function PlaygroundPage() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const [topK, setTopK] = useState(5);
  const [hits, setHits] = useState<Evidence[] | null>(null);
  const [took, setTook] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function search() {
    setError(null);
    setBusy(true);
    try {
      const response = await api.searchKnowledge(query, mode, topK);
      setHits(response.results);
      setTook(response.took_ms);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Search failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Retrieval playground">
      <form
        className="flex flex-wrap gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          void search();
        }}
      >
        <input
          aria-label="Search query"
          className="min-w-64 flex-1 rounded border border-slate-300 px-3 py-2 text-sm"
          placeholder="For example: locked out after MFA attempts"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <select aria-label="Search mode" className="rounded border border-slate-300 px-3 py-2 text-sm" value={mode} onChange={(e) => setMode(e.target.value as SearchMode)}>
          <option value="hybrid">Hybrid</option>
          <option value="semantic">Semantic</option>
          <option value="keyword">Keyword</option>
        </select>
        <select aria-label="Results" className="rounded border border-slate-300 px-3 py-2 text-sm" value={topK} onChange={(e) => setTopK(Number(e.target.value))}>
          {[3, 5, 10].map((n) => (
            <option key={n} value={n}>
              Top {n}
            </option>
          ))}
        </select>
        <Button type="submit" disabled={!query.trim() || busy}>
          {busy ? "Searching…" : "Search"}
        </Button>
      </form>
      {error ? <p role="alert" className="mt-2 text-sm text-red-700">{error}</p> : null}
      {hits ? (
        hits.length === 0 ? (
          <div className="mt-4">
            <EmptyState title="No relevant evidence" description="Nothing in the knowledge base matched closely enough." />
          </div>
        ) : (
          <>
            <p className="mt-3 text-xs text-slate-500">{hits.length} results in {took} ms</p>
            <ol className="mt-2 space-y-3 text-sm">
              {hits.map((h) => (
                <li key={h.id} className="rounded border border-slate-100 p-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium">{h.title}</span>
                    {h.strength ? (
                      <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${h.strength === "strong" ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"}`}>
                        {h.strength}
                      </span>
                    ) : null}
                    <span className="text-xs text-slate-500">score {h.score.toFixed(2)}</span>
                  </div>
                  <div className="mt-1 text-slate-700">{h.snippet}</div>
                  <div className="mt-1 text-xs text-slate-500">
                    {h.source}
                    {h.url?.startsWith("/knowledge/documents/") ? (
                      <>
                        {" · "}
                        <Link className="text-brand-700 hover:underline" href={h.url}>
                          open document
                        </Link>
                      </>
                    ) : null}
                  </div>
                </li>
              ))}
            </ol>
          </>
        )
      ) : null}
    </Card>
  );
}
