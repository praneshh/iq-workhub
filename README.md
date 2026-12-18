# IQ WorkHub

WorkHub is a local proof of concept for the .NET delivery team. It provides an assistant, a sample client ownership matrix, website project views, and GitLab/GitHub source-control tools. The assistant can read Jira, ServiceNow CSM and GitLab through separately configured read-only adapters. No UAT or production server connection exists.

## Before moving to a corporate laptop

Ask your IQVIA administrator for an approved sandbox, API base URLs, project keys, a CSM table and query filter, GitLab project IDs, and least-privilege credentials tied to your own access. Confirm the CSM product is ServiceNow. If it is a different product, the adapter in `backend/connectors.py` must be replaced. Do not copy corporate credentials or records onto a personal laptop.

This is a **single-user local demo**. The API has no login or per-user authorization. Keep both servers bound to 127.0.0.1. Do not expose them to a network or share the URL. Corporate multi-user deployment requires SSO, per-user authorization, approved secret storage and security review.

## Install on Windows

Install approved Node.js 22.12+ (or 24+) and Python 3.10+ with npm. From the project directory in PowerShell

```powershell
npm ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
```

## What to change

Open the local `.env` file. It is excluded from Git. Set only values approved for this demo. The example starts in `demo` mode. Change `WORKHUB_DATA_MODE=live` when the connectors are configured.

| Setting | What to enter |
|---|---|
| JIRA_BASE_URL | HTTPS Jira root, including any context path, without /rest |
| JIRA_AUTH_MODE | bearer for a supported PAT, or basic for email and API token |
| JIRA_TOKEN / JIRA_EMAIL | Approved Jira token, and email if using basic |
| JIRA_PROJECTS | Comma-separated allowed project keys |
| JIRA_SEARCH_PATH | /rest/api/2/search for Data Center, or /rest/api/3/search/jql for Cloud enhanced search. Confirm with your admin. |
| CSM_BASE_URL | HTTPS ServiceNow instance root |
| CSM_AUTH_MODE | bearer or basic, as approved by your admin |
| CSM_TOKEN / CSM_USERNAME | OAuth token, or password and username for approved basic authentication |
| CSM_TABLE | Confirm the case table name with the ServiceNow admin |
| CSM_QUERY_FILTER | Required encoded query restricting the pilot records, such as an admin-approved assignment-group filter |
| CSM_NUMBER_FIELD / CSM_TITLE_FIELD / CSM_OWNER_FIELD / CSM_STATUS_FIELD | Map the actual table fields to the case number, summary, owner and state |
| GITLAB_API_URL | Approved self-hosted HTTPS API root ending in /api/v4 |
| GITLAB_TOKEN | Read-only GitLab token with access to the selected projects |
| GITLAB_REPOS | Comma-separated project IDs or full namespace paths |
| GITLAB_GROUP | Optional group ID or full path for Group Explorer |
| WORKHUB_LLM_URL / WORKHUB_LLM_MODEL / WORKHUB_LLM_KEY | Optional approved HTTPS OpenAI-compatible chat-completions endpoint, model ID and key |
| WORKHUB_ALLOW_LIVE_MODEL | Leave false unless IQVIA approves sending retrieved records and questions to that model endpoint |

Use the corporate secret manager where available. Do not commit `.env`, paste keys into the UI, or share screenshots containing secrets. Basic authentication is supported only if your organization permits it. Tokens must have the same access as the demo user and be restricted to the approved pilot scope.

## Start the app

Terminal 1

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 4174
```

Terminal 2

```powershell
npm run dev
```

Open http://127.0.0.1:5173/. If the port is occupied, use the URL printed by Vite. Restart the backend after changing `.env`. For a built local version run `npm run build` before starting Uvicorn and open http://127.0.0.1:4174/.

## Test in front of the team

1. Start in demo mode and ask “What is happening with PROJ-1842?” The answer uses fictional records.
2. On the approved corporate laptop, configure the sandbox values above and switch to live mode.
3. Restart the backend. Open Assistant and ask about a known permitted Jira ticket, CSM case number or GitLab merge request such as !123.
4. Open source links to verify status and ownership. A warning means a connector failed or is unconfigured. Results can be partial.
5. Open Source control and load the configured GitLab group or requests. Open Ownership sheet to edit and export the local sample matrix.

Live assistant search is limited to the configured Jira projects, CSM filter and first 30 open merge requests per configured GitLab project. Search uses simple keyword and ID matching. Cross-system relationships are not automatically verified. The ownership matrix, website catalog and overview remain sample data. Local summaries work without an LLM.

## Troubleshooting

- **Connection refused** — Check both terminals and the Vite proxy target in `vite.config.mjs`.
- **401 or 403** — Ask the system owner to check the token type, scope and record permissions.
- **No CSM results** — Confirm the table, field names, case number format and query filter with the CSM administrator.
- **TLS failure** — Use the approved corporate certificate configuration. Do not disable certificate verification.
- **GitLab unavailable** — Confirm VPN access, API root and project membership. Group Explorer lists direct children only.

## Verification

```powershell
npm run build
.\.venv\Scripts\python.exe -m unittest discover -s backend -t . -v
```

See [POC.md](POC.md) for the updated proposal with flowcharts, or `WorkHub-POC-Proposal-v7.docx` for Word. No corporate connection has been verified from this development environment. An LLM is optional and not required for the demonstration.

## Delivery coordination

Open **Ownership sheet** for the new delivery workspace. Shared reservations use the same backend as Change Guard and refresh every 15 seconds. Enter a client/component key, owner and ticket. Duplicate reservations are rejected; extend or release them in Change Guard. Separate laptop backends do not synchronize.

The GitLab overlap form accepts a configured project, base branch and two to eight comma-separated branches. Configure `GITLAB_API_URL`, `GITLAB_TOKEN` and `GITLAB_REPOS` in `.env`. It compares fixed commit snapshots, including renamed paths, and reports incomplete diff flags. It does not inspect UAT files or prove the absence of deployment conflicts.

Release records store a full commit, package ID and file manifest. Enter your name and evidence before progressing through UAT, QA, CAB and production. Three manual confirmations of the approved package complete a release. Changed artifacts require a new record and fresh approval. Data persists in ignored `delivery.sqlite`; reservations remain in `workhub.sqlite`. Actor names are self-reported. Actual team hosting still requires authentication and authorization before exposing this service.

Assistant examples: “Show all release records”, “Show ownership reservations”, “Show CAB status”, “Can I proceed with deployment?”. Workspace answers cite stored records without an LLM. Use the comparison form for live branch overlap checks.
