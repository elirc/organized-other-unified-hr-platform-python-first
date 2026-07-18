export type ApiErrorBody = {
  message: string;
  details?: unknown;
};

export type ApiEnvelope<T> = {
  data: T;
};

export type DemoSessionOption = {
  label: string;
  user_id: string;
  tenant_id: string;
  description: string;
};

export type Employee = {
  id: string;
  tenant_id: string;
  external_id: string;
  first_name: string;
  last_name: string;
  email: string;
  title: string;
  manager_id: string | null;
  org_unit_id: string | null;
  employment_status: string;
  compensation_amount: string | number | null;
  compensation_currency: string | null;
  start_date: string | null;
  end_date: string | null;
};

export type EmployeeCreateInput = {
  external_id: string;
  first_name: string;
  last_name: string;
  email: string;
  title: string;
  manager_id: string | null;
  org_unit_id: string | null;
  employment_status: string;
  compensation_amount: string | number | null;
  compensation_currency: string | null;
  start_date: string | null;
  end_date: string | null;
};

export type ReviewCycle = {
  id: string;
  tenant_id: string;
  name: string;
  status: string;
  start_date: string | null;
  end_date: string | null;
};

export type ReviewSubmissionResult = {
  assignment_id: string;
  review_response_id: string;
  assignment_status: string;
  submitted_at: string;
};

export type IntegrationConfig = {
  id: string;
  tenant_id: string;
  name: string;
  integration_type: string;
  direction: string;
  is_enabled: boolean;
  base_settings: Record<string, unknown>;
};

export type IntegrationLog = {
  id: string;
  level: string;
  message: string;
  details: Record<string, unknown> | null;
  created_at: string;
};

export type IntegrationJob = {
  id: string;
  tenant_id: string;
  integration_config_id: string;
  status: string;
  job_type: string;
  payload: Record<string, unknown>;
  attempts: number;
  error_message: string | null;
  last_run_at: string | null;
  created_at: string;
  logs: IntegrationLog[];
};
