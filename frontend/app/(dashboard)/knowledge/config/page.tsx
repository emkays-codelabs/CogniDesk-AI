"use client";

import { Card } from "@/components/ui/Card";
import { DataState } from "@/components/ui/DataState";
import { api } from "@/lib/api";
import { usePolling } from "@/lib/hooks";

export default function ConfigPage() {
  const { data: c, error, loading } = usePolling(() => api.knowledgeConfig(), []);
  const rows: [string, string | number][] = c
    ? [
        ["Embedding provider", c.embedding_provider],
        ["Embedding model", c.embedding_model],
        ["Embedding dimensions", c.embedding_dimensions],
        ["Vector store", c.vector_store],
        ["Collection", c.collection],
        ["Chunk window (characters)", c.chunk_window],
        ["Chunk overlap (characters)", c.chunk_overlap],
        ["Maximum upload (MB)", c.max_upload_mb],
        ["Supported formats", c.supported_formats.join(", ")],
        ["Worker mode", c.worker_mode],
        ["Retrieval cache (seconds)", c.cache_ttl_seconds],
      ]
    : [];
  return (
    <Card title="RAG configuration">
      <DataState loading={loading} error={error} hasData={!!c}>
        <dl className="grid grid-cols-1 gap-x-8 gap-y-2 text-sm md:grid-cols-2">
          {rows.map(([k, v]) => (
            <div key={k} className="flex justify-between border-b border-slate-100 py-1">
              <dt className="text-slate-600">{k}</dt>
              <dd className="font-medium">{v}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 text-xs text-slate-500">
          Read-only. These come from the server settings; change them in the environment and restart.
        </p>
      </DataState>
    </Card>
  );
}
