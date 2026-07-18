"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { requestJson } from "@/lib/api";
import { ReviewCycle, ReviewSubmissionResult } from "@/lib/types";
import { useDemoSession } from "@/hooks/use-demo-session";

export function useReviewCycles() {
  const { session } = useDemoSession();
  return useQuery({
    queryKey: ["review-cycles", session?.user_id, session?.tenant_id],
    queryFn: () => requestJson<ReviewCycle[]>("/api/review-cycles", { session }),
    enabled: Boolean(session),
  });
}

export function useSubmitSelfReview() {
  const { session } = useDemoSession();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ cycleId, payload }: { cycleId: string; payload: { assignment_id: string; responses: Record<string, unknown> } }) =>
      requestJson<ReviewSubmissionResult>(`/api/review-cycles/${cycleId}/submit-self-review`, {
        method: "POST",
        session,
        body: payload,
      }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["review-cycles"] });
    },
  });
}
