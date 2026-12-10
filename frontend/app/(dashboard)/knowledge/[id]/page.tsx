"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { DataState } from "@/components/ui/DataState";
import { api } from "@/lib/api";
import { humanize } from "@/lib/format";
import { usePolling } from "@/lib/hooks";

/** One built-in article: where "View source article" on a ticket leads. */
export default function ArticlePage() {
  const { id } = useParams<{ id: string }>();
  const { data, error, loading } = usePolling(() => api.article(id), [id]);
  return (
    <div className="space-y-4">
      <Link href="/knowledge" className="text-sm text-brand-700 hover:underline">
        ← Knowledge
      </Link>
      <DataState loading={loading} error={error} hasData={!!data}>
        {data ? (
          <Card title={data.title}>
            <p className="mb-3 text-xs text-slate-500">{humanize(data.category)}</p>
            <div className="whitespace-pre-wrap text-sm text-slate-700">{data.content}</div>
          </Card>
        ) : null}
      </DataState>
    </div>
  );
}
