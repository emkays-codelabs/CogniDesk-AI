"use client";

import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { DataState } from "@/components/ui/DataState";
import { EmptyState } from "@/components/ui/EmptyState";
import { IngestionStatus } from "@/components/ui/IngestionStatus";
import { api } from "@/lib/api";
import { formatDate, humanize } from "@/lib/format";
import { usePolling } from "@/lib/hooks";

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-xl border border-sand-200 bg-white p-4">
      <div className="text-2xl font-semibold">{value}</div>
      <div className="text-xs text-slate-600">{label}</div>
    </div>
  );
}

export default function KnowledgeOverviewPage() {
  const overview = usePolling(() => api.knowledgeOverview(), [], { intervalMs: 5000 });
  const articles = usePolling(() => api.articles(), []);
  const o = overview.data;
  return (
    <div className="space-y-4">
      <DataState loading={overview.loading} error={overview.error} hasData={!!o}>
        {o ? (
          <>
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4 lg:grid-cols-6">
              <Stat label="Uploaded documents" value={o.documents.total} />
              <Stat label="Indexed" value={o.documents.indexed} />
              <Stat label="Processing" value={o.documents.processing + o.documents.queued} />
              <Stat label="Failed" value={o.documents.failed} />
              <Stat label="Built-in articles" value={o.built_in_articles} />
              <Stat label="Chunks indexed" value={o.chunks_indexed} />
            </div>
            <Card title="Retrieval">
              <p className="text-sm">
                Vector store <b>{o.retrieval.vector_store}</b> ({o.retrieval.vector_store_ok ? "configured" : "not ready"}) · embeddings{" "}
                <b>{o.retrieval.embedding_provider}</b> / {o.retrieval.embedding_model} ({o.retrieval.embedding_dimensions} dimensions)
              </p>
            </Card>
            <Card title="Recent ingestion jobs">
              {o.recent_jobs.length === 0 ? (
                <EmptyState title="No uploads yet" description="Upload a document on the Documents tab." />
              ) : (
                <ul className="divide-y divide-slate-100 text-sm">
                  {o.recent_jobs.map((j) => (
                    <li key={j.id} className="flex items-center justify-between gap-3 py-2">
                      <Link className="font-medium hover:underline" href={`/knowledge/documents/${j.document_id}`}>
                        {j.document_title || j.document_id}
                      </Link>
                      <span className="flex items-center gap-2">
                        <IngestionStatus status={j.status} />
                        <span className="text-xs text-slate-500">{formatDate(j.created_at)}</span>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </>
        ) : null}
      </DataState>
      <DataState loading={articles.loading} error={articles.error} hasData={!!articles.data}>
        <Card title="Built-in articles">
          <ul className="divide-y divide-slate-100 text-sm">
            {articles.data?.map((a) => (
              <li key={a.id} className="py-2">
                <Link className="font-medium hover:underline" href={`/knowledge/${a.id}`}>{a.title}</Link>{" "}
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs">{humanize(a.category)}</span>
                <div className="text-slate-600">{a.summary}</div>
              </li>
            ))}
          </ul>
        </Card>
      </DataState>
    </div>
  );
}
