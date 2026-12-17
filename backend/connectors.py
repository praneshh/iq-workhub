"""Read-only, single-user pilot connectors. All hosts are server configuration."""
import base64
import json
import os
import re
from urllib.parse import urlencode, urlsplit, quote
from urllib.request import Request, build_opener
from fastapi import HTTPException
from backend.source_control import NoRedirect, request_json


def live_mode():
    return os.getenv("WORKHUB_DATA_MODE", "demo").lower() == "live"


def env(name, default=""):
    return os.getenv(name, default).strip()


def get_json(prefix, path, params=None):
    base = env(prefix + "_BASE_URL").rstrip("/")
    token = env(prefix + "_TOKEN")
    parsed = urlsplit(base)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or not token:
        raise ValueError(prefix + " configuration missing or invalid")
    headers = {"Accept": "application/json"}
    mode = env(prefix + "_AUTH_MODE", "bearer")
    if mode == "basic":
        user = env("JIRA_EMAIL" if prefix == "JIRA" else "CSM_USERNAME")
        if not user:
            raise ValueError(prefix + " username required")
        headers["Authorization"] = "Basic " + base64.b64encode((user + ":" + token).encode()).decode()
    elif mode == "bearer":
        headers["Authorization"] = "Bearer " + token
    else:
        raise ValueError(prefix + " unsupported authentication mode")
    url = base + path + ("?" + urlencode(params) if params else "")
    try:
        with build_opener(NoRedirect()).open(Request(url, headers=headers), timeout=12) as response:
            return json.load(response)
    except Exception:
        raise ValueError(prefix + " request failed; check access and endpoint") from None


def search_terms(question):
    stop = set("what is the a an are my me show find list all who on in of for to and with happening status tickets tasks work changes related please tell about open working project projects change does currently owner owns assigned stage where has have been from jira csm gitlab".split())
    return [t for t in re.findall(r"[a-zA-Z0-9]+", question) if t.lower() not in stop][:5]


def jira(question):
    projects = [p.strip() for p in env("JIRA_PROJECTS").split(",") if p.strip()]
    if not projects or not all(re.fullmatch(r"[A-Z][A-Z0-9_]*", p) for p in projects):
        raise ValueError("JIRA_PROJECTS must contain approved project keys")
    keys = re.findall(r"\b[A-Z][A-Z0-9_]*-\d+\b", question.upper())
    scope = "project in (" + ",".join(projects) + ")"
    if keys:
        jql = scope + " AND key in (" + ",".join(keys) + ")"
    else:
        words = search_terms(question)
        if not words:
            jql = scope
        else:
            jql = scope + ' AND text ~ "' + " ".join(words) + '"'
    path = env("JIRA_SEARCH_PATH", "/rest/api/2/search")
    if path not in ("/rest/api/2/search", "/rest/api/2/search/jql", "/rest/api/3/search/jql"):
        raise ValueError("Invalid Jira search path")
    data = get_json("JIRA", path, {"jql": jql + " ORDER BY updated DESC", "fields": "summary,status,assignee,project", "maxResults": 30})
    base = env("JIRA_BASE_URL").rstrip("/")
    result = []
    for issue in data.get("issues", []):
        f = issue["fields"]
        result.append(dict(id=issue["key"], title=f.get("summary") or "", system="Jira", status=(f.get("status") or {}).get("name", "Unknown"), owner=(f.get("assignee") or {}).get("displayName", "Unassigned"), project=(f.get("project") or {}).get("key", ""), stage=(f.get("status") or {}).get("name", "Unknown"), related=[], url=base + "/browse/" + quote(issue["key"], safe="")))
    return result


def csm(question):
    table = env("CSM_TABLE", "sn_customerservice_case")
    fields = [env("CSM_NUMBER_FIELD", "number"), env("CSM_TITLE_FIELD", "short_description"), env("CSM_OWNER_FIELD", "assigned_to"), env("CSM_STATUS_FIELD", "state")]
    if not re.fullmatch(r"[a-zA-Z0-9_]+", table) or not all(re.fullmatch(r"[a-zA-Z0-9_]+", f) for f in fields):
        raise ValueError("Invalid CSM table or field mapping")
    # Encoded query parts come only from validated identifiers or sanitized words.
    number = re.search(r"\b(?:CSM-|CS|CASE)\d+\b", question.upper())
    words = search_terms(question)
    condition = fields[0] + "=" + number.group() if number else fields[1] + "LIKE" + " ".join(words[:3])
    if not number and not words:
        condition = ""
    fixed = env("CSM_QUERY_FILTER")
    if not fixed:
        raise ValueError("CSM_QUERY_FILTER must scope the approved pilot records")
    query = "^".join(x for x in (fixed, condition) if x)
    data = get_json("CSM", "/api/now/table/" + table, {"sysparm_query": query, "sysparm_fields": ",".join(fields + ["sys_id"]), "sysparm_display_value": "true", "sysparm_limit": 30})
    base = env("CSM_BASE_URL").rstrip("/")
    return [dict(id=x.get(fields[0], ""), title=x.get(fields[1], ""), system="CSM", owner=x.get(fields[2]) or "Unassigned", status=x.get(fields[3]) or "Unknown", stage=x.get(fields[3]) or "Unknown", project="", related=[], url=base + "/nav_to.do?" + urlencode({"uri": table + ".do?sys_id=" + x["sys_id"]})) for x in data.get("result", []) if x.get("sys_id")]


def gitlab(question):
    if not env("GITLAB_TOKEN") or not env("GITLAB_REPOS"):
        raise ValueError("GitLab configuration missing")
    terms = [t.lower() for t in search_terms(question)]
    ids = re.findall(r"!(\d+)", question)
    result = []
    repos = [r.strip() for r in env("GITLAB_REPOS").split(",") if r.strip()]
    for repo in repos:
      for mr in request_json("gitlab", "/projects/" + quote(repo, safe="") + "/merge_requests?state=opened&per_page=30"):
        x = dict(number=mr["iid"], title=mr["title"], source=mr["source_branch"], target=mr["target_branch"], repo=repo, author=mr["author"]["username"], draft=mr.get("draft", False), url=mr["web_url"])
        text = " ".join(str(x.get(k, "")) for k in ("title", "source", "target", "repo", "author")).lower()
        if ids and str(x["number"]) not in ids:
            continue
        if not ids and terms and not any(t in text for t in terms):
            continue
        result.append(dict(id=x["repo"] + "!" + str(x["number"]), title=x["title"], system="GitLab", status="Draft" if x["draft"] else "Open", owner=x["author"], project=x["repo"], stage="Merge request", related=[], url=x["url"]))
    return result


def retrieve_live(question):
    records, warnings = [], []
    for label, connector in (("Jira", jira), ("CSM", csm), ("GitLab", gitlab)):
        try:
            records.extend(connector(question))
        except (ValueError, KeyError, TypeError, HTTPException):
            warnings.append(label + " unavailable or misconfigured")
    return records, warnings
