"use client";

import { DataState } from "@/components/ui/DataState";
import { Card } from "@/components/ui/Card";
import { KPIStatCards } from "@/components/ui/KPIStatCards";
import { api } from "@/lib/api";
import { humanize } from "@/lib/format";
import { usePolling } from "@/lib/hooks";

function Rows({ data }: { data: Record<string, number> }) {
  const entries = Object.entries(data);
  if (entries.length === 0) return <p className="text-sm text-slate-500">Nothing yet.</p>;
  return (
    <ul className="text-sm">
      {entries.map(([k, v]) => (
        <li key={k} className="flex justify-between py-0.5">
          <span>{humanize(k)}</span>
          <span>{v}</span>
        </li>
      ))}
    </ul>
  );
}

export default function AnalyticsPage() {
  const { data, error, loading } = usePolling(() => api.analytics(), [], { intervalMs: 15000 });
  return (
    <div>
      <h1 className="mb-1 text-2xl font-semibold">Analytics</h1>
      <p className="mb-4 text-sm text-slate-600">
        Counted from the platform&apos;s own records, over the most recent 500 workflow runs.
      </p>
      <DataState loading={loading} error={error} hasData={!!data}>
        {data ? (
          <div className="space-y-6">
            <KPIStatCards
              items={[
                { label: "Tickets", value: data.tickets.total },
                { label: "Workflow runs", value: data.workflow.runs },
                { label: "Average run (seconds)", value: data.workflow.avg_duration_seconds },
                { label: "Refund requests", value: data.approvals.refund_requests },
              ]}
            />
            <div className="grid gap-4 md:grid-cols-2">
              <Card title="Tickets by status">
                <Rows data={data.tickets.by_status} />
              </Card>
              <Card title="Tickets by channel">
                <Rows data={data.tickets.by_channel} />
              </Card>
              <Card title="Workflow runs by outcome">
                <Rows data={data.workflow.by_status} />
              </Card>
              <Card title="Approvals by decision">
                <Rows data={data.approvals.by_status} />
              </Card>
              <Card title="Escalations by team">
                <Rows data={data.escalations.by_team} />
              </Card>
              <Card title="Model usage">
                <p className="text-sm">
                  {data.workflow.cost.total_tokens.toLocaleString()} tokens. Cost counted for{" "}
                  {data.workflow.cost.runs_with_verified_price} runs: ${data.workflow.cost.usd.toFixed(4)}.
                </p>
                {data.workflow.cost.runs_without_verified_price > 0 ? (
                  <p className="mt-1 text-sm text-slate-500">
                    {data.workflow.cost.runs_without_verified_price} runs used a model with no verified price,
                    so their cost is not included.
                  </p>
                ) : null}
              </Card>
            </div>
          </div>
        ) : null}
      </DataState>
    </div>
  );
}
