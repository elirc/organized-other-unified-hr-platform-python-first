"use client";

import { useMemo, useState } from "react";

import {
  useIntegrationConfigs,
  useIntegrationJobs,
  useProcessIntegrationJobs,
  useQueueIntegrationJob,
  useRetryIntegrationJob,
} from "@/hooks/use-integrations";
import { formatDateTime, safeJsonParse } from "@/lib/format";
import { Badge, Button, Card, EmptyState, Field, InlineError, SectionTitle, Select, TextArea, TextInput } from "@/components/ui";

const defaultPayload = JSON.stringify({ employee_ids: ["00000000-0000-0000-0000-000000000403"] }, null, 2);

export function IntegrationsPanel() {
  const configsQuery = useIntegrationConfigs();
  const jobsQuery = useIntegrationJobs();
  const queueJob = useQueueIntegrationJob();
  const retryJob = useRetryIntegrationJob();
  const processJobs = useProcessIntegrationJobs();
  const configs = configsQuery.data ?? [];
  const jobs = jobsQuery.data ?? [];
  const [configId, setConfigId] = useState("");
  const [jobType, setJobType] = useState("export_compensation");
  const [payload, setPayload] = useState(defaultPayload);
  const [limit, setLimit] = useState("10");
  const [formError, setFormError] = useState<string | null>(null);

  const config = useMemo(() => configs.find((item) => item.id === configId) ?? configs[0] ?? null, [configId, configs]);

  async function queue() {
    const parsed = safeJsonParse(payload);
    if (!parsed.ok) {
      setFormError(parsed.error);
      return;
    }
    setFormError(null);
    await queueJob.mutateAsync({
      integration_config_id: config?.id ?? configId,
      job_type: jobType,
      payload: parsed.data,
    });
  }

  async function process() {
    setFormError(null);
    await processJobs.mutateAsync(Number(limit));
  }

  return (
    <Card className="space-y-5 p-5">
      <SectionTitle
        eyebrow="Operations"
        title="Integration configs, jobs, retry, and processing"
        description="Support and operator workflows stay explicit here: queue a job, retry a failed one, or process queued work through the backend worker seam."
      />

      {configsQuery.isError ? <InlineError message={configsQuery.error instanceof Error ? configsQuery.error.message : "Failed to load integration configs"} /> : null}
      {jobsQuery.isError ? <InlineError message={jobsQuery.error instanceof Error ? jobsQuery.error.message : "Failed to load integration jobs"} /> : null}

      <div className="grid gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="space-y-3">
          {configs.length ? (
            configs.map((item) => {
              const selected = item.id === config?.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setConfigId(item.id)}
                  className={`w-full rounded-2xl border px-4 py-3 text-left transition ${
                    selected ? "border-accent bg-accentSoft" : "border-line bg-white hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold text-ink">{item.name}</p>
                      <p className="text-sm text-muted">
                        {item.integration_type} · {item.direction}
                      </p>
                    </div>
                    <Badge tone={item.is_enabled ? "accent" : "neutral"}>{item.is_enabled ? "Enabled" : "Disabled"}</Badge>
                  </div>
                  <p className="mt-2 text-xs text-muted">Config ID: {item.id}</p>
                </button>
              );
            })
          ) : (
            <EmptyState title="No integration configs returned" description="Check the active tenant and confirm the seeded integration data exists." />
          )}

          <form
            className="space-y-4 rounded-2xl border border-line bg-white p-4"
            onSubmit={async (event) => {
              event.preventDefault();
              await process();
            }}
          >
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-ink">Process jobs</p>
              <Button type="submit" variant="secondary" disabled={processJobs.isPending}>
                {processJobs.isPending ? "Processing..." : "Run processor"}
              </Button>
            </div>
            <Field label="Limit" help="The backend caps this at 50. Keep it small for the demo.">
              <TextInput type="number" min={1} max={50} value={limit} onChange={(e) => setLimit(e.target.value)} />
            </Field>
          </form>
        </div>

        <div className="space-y-4">
          <form
            className="space-y-4 rounded-2xl border border-line bg-white p-4"
            onSubmit={async (event) => {
              event.preventDefault();
              await queue();
            }}
          >
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-ink">Queue job</p>
              <Button type="submit" disabled={queueJob.isPending}>
                {queueJob.isPending ? "Queueing..." : "Queue"}
              </Button>
            </div>
            <Field label="Integration config">
              <Select value={config?.id ?? configId} onChange={(e) => setConfigId(e.target.value)}>
                <option value="">Select a config</option>
                {configs.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.name}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Job type">
              <TextInput value={jobType} onChange={(e) => setJobType(e.target.value)} />
            </Field>
            <Field label="Payload JSON">
              <TextArea rows={8} value={payload} onChange={(e) => setPayload(e.target.value)} />
            </Field>
          </form>

          {formError ? <InlineError message={formError} /> : null}
          {queueJob.error ? <InlineError message={queueJob.error instanceof Error ? queueJob.error.message : "Queueing failed"} /> : null}
          {processJobs.error ? <InlineError message={processJobs.error instanceof Error ? processJobs.error.message : "Processing failed"} /> : null}

          <div className="space-y-3">
            {jobs.length ? (
              jobs.map((job) => (
                <div key={job.id} className="rounded-2xl border border-line bg-slate-50 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold text-ink">{job.job_type}</p>
                      <p className="text-sm text-muted">Created {formatDateTime(job.created_at)}</p>
                    </div>
                    <Badge
                      tone={job.status === "SUCCEEDED" ? "accent" : job.status === "FAILED" || job.status === "RETRY_REQUIRED" ? "danger" : "neutral"}
                    >
                      {job.status}
                    </Badge>
                  </div>
                  <dl className="mt-4 grid gap-2 text-xs text-muted sm:grid-cols-2">
                    <div>
                      <dt className="font-medium text-ink">Job ID</dt>
                      <dd className="break-all">{job.id}</dd>
                    </div>
                    <div>
                      <dt className="font-medium text-ink">Attempts</dt>
                      <dd>{job.attempts}</dd>
                    </div>
                    <div>
                      <dt className="font-medium text-ink">Last run</dt>
                      <dd>{formatDateTime(job.last_run_at)}</dd>
                    </div>
                    <div>
                      <dt className="font-medium text-ink">Errors</dt>
                      <dd>{job.error_message ?? "None"}</dd>
                    </div>
                  </dl>
                  <div className="mt-4 flex flex-wrap gap-2">
                    <Button
                      type="button"
                      variant="ghost"
                      disabled={!(job.status === "FAILED" || job.status === "RETRY_REQUIRED") || retryJob.isPending}
                      onClick={async () => retryJob.mutateAsync(job.id)}
                    >
                      Retry
                    </Button>
                  </div>
                  {job.logs.length ? (
                    <div className="mt-4 space-y-2">
                      <p className="text-xs font-semibold uppercase tracking-[0.2em] text-muted">Logs</p>
                      {job.logs.map((log) => (
                        <div key={log.id} className="rounded-xl bg-white px-3 py-2 text-xs text-muted">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-ink">{log.level}</span>
                            <span>{formatDateTime(log.created_at)}</span>
                          </div>
                          <p className="mt-1">{log.message}</p>
                        </div>
                      ))}
                    </div>
                  ) : null}
                </div>
              ))
            ) : (
              <EmptyState title="No integration jobs returned" description="Queue a job or switch to a tenant with seeded ops data." />
            )}
          </div>
        </div>
      </div>
    </Card>
  );
}
