# Subagent Usage

> **Reading note (2026-10 docs pass).** This page is the author's record of how the frontend was built. The prompts, the hand-off and the `npm install` / `npm run build` results it describes cannot be re-checked from this single-commit snapshot. What *can* be checked is the code it produced; notes on that are in [What the code shows](#what-the-code-shows) at the end.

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

Result (author's record): the frontend integrated cleanly without backend or docs changes.

## What the code shows

Checked against this snapshot by reading the files; nothing was run.

- **The file list above matches the repository.** Every file it names exists under `frontend/`, and there are no other source files in `frontend/src/`.
- **The intended shape held.** `frontend/src/lib/api.ts:35-52` is the only `fetch` call; it adds `x-demo-user-id` and `x-demo-tenant-id` when a session is selected (`:41-46`) and unwraps the `{"data": ...}` envelope or throws an `ApiError` with the backend's message (`:23-33`). Each hook (`hooks/use-employees.ts`, `use-review-cycles.ts`, `use-integrations.ts`) keys its queries by user and tenant, so switching the demo session refetches instead of showing the previous actor's data.
- **A successful build is not a successful integration.** All API calls happen in the browser (the hooks and `app-shell.tsx` are `"use client"` components) and go straight to `http://localhost:8000` (`api.ts:13-15`). The backend installs no CORS middleware (`backend/app/main.py`) and `frontend/next.config.mjs` defines no rewrite or proxy, so a page on `localhost:3000` calling the API is a cross-origin request the browser should refuse. `npm run build` compiles the code; it never sends a request, so it could not have caught this. The review list above ("reviewed `frontend/src/lib/api.ts`", "ran `npm run build`") includes no step that loads the page against the running API.
- **The session selector depends on a route that needs no headers.** `GET /api/demo/session-options` (`backend/app/api/routes/demo.py:26-66`) is the only unauthenticated route, which is why the selector can load before a session exists.

## Exercise

**Goal:** run the backend and frontend as the main README describes and open `http://localhost:3000` with the browser's network tab open.

**Check:** you can say, from the network tab, whether the request to `/api/demo/session-options` succeeded. If the console shows a CORS error, add `CORSMiddleware` to `create_app` allowing `http://localhost:3000` and the two `x-demo-*` headers (or add a rewrite in `next.config.mjs` and call a relative URL), and confirm that the session selector then lists six sessions.
