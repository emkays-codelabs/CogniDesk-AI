"use client";

import Link from "next/link";
import { use, useState } from "react";
import { DataState } from "@/components/ui/DataState";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusPill } from "@/components/ui/StatusPill";
import { api } from "@/lib/api";
import { isAdmin, useAuth } from "@/lib/auth";
import { usePolling } from "@/lib/hooks";

export default function CustomerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { user } = useAuth();
  const [version, setVersion] = useState(0);
  const [erasing, setErasing] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const { data, error, loading } = usePolling(() => api.customer(id), [id, version]);

  async function erase() {
    if (!window.confirm("Erase everything we remember about this customer? This cannot be undone.")) return;
    setErasing(true);
    try {
      const done = await api.eraseCustomerMemory(id);
      setNotice(`Erased ${done.rows} remembered ${done.rows === 1 ? "note" : "notes"}.`);
      setVersion((v) => v + 1);
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Could not erase the memory.");
    } finally {
      setErasing(false);
    }
  }
  return (
    <div>
      <Link href="/customers" className="text-sm text-slate-600 hover:underline">
        ← Customers
      </Link>
      <DataState loading={loading} error={error} hasData={!!data}>
        {data ? (
          <div className="mt-2 space-y-4">
            <h1 className="text-2xl font-semibold">{data.name}</h1>
            <p className="text-sm text-slate-600">
              {data.company} · {data.email} · {data.plan_name} · {data.status}
            </p>
            <div className="grid gap-4 md:grid-cols-2">
              <Card title="Subscription">
                {data.subscription ? (
                  <p className="text-sm">
                    {data.subscription.plan}: {data.subscription.seats} seats, {data.subscription.status}, storage{" "}
                    {data.subscription.storage_used_gb}/{data.subscription.storage_quota_gb} GB
                  </p>
                ) : (
                  <p className="text-sm text-slate-500">No subscription.</p>
                )}
              </Card>
              <Card title="Workspace">
                {data.workspace ? (
                  <p className="text-sm">
                    {data.workspace.name}: {data.workspace.member_count} members,{" "}
                    {data.workspace.sso_enabled ? "SSO on" : "SSO off"}
                  </p>
                ) : (
                  <p className="text-sm text-slate-500">No workspace.</p>
                )}
              </Card>
            </div>
            <Card title="Tickets">
              <ul className="divide-y divide-slate-100 text-sm">
                {data.tickets.map((t) => (
                  <li key={t.id} className="flex justify-between py-2">
                    <Link className="hover:underline" href={`/tickets/${t.id}`}>
                      {t.ticket_number} · {t.subject}
                    </Link>
                    <StatusPill status={t.status} />
                  </li>
                ))}
              </ul>
            </Card>
            <Card title="What we remember">
              {data.memory.length === 0 ? (
                <p className="text-sm text-slate-500">Nothing yet.</p>
              ) : (
                <ul className="list-disc pl-5 text-sm">
                  {data.memory.map((m) => (
                    <li key={m.id}>{m.content}</li>
                  ))}
                </ul>
              )}
              <div className="mt-3 flex items-center gap-3">
                <Button
                  variant="secondary"
                  disabled={!isAdmin(user) || erasing}
                  title={isAdmin(user) ? undefined : "Only an admin can erase a customer's memory"}
                  onClick={() => void erase()}
                >
                  {erasing ? "Erasing…" : "Erase memory"}
                </Button>
                {notice ? <span className="text-sm text-slate-600">{notice}</span> : null}
              </div>
            </Card>
          </div>
        ) : null}
      </DataState>
    </div>
  );
}
