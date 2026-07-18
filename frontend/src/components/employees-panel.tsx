"use client";

import { useEffect, useMemo, useState } from "react";

import { useCreateEmployee, useEmployees, useUpdateEmployee } from "@/hooks/use-employees";
import { Employee, EmployeeCreateInput } from "@/lib/types";
import { Badge, Button, Card, EmptyState, Field, InlineError, SectionTitle, Select, TextInput } from "@/components/ui";
import { formatCurrency, formatDate } from "@/lib/format";

const emptyEmployee: EmployeeCreateInput = {
  external_id: "",
  first_name: "",
  last_name: "",
  email: "",
  title: "",
  manager_id: null,
  org_unit_id: null,
  employment_status: "ACTIVE",
  compensation_amount: "",
  compensation_currency: "USD",
  start_date: null,
  end_date: null,
};

function toDraft(employee: Employee): EmployeeCreateInput {
  return {
    external_id: employee.external_id,
    first_name: employee.first_name,
    last_name: employee.last_name,
    email: employee.email,
    title: employee.title,
    manager_id: employee.manager_id,
    org_unit_id: employee.org_unit_id,
    employment_status: employee.employment_status,
    compensation_amount: employee.compensation_amount ?? "",
    compensation_currency: employee.compensation_currency ?? "USD",
    start_date: employee.start_date,
    end_date: employee.end_date,
  };
}

