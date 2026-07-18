"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { requestJson } from "@/lib/api";
import { IntegrationConfig, IntegrationJob } from "@/lib/types";
import { useDemoSession } from "@/hooks/use-demo-session";

export function useIntegrationConfigs() {
  const { session } = useDemoSession();
  return useQuery({
    queryKey: ["integration-configs", session?.user_id, session?.tenant_id],
    queryFn: () => requestJson<IntegrationConfig[]>("/api/integration-configs", { session }),
    enabled: Boolean(session),
  });
}

export function useIntegrationJobs() {
  const { session } = useDemoSession();
  return useQuery({
    queryKey: ["integration-jobs", session?.user_id, session?.tenant_id],
    queryFn: () => requestJson<IntegrationJob[]>("/api/integration-jobs", { session }),
    enabled: Boolean(session),
  });
}

export function useQueueIntegrationJob() {
  const { session } = useDemoSession();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { integration_config_id: string; job_type: string; payload: Record<string, unknown> }) =>
      requestJson<IntegrationJob>("/api/integration-jobs", { method: "POST", session, body: payload }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["integration-jobs"] });
    },
  });
}

export function useRetryIntegrationJob() {
  const { session } = useDemoSession();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (jobId: string) => requestJson<IntegrationJob>(`/api/integration-jobs/${jobId}/retry`, { method: "POST", session }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["integration-jobs"] });
    },
  });
}

export function useProcessIntegrationJobs() {
  const { session } = useDemoSession();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (limit: number) =>
      requestJson<{ processed: Array<{ job_id: string; status: string }>; count: number }>("/api/integration-jobs/process", {
        method: "POST",
        session,
        body: { limit },
      }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["integration-jobs"] });
    },
  });
}
