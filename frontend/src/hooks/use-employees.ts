"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { requestJson } from "@/lib/api";
import { Employee, EmployeeCreateInput } from "@/lib/types";
import { useDemoSession } from "@/hooks/use-demo-session";

export function useEmployees() {
  const { session } = useDemoSession();
  return useQuery({
    queryKey: ["employees", session?.user_id, session?.tenant_id],
    queryFn: () => requestJson<Employee[]>("/api/employees", { session }),
    enabled: Boolean(session),
  });
}

export function useCreateEmployee() {
  const { session } = useDemoSession();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: EmployeeCreateInput) => requestJson<Employee>("/api/employees", { method: "POST", session, body: payload }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["employees"] });
    },
  });
}

export function useUpdateEmployee() {
  const { session } = useDemoSession();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ employeeId, payload }: { employeeId: string; payload: Partial<EmployeeCreateInput> }) =>
      requestJson<Employee>(`/api/employees/${employeeId}`, { method: "PATCH", session, body: payload }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["employees"] });
    },
  });
}
