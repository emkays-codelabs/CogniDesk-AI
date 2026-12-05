"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { DataState } from "@/components/ui/DataState";
import { IngestionStatus, formatBytes } from "@/components/ui/IngestionStatus";
import { api } from "@/lib/api";
import { formatDate, humanize } from "@/lib/format";
import { usePolling } from "@/lib/hooks";

export default function DocumentInspectorPage() {
  const { id } = useParams<{ id: string }>();
  const doc = usePolling(() => api.document(id), [id], {
    intervalMs: 3000,
    stopWhen: (d) => d.status === "indexed" || d.status === "failed",
  });
  const chunks = usePolling(() => api.documentChunks(id), [id, doc.data?.status]);
  const d = doc.data;
  return (
    <div className="space-y-4">
      <Link href="/knowledge/documents" className="text-sm text-brand-700 hover:underline">
        ← Documents
      </Link>
      <DataState loading={doc.loading} error={doc.error} hasData={!!d}>
        {d ? (
          <>
            <Card title={d.title}>
              <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm md:grid-cols-3">
                <div><dt className="text-xs text-slate-500">Status</dt><dd><IngestionStatus status={d.status} /></dd></div>
                <div><dt className="text-xs text-slate-500">File</dt><dd>{d.filename}</dd></div>
                <div><dt className="text-xs text-slate-500">Type and size</dt><dd className="uppercase">{d.file_type} · {formatBytes(d.size_bytes)}</dd></div>
                <div><dt className="text-xs text-slate-500">Category</dt><dd>{humanize(d.category) || "-"}</dd></div>
                <div><dt className="text-xs text-slate-500">Version</dt><dd>v{d.version}</dd></div>
                <div><dt className="text-xs text-slate-500">Chunks</dt><dd>{d.chunk_count}</dd></div>
                <div><dt className="text-xs text-slate-500">Uploaded</dt><dd>{formatDate(d.created_at)}</dd></div>
                <div className="col-span-2 md:col-span-2"><dt className="text-xs text-slate-500">Content hash</dt><dd className="break-all font-mono text-xs">{d.content_hash}</dd></div>
              </dl>
              {d.error ? <p role="alert" className="mt-3 text-sm text-red-700">{d.error}</p> : null}
              {d.latest_job ? (
                <p className="mt-3 text-xs text-slate-600">
                  Latest job: {d.latest_job.status} at stage {d.latest_job.stage}, attempt {d.latest_job.attempts}
                </p>
              ) : null}
            </Card>
            <Card title="Extracted text">
              {d.extracted_text ? (
                <pre className="max-h-96 overflow-auto whitespace-pre-wrap text-sm">{d.extracted_text}</pre>
              ) : (
                <p className="text-sm text-slate-600">No text yet.</p>
              )}
            </Card>
          </>
        ) : null}
      </DataState>
      <Card title={`Chunks (${chunks.data?.length ?? 0})`}>
        {chunks.data && chunks.data.length > 0 ? (
          <ol className="space-y-3 text-sm">
            {chunks.data.map((c) => (
              <li key={c.id} className="rounded border border-slate-100 p-3">
                <div className="mb-1 text-xs text-slate-500">
                  #{c.ordinal} · {c.heading || "no heading"}
                </div>
                <div className="whitespace-pre-wrap">{c.text}</div>
              </li>
            ))}
          </ol>
        ) : (
          <p className="text-sm text-slate-600">No chunks yet.</p>
        )}
      </Card>
    </div>
  );
}
