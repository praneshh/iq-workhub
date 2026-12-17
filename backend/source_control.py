"""Read-only, server-configured source control adapters."""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/source-control")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def config(provider):
    if provider not in ("github", "gitlab"):
        raise HTTPException(404, "Unknown provider")
    token = os.getenv(provider.upper() + "_TOKEN", "")
    repos = [r.strip() for r in os.getenv(provider.upper() + "_REPOS", "").split(",") if r.strip()]
    if provider == "gitlab" and token and not os.getenv("GITLAB_API_URL"):
        raise HTTPException(503, "Set the approved GitLab API URL before using a token")
    default = "https://api.github.com" if provider == "github" else "https://gitlab.com/api/v4"
    base = (os.getenv(provider.upper() + "_API_URL") or default).rstrip("/")
    url = urlsplit(base)
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise HTTPException(503, "Invalid server API configuration")
    return token, repos, base


def request_json(provider, path):
    token, _, base = config(provider)
    headers = {"Accept": "application/json", "User-Agent": "IQ-WorkHub"}
    if token:
        headers["Authorization" if provider == "github" else "PRIVATE-TOKEN"] = "Bearer " + token if provider == "github" else token
    try:
        with build_opener(NoRedirect()).open(Request(base + path, headers=headers), timeout=10) as response:
            return json.load(response)
    except (HTTPError, URLError, TimeoutError, ValueError):
        raise HTTPException(502, f"{provider} API request failed; check server configuration and permissions") from None


@router.get("/status")
def status():
    return {p: {"configured": bool(config(p)[0] and config(p)[1]), "repositories": len(config(p)[1])} for p in ("github", "gitlab")}


@router.get("/gitlab-group")
def gitlab_group():
    token, _, _ = config("gitlab")
    group = os.getenv("GITLAB_GROUP", "").strip()
    if not token or not group:
        return {"configured": False, "groups": [], "projects": []}
    identifier = quote(group, safe="")
    groups = request_json("gitlab", f"/groups/{identifier}/subgroups?per_page=100")
    projects = request_json("gitlab", f"/groups/{identifier}/projects?include_subgroups=false&per_page=100")
    return {
        "configured": True,
        "groups": [{"name": g["name"], "path": g["full_path"], "url": g["web_url"]} for g in groups],
        "projects": [{"name": p["name"], "path": p["path_with_namespace"], "url": p["web_url"]} for p in projects],
        "possiblyTruncated": len(groups) == 100 or len(projects) == 100,
    }


@router.get("/requests")
def requests():
    result = []
    for provider in ("github", "gitlab"):
        token, repos, _ = config(provider)
        if not token:
            continue
        for repo in repos:
            if provider == "github":
                if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
                    continue
                items = request_json(provider, f"/repos/{repo}/pulls?state=open&per_page=30")
                for x in items:
                    result.append(dict(provider=provider, repo=repo, number=x["number"], title=x["title"], author=x["user"]["login"], source=x["head"]["ref"], target=x["base"]["ref"], sha=x["head"]["sha"], url=x["html_url"], draft=x.get("draft", False)))
            else:
                items = request_json(provider, f"/projects/{quote(repo, safe='')}/merge_requests?state=opened&per_page=30")
                for x in items:
                    result.append(dict(provider=provider, repo=repo, number=x["iid"], title=x["title"], author=x["author"]["username"], source=x["source_branch"], target=x["target_branch"], sha=x.get("sha", ""), url=x["web_url"], draft=x.get("draft", False)))
    return result


@router.get("/{provider}/{repo:path}/requests/{number}/files")
def files(provider: str, repo: str, number: int):
    token, repos, _ = config(provider)
    if not token or repo not in repos or number < 1:
        raise HTTPException(404, "Repository not configured")
    if provider == "github":
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            raise HTTPException(400, "Invalid repository")
        items = request_json(provider, f"/repos/{repo}/pulls/{number}/files?per_page=100")
        return {"files": [x["filename"] for x in items], "possiblyTruncated": len(items) == 100}
    items = request_json(provider, f"/projects/{quote(repo, safe='')}/merge_requests/{number}/diffs?per_page=100")
    return {"files": [x["new_path"] for x in items], "possiblyTruncated": len(items) == 100}
