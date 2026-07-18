# Subagent Usage

One subagent was used to speed up the thin frontend build while the main agent stayed on the critical path for backend verification, migrations, and documentation.

## Why a subagent was used

- The frontend was a parallelizable slice.
- It did not block backend decisions about tenant isolation, RBAC, workflows, repositories, or tests.
- Keeping the main agent on the backend critical path reduced integration risk.

## What the subagent was asked to do

The subagent owned `frontend/` and was asked to build:

- a Next.js app-router frontend
- a demo session selector using `GET /api/demo/session-options`
- thin React Query hooks over the real REST endpoints
- panels for employees, review cycles/self review submission, and integration jobs

The subagent was explicitly told not to edit `backend/` or `docs/`.

## What came back

Frontend files created or updated:

- `frontend/package.json`
- `frontend/tsconfig.json`
- `frontend/next.config.mjs`
- `frontend/postcss.config.mjs`
- `frontend/tailwind.config.ts`
- `frontend/next-env.d.ts`
- `frontend/src/app/layout.tsx`
- `frontend/src/app/providers.tsx`
- `frontend/src/app/page.tsx`
- `frontend/src/app/globals.css`
- `frontend/src/lib/api.ts`
- `frontend/src/lib/types.ts`
- `frontend/src/lib/constants.ts`
- `frontend/src/lib/format.ts`
- `frontend/src/lib/query-client.ts`
- `frontend/src/lib/session-storage.ts`
- `frontend/src/hooks/use-demo-session.tsx`
- `frontend/src/hooks/use-employees.ts`
- `frontend/src/hooks/use-review-cycles.ts`
- `frontend/src/hooks/use-integrations.ts`
- `frontend/src/components/ui.tsx`
- `frontend/src/components/demo-session-selector.tsx`
- `frontend/src/components/employees-panel.tsx`
- `frontend/src/components/review-cycles-panel.tsx`
- `frontend/src/components/integrations-panel.tsx`
- `frontend/src/components/app-shell.tsx`

## How it influenced the final code

- The frontend matched the intended backend-first shape: hooks and `frontend/src/lib/api.ts` own network calls, while components stay mostly UI-focused.
- The session selector integrated cleanly with the backend demo-auth route in `backend/app/api/routes/demo.py`.
- The returned frontend code built successfully with `npm run build`, so no structural rewrites were needed during integration.

## Integration review performed by the main agent

After the subagent returned, the main agent:

- reviewed `frontend/package.json`
- reviewed `frontend/src/app/page.tsx`
- reviewed `frontend/src/lib/api.ts`
- reviewed the domain hooks in `frontend/src/hooks/`
- ran `npm install`
- ran `npm run build`

Result: the frontend integrated cleanly without backend or docs changes.
