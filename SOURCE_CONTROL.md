# Source control setup

The Source control screen starts with clearly labeled sample data. Configure the following environment variables in the FastAPI server process, then restart it and select Load live.

| Variable | Example |
|---|---|
| GITHUB_API_URL | https://api.github.com |
| GITHUB_REPOS | team/service,team/portal |
| GITHUB_TOKEN | Read-only token supplied through your approved secret manager |
| GITLAB_API_URL | https://gitlab.example.com/api/v4 |
| GITLAB_REPOS | 123,456 |
| GITLAB_TOKEN | Read-only token supplied through your approved secret manager |

GitHub Enterprise Server commonly uses an API base ending in /api/v3. Use the API URL supplied by your administrator. Tokens remain on the server. Do not put them in frontend files or commit them.

For the GitLab group explorer, also set `GITLAB_GROUP` to the approved group ID or full group path. Set `GITLAB_API_URL` to the administrator-provided HTTPS API base ending in /api/v4. The explorer loads direct subgroups and projects on demand, up to 100 of each. Configure individual `GITLAB_REPOS` separately for merge request analysis.

The adapter lists up to 30 open requests per configured repository and checks up to 100 changed files per request. File overlap is a coordination signal. It cannot establish whether Git can merge the changes. The local prototype has no user authentication and must remain local until corporate SSO, per-user authorization and appropriate secret management are implemented.

References

- https://docs.github.com/en/rest/pulls/pulls
- https://docs.gitlab.com/api/merge_requests/
