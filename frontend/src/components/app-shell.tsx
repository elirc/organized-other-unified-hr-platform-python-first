"use client";

import { DemoSessionSelector } from "@/components/demo-session-selector";
import { EmployeesPanel } from "@/components/employees-panel";
import { IntegrationsPanel } from "@/components/integrations-panel";
import { ReviewCyclesPanel } from "@/components/review-cycles-panel";
import { Card } from "@/components/ui";
import { getApiBaseUrl } from "@/lib/api";
import { useDemoSession } from "@/hooks/use-demo-session";

function SessionSummary() {
  const { session } = useDemoSession();
  if (!session) return null;

  return (
    <Card className="px-5 py-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-muted">User</p>
          <p className="mt-1 text-sm font-semibold text-ink">{session.label}</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-muted">User ID</p>
          <p className="mt-1 break-all text-sm font-semibold text-ink">{session.user_id}</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-muted">Tenant ID</p>
          <p className="mt-1 break-all text-sm font-semibold text-ink">{session.tenant_id}</p>
        </div>
      </div>
    </Card>
  );
}

export function AppShell() {
  return (
    <main className="mx-auto min-h-screen max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
      <div className="space-y-6">
        <header className="rounded-3xl border border-line bg-panel p-6 shadow-panel">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl space-y-3">
              <p className="text-xs font-semibold uppercase tracking-[0.28em] text-accent">Unified HR platform demo</p>
              <h1 className="text-3xl font-semibold tracking-tight text-ink sm:text-4xl">
                A thin frontend for employees, review cycles, and integration ops
              </h1>
              <p className="max-w-2xl text-sm leading-6 text-muted">
                This app keeps the UI light and delegates the interesting parts to the backend. Every request goes through the demo session
                headers and the shared REST envelope.
              </p>
            </div>
            <div className="rounded-2xl bg-slate-50 px-4 py-3 text-sm text-muted">
              <p className="font-semibold text-ink">Backend base URL</p>
              <p className="mt-1 break-all">{getApiBaseUrl()}</p>
            </div>
          </div>
        </header>

        <DemoSessionSelector />
        <SessionSummary />

        <div className="space-y-6">
          <EmployeesPanel />
          <ReviewCyclesPanel />
          <IntegrationsPanel />
        </div>
      </div>
    </main>
  );
}
