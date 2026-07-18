"use client";

import { Card, Select, SectionTitle } from "@/components/ui";
import { useDemoSession } from "@/hooks/use-demo-session";

export function DemoSessionSelector() {
  const { options, session, isLoading, isError, errorMessage, setSession } = useDemoSession();

  if (isLoading) {
    return <Card className="px-5 py-4 text-sm text-muted">Loading demo sessions...</Card>;
  }

  if (isError) {
    return <Card className="px-5 py-4 text-sm text-red-700">Demo sessions failed to load: {errorMessage ?? "Unknown error"}</Card>;
  }

  return (
    <Card className="space-y-4 p-5">
      <SectionTitle
        eyebrow="Demo session"
        title="Switch actor and tenant"
        description="This selector drives the `x-demo-user-id` and `x-demo-tenant-id` headers on every REST call."
      />
      <div className="grid gap-3 lg:grid-cols-[280px_1fr]">
        <Select
          value={session ? `${session.user_id}::${session.tenant_id}` : ""}
          onChange={(event) => {
            const selected = options.find((option) => `${option.user_id}::${option.tenant_id}` === event.target.value);
            if (selected) setSession(selected);
          }}
        >
          {options.map((option) => (
            <option key={`${option.user_id}::${option.tenant_id}`} value={`${option.user_id}::${option.tenant_id}`}>
              {option.label}
            </option>
          ))}
        </Select>
        <div className="rounded-xl bg-slate-50 px-4 py-3 text-sm text-muted">
          <p className="font-semibold text-ink">{session?.label ?? "No session selected"}</p>
          <p className="mt-1 leading-6">{session?.description}</p>
        </div>
      </div>
    </Card>
  );
}
