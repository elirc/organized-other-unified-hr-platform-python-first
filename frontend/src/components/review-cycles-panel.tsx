"use client";

import { useEffect, useState } from "react";

import { useReviewCycles, useSubmitSelfReview } from "@/hooks/use-review-cycles";
import { DEFAULT_SELF_REVIEW_ASSIGNMENT_ID } from "@/lib/constants";
import { formatDate } from "@/lib/format";
import { Badge, Button, Card, EmptyState, Field, InlineError, SectionTitle, TextArea, TextInput } from "@/components/ui";

const seededResponses = JSON.stringify(
  {
    progress: "Completed the first half of the cycle goals and am blocked only by a deployment dependency.",
    wins: ["Improved test coverage", "Closed a key integration gap"],
  },
  null,
  2,
);

export function ReviewCyclesPanel() {
  const cyclesQuery = useReviewCycles();
  const submitSelfReview = useSubmitSelfReview();
  const cycles = cyclesQuery.data ?? [];
  const [cycleId, setCycleId] = useState<string>("");
  const [assignmentId, setAssignmentId] = useState(DEFAULT_SELF_REVIEW_ASSIGNMENT_ID);
  const [responses, setResponses] = useState(seededResponses);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!cycles.length) return;
    setCycleId((current) => current || cycles[0].id);
  }, [cycles]);

  const selectedCycle = cycles.find((cycle) => cycle.id === cycleId) ?? cycles[0] ?? null;

  async function submit() {
    if (!selectedCycle) return;
    setFormError(null);
    try {
      const payload = JSON.parse(responses) as Record<string, unknown>;
      await submitSelfReview.mutateAsync({ cycleId: selectedCycle.id, payload: { assignment_id: assignmentId, responses: payload } });
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Submission failed");
    }
  }

  return (
    <Card className="space-y-5 p-5">
      <SectionTitle
        eyebrow="Performance"
        title="Review cycles and self review submission"
        description="The UI intentionally stays thin: it lists tenant-scoped cycles and submits self-review payloads as plain JSON."
      />

      {cyclesQuery.isError ? <InlineError message={cyclesQuery.error instanceof Error ? cyclesQuery.error.message : "Failed to load review cycles"} /> : null}

      <div className="grid gap-5 lg:grid-cols-[1.05fr_0.95fr]">
        <div className="space-y-3">
          {cycles.length ? (
            cycles.map((cycle) => {
              const selected = cycle.id === selectedCycle?.id;
              const tone = cycle.status === "SELF_REVIEW" ? "accent" : cycle.status === "CALIBRATION" ? "warning" : "neutral";
              return (
                <button
                  key={cycle.id}
                  type="button"
                  onClick={() => setCycleId(cycle.id)}
                  className={`w-full rounded-2xl border px-4 py-3 text-left transition ${
                    selected ? "border-accent bg-accentSoft" : "border-line bg-white hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold text-ink">{cycle.name}</p>
                      <p className="text-sm text-muted">
                        {formatDate(cycle.start_date)} - {formatDate(cycle.end_date)}
                      </p>
                    </div>
                    <Badge tone={tone as "accent" | "warning" | "neutral"}>{cycle.status}</Badge>
                  </div>
                  <p className="mt-2 text-xs text-muted">Cycle ID: {cycle.id}</p>
                </button>
              );
            })
          ) : (
            <EmptyState title="No cycles returned" description="Try a tenant with seeded review data or confirm the demo headers are set." />
          )}
        </div>

        <div className="space-y-4">
          {selectedCycle ? (
            <div className="rounded-2xl border border-line bg-slate-50 p-4">
              <p className="text-lg font-semibold text-ink">{selectedCycle.name}</p>
              <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-muted">Tenant</dt>
                  <dd className="font-medium text-ink">{selectedCycle.tenant_id}</dd>
                </div>
                <div>
                  <dt className="text-muted">Status</dt>
                  <dd className="font-medium text-ink">{selectedCycle.status}</dd>
                </div>
                <div>
                  <dt className="text-muted">Start date</dt>
                  <dd className="font-medium text-ink">{formatDate(selectedCycle.start_date)}</dd>
                </div>
                <div>
                  <dt className="text-muted">End date</dt>
                  <dd className="font-medium text-ink">{formatDate(selectedCycle.end_date)}</dd>
                </div>
              </dl>
            </div>
          ) : null}

          <form
            className="space-y-4 rounded-2xl border border-line bg-white p-4"
            onSubmit={async (event) => {
              event.preventDefault();
              await submit();
            }}
          >
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-ink">Submit self review</p>
              <Button type="submit" disabled={!selectedCycle || submitSelfReview.isPending}>
                {submitSelfReview.isPending ? "Submitting..." : "Submit"}
              </Button>
            </div>
            <Field label="Assignment ID" help="The backend demo seed includes a stable self-review assignment ID; this field stays visible so the workflow remains explicit.">
              <TextInput value={assignmentId} onChange={(e) => setAssignmentId(e.target.value)} />
            </Field>
            <Field label="Responses JSON" help="Keep the payload explicit. The backend will reject invalid cycle state transitions.">
              <TextArea rows={10} value={responses} onChange={(e) => setResponses(e.target.value)} />
            </Field>
          </form>

          {formError ? <InlineError message={formError} /> : null}
          {submitSelfReview.error ? <InlineError message={submitSelfReview.error instanceof Error ? submitSelfReview.error.message : "Submission failed"} /> : null}
        </div>
      </div>
    </Card>
  );
}
