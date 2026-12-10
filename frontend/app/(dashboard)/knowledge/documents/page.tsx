"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DataState } from "@/components/ui/DataState";
import { EmptyState } from "@/components/ui/EmptyState";
import { IngestionStatus, formatBytes } from "@/components/ui/IngestionStatus";
import { api, DuplicateUpload } from "@/lib/api";
import { canAct, isAdmin, useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/format";
import { usePolling } from "@/lib/hooks";

const ACCEPT = ".pdf,.docx,.txt,.md";
const STATUSES = ["", "queued", "extracting", "chunking", "embedding", "indexing", "verifying", "indexed", "failed"];
const ACTIVE = new Set(["queued", "extracting", "chunking", "embedding", "indexing", "verifying"]);

type Upload = { name: string; percent: number; error?: string; note?: string };

export default function DocumentsPage() {
  const { user } = useAuth();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [uploads, setUploads] = useState<Upload[]>([]);
  const [dragging, setDragging] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const config = usePolling(() => api.knowledgeConfig(), []);

  const docs = usePolling(
    () => api.documents({ search, status, page, page_size: 20 }),
    [search, status, page],
    { intervalMs: 3000 },
  );

  function patch(name: string, change: Partial<Upload>) {
    setUploads((list) => list.map((u) => (u.name === name ? { ...u, ...change } : u)));
  }

  async function upload(files: FileList | File[]) {
    for (const file of Array.from(files)) {
      setUploads((list) => [...list.filter((u) => u.name !== file.name), { name: file.name, percent: 0 }]);
      try {
        await api.uploadDocument(file, (percent) => patch(file.name, { percent }));
        patch(file.name, { percent: 100, note: "Uploaded. Processing started." });
      } catch (e) {
        if (e instanceof DuplicateUpload) patch(file.name, { error: `Already uploaded. ${e.detail}` });
        else patch(file.name, { error: e instanceof Error ? e.message : "Upload failed." });
      }
    }
    await docs.refresh();
  }

  async function act(run: () => Promise<unknown>) {
    setActionError(null);
    try {
      await run();
      await docs.refresh();
    } catch (e) {
      setActionError(e instanceof Error ? e.message : "The action failed.");
    }
  }

  const items = docs.data?.items ?? [];
  const pages = docs.data ? Math.max(1, Math.ceil(docs.data.total / docs.data.page_size)) : 1;

  return (
    <div className="space-y-4">
      <Card title="Upload documents">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            if (canAct(user)) void upload(e.dataTransfer.files);
          }}
          className={`rounded-xl border-2 border-dashed p-6 text-center text-sm ${dragging ? "border-brand-500 bg-brand-50" : "border-sand-200"}`}
        >
          <p>Drag files here, or</p>
          <input
            ref={input}
            type="file"
            multiple
            accept={ACCEPT}
            aria-label="Choose documents"
            className="hidden"
            onChange={(e) => {
              if (e.target.files) void upload(e.target.files);
              e.target.value = "";
            }}
          />
          <Button type="button" className="mt-2" disabled={!canAct(user)} onClick={() => input.current?.click()}>
            Choose files
          </Button>
          <p className="mt-2 text-xs text-slate-500">
            PDF, DOCX, TXT or Markdown, up to {config.data?.max_upload_mb ?? 10} MB each. A document is searchable only once it shows &quot;indexed&quot;.
            {canAct(user) ? "" : " Viewers cannot upload."}
          </p>
        </div>
        {uploads.length > 0 ? (
          <ul className="mt-3 space-y-1 text-sm" aria-label="Uploads">
            {uploads.map((u) => (
              <li key={u.name}>
                <span className="font-medium">{u.name}</span>{" "}
                {u.error ? (
                  <span role="alert" className="text-red-700">{u.error}</span>
                ) : u.note ? (
                  <span className="text-emerald-700">{u.note}</span>
                ) : (
                  <progress value={u.percent} max={100} aria-label={`Upload progress for ${u.name}`} />
                )}
              </li>
            ))}
          </ul>
        ) : null}
      </Card>

      <Card title="Documents">
        <div className="mb-3 flex flex-wrap gap-2">
          <input
            aria-label="Search documents"
            className="min-w-48 flex-1 rounded border border-slate-300 px-3 py-2 text-sm"
            placeholder="Search by title or file name"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
          <select
            aria-label="Filter by status"
            className="rounded border border-slate-300 px-3 py-2 text-sm"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {s || "All statuses"}
              </option>
            ))}
          </select>
        </div>
        {actionError ? <p role="alert" className="mb-2 text-sm text-red-700">{actionError}</p> : null}
        <DataState loading={docs.loading} error={docs.error} hasData={!!docs.data}>
          {items.length === 0 ? (
            <EmptyState title="No documents" description="Upload a file above to build your knowledge base." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-2">Title</th>
                    <th>Type</th>
                    <th>Size</th>
                    <th>Status</th>
                    <th>Chunks</th>
                    <th>Version</th>
                    <th>Uploaded</th>
                    <th />
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {items.map((d) => (
                    <tr key={d.id}>
                      <td className="py-2">
                        <Link className="font-medium hover:underline" href={`/knowledge/documents/${d.id}`}>
                          {d.title}
                        </Link>
                        <div className="text-xs text-slate-500">{d.filename}</div>
                        {d.status === "failed" && d.error ? <div className="text-xs text-red-700">{d.error}</div> : null}
                      </td>
                      <td className="uppercase">{d.file_type}</td>
                      <td>{formatBytes(d.size_bytes)}</td>
                      <td>
                        <IngestionStatus status={d.status} />
                      </td>
                      <td>{d.chunk_count}</td>
                      <td>v{d.version}</td>
                      <td className="text-xs">{formatDate(d.created_at)}</td>
                      <td className="space-x-2 whitespace-nowrap text-right">
                        <Button
                          variant="secondary"
                          disabled={!canAct(user) || ACTIVE.has(d.status)}
                          onClick={() => act(() => api.reprocessDocument(d.id))}
                        >
                          Reprocess
                        </Button>
                        <Button
                          variant="secondary"
                          disabled={!isAdmin(user)}
                          title={isAdmin(user) ? undefined : "Only an administrator can delete"}
                          onClick={() => {
                            if (window.confirm(`Delete "${d.title}" and remove it from search? This cannot be undone.`))
                              void act(() => api.deleteDocument(d.id));
                          }}
                        >
                          Delete
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="mt-3 flex items-center justify-between text-sm">
                <span>
                  Page {page} of {pages} · {docs.data?.total} documents
                </span>
                <span className="space-x-2">
                  <Button variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>
                    Previous
                  </Button>
                  <Button variant="secondary" disabled={page >= pages} onClick={() => setPage(page + 1)}>
                    Next
                  </Button>
                </span>
              </div>
            </div>
          )}
        </DataState>
      </Card>
    </div>
  );
}
