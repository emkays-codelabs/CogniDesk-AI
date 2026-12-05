"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DataState } from "@/components/ui/DataState";
import { EmptyState } from "@/components/ui/EmptyState";
import { IngestionStatus } from "@/components/ui/IngestionStatus";
import { api } from "@/lib/api";
import { canAct, useAuth } from "@/lib/auth";
import { formatDate } from "@/lib/format";
import { usePolling } from "@/lib/hooks";

export default function JobsPage() {
  const { user } = useAuth();
  const [status, setStatus] = useState("");
  const [error, setError] = useState<string | null>(null);
  const jobs = usePolling(() => api.ingestionJobs({ status, page: 1, page_size: 50 }), [status], {
    intervalMs: 3000,
  });
  const items = jobs.data?.items ?? [];

  async function retry(id: string) {
    setError(null);
    try {
      await api.retryJob(id);
      await jobs.refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Retry failed.");
    }
  }

  return (
    <Card title="Ingestion jobs">
      <select
        aria-label="Filter by job status"
        className="mb-3 rounded border border-slate-300 px-3 py-2 text-sm"
        value={status}
        onChange={(e) => setStatus(e.target.value)}
      >
        {["", "queued", "running", "done", "failed"].map((s) => (
          <option key={s} value={s}>
            {s || "All jobs"}
          </option>
        ))}
      </select>
      {error ? <p role="alert" className="mb-2 text-sm text-red-700">{error}</p> : null}
      <DataState loading={jobs.loading} error={jobs.error} hasData={!!jobs.data}>
        {items.length === 0 ? (
          <EmptyState title="No jobs" />
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase text-slate-500">
              <tr><th className="py-2">Document</th><th>Status</th><th>Stage</th><th>Attempts</th><th>Started</th><th>Finished</th><th /></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((j) => (
                <tr key={j.id}>
                  <td className="py-2">
                    <Link className="font-medium hover:underline" href={`/knowledge/documents/${j.document_id}`}>
                      {j.document_title || j.document_id}
                    </Link>
                    {j.error ? <div className="text-xs text-red-700">{j.error}</div> : null}
                  </td>
                  <td><IngestionStatus status={j.status} /></td>
                  <td>{j.stage}</td>
                  <td>{j.attempts}</td>
                  <td className="text-xs">{formatDate(j.started_at)}</td>
                  <td className="text-xs">{formatDate(j.finished_at)}</td>
                  <td className="text-right">
                    {j.status === "failed" ? (
                      <Button variant="secondary" disabled={!canAct(user)} onClick={() => retry(j.id)}>
                        Retry
                      </Button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </DataState>
    </Card>
  );
}
