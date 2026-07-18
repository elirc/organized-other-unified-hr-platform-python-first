import { ApiEnvelope, ApiErrorBody, DemoSessionOption } from "@/lib/types";

export class ApiError extends Error {
  details?: unknown;

  constructor(message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.details = details;
  }
}

export function getApiBaseUrl(): string {
  return process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "http://localhost:8000";
}

type RequestOptions = {
  method?: string;
  session?: { user_id: string; tenant_id: string } | null;
  body?: unknown;
};

async function parseResponse<T>(response: Response): Promise<T> {
  const payload = (await response.json()) as ApiEnvelope<T> | { error: ApiErrorBody };
  if (!response.ok) {
    const error = "error" in payload ? payload.error : undefined;
    throw new ApiError(error?.message ?? `Request failed with status ${response.status}`, error?.details);
  }
  if (!payload || !("data" in payload)) {
    throw new ApiError("Unexpected API response shape");
  }
  return payload.data;
}

export async function requestJson<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const url = new URL(path, getApiBaseUrl());
  const response = await fetch(url, {
    method: options.method ?? "GET",
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(options.session
        ? {
            "x-demo-user-id": options.session.user_id,
            "x-demo-tenant-id": options.session.tenant_id,
          }
        : {}),
    },
    body: options.body ? JSON.stringify(options.body) : undefined,
    cache: "no-store",
  });
  return parseResponse<T>(response);
}

export async function fetchDemoSessionOptions(): Promise<DemoSessionOption[]> {
  return requestJson<DemoSessionOption[]>("/api/demo/session-options");
}
