"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { SignInOptions } from "@/lib/types";

const DEMO_USERS = [
  { email: "sam.agent@cognidesk.demo", label: "Sam (agent)", note: "runs, approves, replies" },
  { email: "admin@cognidesk.demo", label: "Admin", note: "everything, plus delete and erase" },
  { email: "vic.viewer@cognidesk.demo", label: "Vic (viewer)", note: "read only" },
];

function LoginForm() {
  const { login, loginWithPassword } = useAuth();
  const router = useRouter();
  const expired = useSearchParams().get("reason") === "expired";
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const [options, setOptions] = useState<SignInOptions | null>(null);

  useEffect(() => {
    api
      .signInOptions()
      .then(setOptions)
      .catch(() => setError("The server cannot be reached."));
  }, []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email"));
    void signIn(email, String(form.get("password")));
  }

  async function signIn(email: string, password?: string) {
    setBusy(email);
    setError(null);
    try {
      if (password === undefined) await login(email);
      else await loginWithPassword(email, password);
      router.replace("/dashboard");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Sign-in failed.");
      setBusy(null);
    }
  }

  return (
    <Card title="Sign in to CogniDesk AI" className="w-full max-w-sm">
      {expired ? (
        <p role="status" className="mb-3 rounded bg-amber-50 p-2 text-sm text-amber-900">
          Your session expired. Please sign in again.
        </p>
      ) : null}
      {options?.password_login ? (
        <form onSubmit={submit} className="mb-4 space-y-2">
          <label className="block text-sm">
            Email
            <input name="email" type="email" required autoComplete="username" className="mt-1 w-full rounded border border-slate-300 p-2" />
          </label>
          <label className="block text-sm">
            Password
            <input name="password" type="password" required autoComplete="current-password" className="mt-1 w-full rounded border border-slate-300 p-2" />
          </label>
          <Button type="submit" className="w-full" disabled={busy !== null}>
            Sign in
          </Button>
        </form>
      ) : null}
      {options && !options.demo_login && !options.password_login ? (
        <p className="text-sm text-slate-600">Sign-in is not set up on this server.</p>
      ) : null}
      {options?.demo_login ? <p className="mb-3 text-sm text-slate-600">Choose a demo user.</p> : null}
      <ul className="space-y-2">
        {(options?.demo_login ? DEMO_USERS : []).map((u) => (
          <li key={u.email}>
            <Button
              variant="secondary"
              className="w-full text-left"
              disabled={busy !== null}
              onClick={() => signIn(u.email)}
            >
              <span className="font-medium">{u.label}</span>
              <span className="block text-xs text-slate-500">{u.note}</span>
            </Button>
          </li>
        ))}
      </ul>
      {error ? (
        <p role="alert" className="mt-3 text-sm text-red-700">
          {error}
        </p>
      ) : null}
    </Card>
  );
}

export default function LoginPage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 bg-gradient-to-br from-brand-50 via-white to-sand-100 p-6">
      <div className="flex items-center gap-3 text-2xl font-extrabold tracking-tight text-brand-900">
        <span className="grid h-11 w-11 place-items-center rounded-xl bg-gradient-to-br from-brand-500 to-teal-500 shadow-soft">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M5 17.5 12 4l7 13.5M8 13h8M7 17.5h10" stroke="white" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </span>
        CogniDesk AI
      </div>
      <p className="-mt-4 text-xs text-slate-500">A product by Saffronyx.in</p>
      <Suspense fallback={null}>
        <LoginForm />
      </Suspense>
      <Link href="/" className="text-sm font-medium text-brand-700 hover:underline">
        ← Back to home
      </Link>
    </main>
  );
}