export function EmployeesPanel() {
  const employeesQuery = useEmployees();
  const createEmployee = useCreateEmployee();
  const updateEmployee = useUpdateEmployee();
  const employees = employeesQuery.data ?? [];
  const [selectedEmployeeId, setSelectedEmployeeId] = useState<string | null>(null);
  const [createDraft, setCreateDraft] = useState<EmployeeCreateInput>(emptyEmployee);
  const [editDraft, setEditDraft] = useState<EmployeeCreateInput>(emptyEmployee);

  const selectedEmployee = useMemo(
    () => employees.find((employee) => employee.id === selectedEmployeeId) ?? employees[0] ?? null,
    [employees, selectedEmployeeId],
  );

  useEffect(() => {
    if (!selectedEmployee) return;
    setSelectedEmployeeId(selectedEmployee.id);
    setEditDraft(toDraft(selectedEmployee));
  }, [selectedEmployee?.id]);

  const managerCandidates = useMemo(() => employees.map((employee) => ({ id: employee.id, label: `${employee.first_name} ${employee.last_name}` })), [employees]);

  async function submitCreate() {
    await createEmployee.mutateAsync(createDraft);
    setCreateDraft(emptyEmployee);
  }

  async function submitUpdate() {
    if (!selectedEmployee) return;
    await updateEmployee.mutateAsync({ employeeId: selectedEmployee.id, payload: editDraft });
  }

  return (
    <Card className="space-y-5 p-5">
      <SectionTitle
        eyebrow="HRIS"
        title="Employees"
        description="Tenant-scoped employee records. The backend enforces tenant isolation and same-tenant manager/org-unit references."
      />

      {employeesQuery.isError ? <InlineError message={employeesQuery.error instanceof Error ? employeesQuery.error.message : "Failed to load employees"} /> : null}

      <div className="grid gap-5 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="space-y-3">
          {employees.length ? (
            employees.map((employee) => {
              const selected = employee.id === selectedEmployee?.id;
              return (
                <button
                  key={employee.id}
                  type="button"
                  onClick={() => {
                    setSelectedEmployeeId(employee.id);
                    setEditDraft(toDraft(employee));
                  }}
                  className={`w-full rounded-2xl border px-4 py-3 text-left transition ${
                    selected ? "border-accent bg-accentSoft" : "border-line bg-white hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold text-ink">
                        {employee.first_name} {employee.last_name}
                      </p>
                      <p className="text-sm text-muted">{employee.title}</p>
                    </div>
                    <Badge tone={employee.employment_status === "ACTIVE" ? "accent" : "neutral"}>{employee.employment_status}</Badge>
                  </div>
                  <div className="mt-3 grid gap-2 text-xs text-muted sm:grid-cols-2">
                    <span>ID: {employee.id}</span>
                    <span>Manager: {employee.manager_id ?? "None"}</span>
                    <span>Org unit: {employee.org_unit_id ?? "None"}</span>
                    <span>Comp: {formatCurrency(employee.compensation_amount, employee.compensation_currency)}</span>
                  </div>
                </button>
              );
            })
          ) : (
            <EmptyState title="No employees returned" description="The active session probably lacks tenant access or the backend seed data has not been loaded yet." />
          )}
        </div>

        <div className="space-y-4">
          {selectedEmployee ? (
            <div className="rounded-2xl border border-line bg-slate-50 p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-lg font-semibold text-ink">
                    {selectedEmployee.first_name} {selectedEmployee.last_name}
                  </p>
                  <p className="text-sm text-muted">{selectedEmployee.email}</p>
                </div>
                <Badge>{selectedEmployee.employment_status}</Badge>
              </div>
              <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-muted">Tenant</dt>
                  <dd className="font-medium text-ink">{selectedEmployee.tenant_id}</dd>
                </div>
                <div>
                  <dt className="text-muted">Start date</dt>
                  <dd className="font-medium text-ink">{formatDate(selectedEmployee.start_date)}</dd>
                </div>
                <div>
                  <dt className="text-muted">Manager</dt>
                  <dd className="font-medium text-ink">{selectedEmployee.manager_id ?? "None"}</dd>
                </div>
                <div>
                  <dt className="text-muted">Org unit</dt>
                  <dd className="font-medium text-ink">{selectedEmployee.org_unit_id ?? "None"}</dd>
                </div>
                <div>
                  <dt className="text-muted">Title</dt>
                  <dd className="font-medium text-ink">{selectedEmployee.title}</dd>
                </div>
                <div>
                  <dt className="text-muted">Compensation</dt>
                  <dd className="font-medium text-ink">{formatCurrency(selectedEmployee.compensation_amount, selectedEmployee.compensation_currency)}</dd>
                </div>
              </dl>
            </div>
          ) : null}

          <form
            className="space-y-4 rounded-2xl border border-line bg-white p-4"
            onSubmit={async (event) => {
              event.preventDefault();
              await submitUpdate();
            }}
          >
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-ink">Edit selected employee</p>
              <Button type="submit" variant="secondary" disabled={!selectedEmployee || updateEmployee.isPending}>
                {updateEmployee.isPending ? "Saving..." : "Save changes"}
              </Button>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="First name">
                <TextInput value={editDraft.first_name} onChange={(e) => setEditDraft((current) => ({ ...current, first_name: e.target.value }))} />
              </Field>
              <Field label="Last name">
                <TextInput value={editDraft.last_name} onChange={(e) => setEditDraft((current) => ({ ...current, last_name: e.target.value }))} />
              </Field>
              <Field label="Email">
                <TextInput value={editDraft.email} onChange={(e) => setEditDraft((current) => ({ ...current, email: e.target.value }))} />
              </Field>
              <Field label="Title">
                <TextInput value={editDraft.title} onChange={(e) => setEditDraft((current) => ({ ...current, title: e.target.value }))} />
              </Field>
              <Field label="Manager ID" help="Use an employee ID from the list above. The backend rejects cross-tenant managers.">
                <Select
                  value={editDraft.manager_id ?? ""}
                  onChange={(e) => setEditDraft((current) => ({ ...current, manager_id: e.target.value || null }))}
                >
                  <option value="">None</option>
                  {managerCandidates.map((candidate) => (
                    <option key={candidate.id} value={candidate.id}>
                      {candidate.label}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Org unit ID" help="This slice does not expose org units, so the UI keeps the field explicit.">
                <TextInput value={editDraft.org_unit_id ?? ""} onChange={(e) => setEditDraft((current) => ({ ...current, org_unit_id: e.target.value || null }))} />
              </Field>
              <Field label="Employment status">
                <Select value={editDraft.employment_status} onChange={(e) => setEditDraft((current) => ({ ...current, employment_status: e.target.value }))}>
                  <option value="ACTIVE">ACTIVE</option>
                  <option value="LEAVE">LEAVE</option>
                  <option value="TERMINATED">TERMINATED</option>
                  <option value="PENDING">PENDING</option>
                </Select>
              </Field>
              <Field label="Compensation amount">
                <TextInput value={String(editDraft.compensation_amount ?? "")} onChange={(e) => setEditDraft((current) => ({ ...current, compensation_amount: e.target.value }))} />
              </Field>
              <Field label="Currency">
                <TextInput value={editDraft.compensation_currency ?? ""} onChange={(e) => setEditDraft((current) => ({ ...current, compensation_currency: e.target.value }))} />
              </Field>
              <Field label="Start date">
                <TextInput type="date" value={editDraft.start_date ?? ""} onChange={(e) => setEditDraft((current) => ({ ...current, start_date: e.target.value || null }))} />
              </Field>
              <Field label="End date">
                <TextInput type="date" value={editDraft.end_date ?? ""} onChange={(e) => setEditDraft((current) => ({ ...current, end_date: e.target.value || null }))} />
              </Field>
            </div>
          </form>

          <form
            className="space-y-4 rounded-2xl border border-line bg-white p-4"
            onSubmit={async (event) => {
              event.preventDefault();
              await submitCreate();
            }}
          >
            <div className="flex items-center justify-between gap-3">
              <p className="text-sm font-semibold text-ink">Create employee</p>
              <Button type="submit" disabled={createEmployee.isPending}>
                {createEmployee.isPending ? "Creating..." : "Create"}
              </Button>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="External ID">
                <TextInput value={createDraft.external_id} onChange={(e) => setCreateDraft((current) => ({ ...current, external_id: e.target.value }))} />
              </Field>
              <Field label="Email">
                <TextInput value={createDraft.email} onChange={(e) => setCreateDraft((current) => ({ ...current, email: e.target.value }))} />
              </Field>
              <Field label="First name">
                <TextInput value={createDraft.first_name} onChange={(e) => setCreateDraft((current) => ({ ...current, first_name: e.target.value }))} />
              </Field>
              <Field label="Last name">
                <TextInput value={createDraft.last_name} onChange={(e) => setCreateDraft((current) => ({ ...current, last_name: e.target.value }))} />
              </Field>
              <Field label="Title">
                <TextInput value={createDraft.title} onChange={(e) => setCreateDraft((current) => ({ ...current, title: e.target.value }))} />
              </Field>
              <Field label="Employment status">
                <Select value={createDraft.employment_status} onChange={(e) => setCreateDraft((current) => ({ ...current, employment_status: e.target.value }))}>
                  <option value="ACTIVE">ACTIVE</option>
                  <option value="LEAVE">LEAVE</option>
                  <option value="TERMINATED">TERMINATED</option>
                  <option value="PENDING">PENDING</option>
                </Select>
              </Field>
              <Field label="Manager ID">
                <Select
                  value={createDraft.manager_id ?? ""}
                  onChange={(e) => setCreateDraft((current) => ({ ...current, manager_id: e.target.value || null }))}
                >
                  <option value="">None</option>
                  {managerCandidates.map((candidate) => (
                    <option key={candidate.id} value={candidate.id}>
                      {candidate.label}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field label="Org unit ID">
                <TextInput value={createDraft.org_unit_id ?? ""} onChange={(e) => setCreateDraft((current) => ({ ...current, org_unit_id: e.target.value || null }))} />
              </Field>
              <Field label="Compensation amount">
                <TextInput value={String(createDraft.compensation_amount ?? "")} onChange={(e) => setCreateDraft((current) => ({ ...current, compensation_amount: e.target.value }))} />
              </Field>
              <Field label="Currency">
                <TextInput value={createDraft.compensation_currency ?? ""} onChange={(e) => setCreateDraft((current) => ({ ...current, compensation_currency: e.target.value }))} />
              </Field>
              <Field label="Start date">
                <TextInput type="date" value={createDraft.start_date ?? ""} onChange={(e) => setCreateDraft((current) => ({ ...current, start_date: e.target.value || null }))} />
              </Field>
              <Field label="End date">
                <TextInput type="date" value={createDraft.end_date ?? ""} onChange={(e) => setCreateDraft((current) => ({ ...current, end_date: e.target.value || null }))} />
              </Field>
            </div>
          </form>

          {createEmployee.error ? <InlineError message={createEmployee.error instanceof Error ? createEmployee.error.message : "Create failed"} /> : null}
          {updateEmployee.error ? <InlineError message={updateEmployee.error instanceof Error ? updateEmployee.error.message : "Update failed"} /> : null}
        </div>
      </div>
    </Card>
  );
}
