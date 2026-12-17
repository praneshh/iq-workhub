# Corporate laptop handoff

The current API implementation is in `backend/main.py` using FastAPI. The React UI calls `/api/claims` and `/api/check` through the Vite proxy. Earlier references below to plain `app.js` describe the original prototype. For new connectors, add FastAPI routes and typed models in the backend, then call them from `src/main.tsx`. Follow the README for startup.

This prototype is intentionally disconnected from IQVIA systems. Before using real data, obtain approval from IQVIA IT/security and use the corporate SSO/API gateway. Do not paste production tokens into front-end files.

## What must be connected

| Capability | Corporate input needed | Where to wire it |
|---|---|---|
| Jira | Jira base URL, OAuth/OIDC client, scopes for issue search/read and approved write actions | Replace demo search in `app.js` with `GET /api/search?q=...`; implement the server route in the backend gateway |
| GitLab | GitLab base URL, OAuth app or short-lived token, API scopes for projects, merge requests, pipelines and deployments | Backend `GET /api/gitlab/...`; return only records allowed for the signed-in user |
| CSM | Confirm whether this is ServiceNow CSM or another CSM platform, API base URL, OAuth client and read scopes | Backend `GET /api/csm/...`; map cases into the common record shape used by `render()` |
| Identity | IQVIA SSO issuer, client ID, redirect URI, logout URI and approved groups/roles | Add an auth layer before the API gateway; never authenticate directly from static browser code |
| Change Guard | Small shared service backed by PostgreSQL/Redis, with SSO user ID, resource key, owner, TTL and audit fields | Replace the in-memory `claims` array in `app.js` with `/api/claims` calls |
| AI answers | Approved IQVIA AI/model endpoint, retrieval policy, retention rules and citation requirements | Add `/api/ask`; the server retrieves Jira/GitLab/CSM data and returns answer + source IDs |

## Exact front-end replacements

1. In `app.js`, replace `const records = [...]` with an async `loadDashboard()` call to `/api/dashboard`.
2. Replace `search()` with a call to `/api/ask` for natural-language questions and `/api/search` for exact IDs.
3. Replace `const claims = [...]` and `renderClaims()` with `fetch('/api/claims')` plus `POST /api/claims` and `DELETE /api/claims/:id`.
4. Keep `render()` and the visual components; they already accept normalized records.
5. In the Connections page, change each “Configure” button into an SSO health check, not a place to store secrets.

## Change Guard design

Use a normalized resource key such as `uat:customer-insights-api`, `branch:release/3.8.0`, or `jira:PROJ-1842`. The server should enforce a unique active claim on that key, return HTTP 409 on conflict, require a heartbeat every 60 seconds, and expire claims after a short TTL. GitLab webhooks should release or update claims when a merge request is merged or closed. The deployment pipeline should call the guard service before UAT deployment and fail safely if another active owner has the same target.

The UI warning is useful for coordination, but the server-side claim and CI/CD check are what actually prevent overwrites.
