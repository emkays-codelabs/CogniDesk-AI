"use client";

import { DataState } from "@/components/ui/DataState";
import { Card } from "@/components/ui/Card";
import { api } from "@/lib/api";
import { usePolling } from "@/lib/hooks";

function verdict(row: { prohibited: boolean; requires_approval: boolean }): string {
  if (row.prohibited) return "Never runs";
  return row.requires_approval ? "Needs a person's approval" : "Runs on its own";
}

export default function PoliciesPage() {
  const { data, error, loading } = usePolling(() => api.policies(), []);
  return (
    <div>
      <h1 className="mb-1 text-2xl font-semibold">Tools and policies</h1>
      <p className="mb-4 text-sm text-slate-600">
        Every action the platform can take, how risky it is, and what has to happen before it runs. The
        rules are set in code, not by the model.
      </p>
      <DataState loading={loading} error={error} hasData={!!data}>
        {data ? (
          <div className="space-y-6">
            <Card title="Tools">
              <table className="w-full text-left text-sm">
                <thead className="text-slate-500">
                  <tr>
                    <th className="py-2 pr-4 font-medium">Tool</th>
                    <th className="py-2 pr-4 font-medium">Risk</th>
                    <th className="py-2 pr-4 font-medium">Before it runs</th>
                    <th className="py-2 font-medium">What it does</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.tools.map((t) => (
                    <tr key={t.name}>
                      <td className="py-2 pr-4 font-mono text-xs">{t.name}</td>
                      <td className="py-2 pr-4">{t.risk}</td>
                      <td className="py-2 pr-4">{verdict(t)}</td>
                      <td className="py-2 text-slate-600">{t.description}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
            <Card title="Limits">
              <ul className="text-sm">
                <li className="flex justify-between py-0.5">
                  <span>Refunds need approval</span>
                  <span>{data.limits.refunds_require_approval ? "Yes" : "No"}</span>
                </li>
                <li className="flex justify-between py-0.5">
                  <span>Largest refund without approval (INR)</span>
                  <span>{data.limits.max_refund_without_approval}</span>
                </li>
                <li className="flex justify-between py-0.5">
                  <span>An undecided approval expires after (minutes)</span>
                  <span>{data.limits.approval_timeout_minutes}</span>
                </li>
                <li className="flex justify-between py-0.5">
                  <span>A tool call times out after (seconds)</span>
                  <span>{data.limits.tool_timeout_seconds}</span>
                </li>
              </ul>
            </Card>
          </div>
        ) : null}
      </DataState>
    </div>
  );
}
