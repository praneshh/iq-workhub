"""Shared delivery records. No deployment or server access is performed."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from urllib.parse import quote, urlencode
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from backend.source_control import config, request_json

router = APIRouter(prefix='/api/delivery')
DATABASE = Path(__file__).resolve().parent.parent / 'delivery.sqlite'

def stamp():
    return datetime.now(timezone.utc).isoformat()

@contextmanager
def database():
    db = sqlite3.connect(DATABASE, timeout=15)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            db.execute('BEGIN IMMEDIATE')
            yield db
    finally:
        db.close()

class Draft(BaseModel):
    resource: str = Field(min_length=2, max_length=200)
    ticket: str = Field(min_length=2, max_length=100)
    owner: str = Field(min_length=1, max_length=100)
    repo: str = Field(min_length=1, max_length=200)
    branch: str = Field(min_length=1, max_length=200)
    commit: str = Field(pattern=r'^[a-fA-F0-9]{40}$')
    package: str = Field(min_length=1, max_length=200)
    files: list[str] = Field(min_length=1, max_length=300)

class Action(BaseModel):
    version: int
    actor: str = Field(min_length=1, max_length=100)
    evidence: str = Field(min_length=1, max_length=1000)
    action: str
    server: int = Field(default=1, ge=1, le=3)
    commit: str = ''
    package: str = ''

@router.get('/releases')
def releases():
    with database() as db:
        return [json.loads(r['payload']) for r in db.execute('SELECT payload FROM records ORDER BY rowid DESC')]

@router.post('/releases', status_code=201)
def create(data: Draft):
    if any(not str(v).strip() for v in [data.resource, data.ticket, data.owner, data.repo, data.branch, data.package, *data.files]):
        raise HTTPException(422, 'Fields cannot be blank')
    row = dict(**data.model_dump(), id=str(uuid4()), version=1, stage='In Dev', confirmations={}, history=[], updatedAt=stamp())
    row['history'].append(dict(action='Created', actor=data.owner, evidence=data.ticket, at=row['updatedAt']))
    with database() as db:
        db.execute('INSERT INTO records VALUES (?,?)', (row['id'], json.dumps(row)))
    return row

@router.post('/releases/{identifier}/action')
def act(identifier: str, data: Action):
    if not data.actor.strip() or not data.evidence.strip():
        raise HTTPException(422, 'Actor and evidence are required')
    with database() as db:
        found = db.execute('SELECT payload FROM records WHERE id=?', (identifier,)).fetchone()
        if not found:
            raise HTTPException(404, 'Release not found')
        row = json.loads(found['payload'])
        if row['version'] != data.version:
            raise HTTPException(409, 'Record changed. Refresh before submitting.')
        transitions = {'send-uat': ('In Dev', 'In UAT'), 'qa': ('In UAT', 'QA Completed'), 'request-cab': ('QA Completed', 'Waiting for CAB Approval'), 'cab': ('Waiting for CAB Approval', 'CAB Approved'), 'start-prod': ('CAB Approved', 'Prod in Progress')}
        if data.action in transitions:
            old, new = transitions[data.action]
            if row['stage'] != old:
                raise HTTPException(409, 'Complete the preceding stage first')
            row['stage'] = new
            if data.action == 'qa':
                row['approvedCommit'], row['approvedPackage'] = row['commit'], row['package']
        elif data.action == 'confirm':
            if row['stage'] != 'Prod in Progress':
                raise HTTPException(409, 'Production must be in progress')
            if data.commit != row.get('approvedCommit') or data.package != row.get('approvedPackage'):
                raise HTTPException(409, 'Confirmation must match the QA-approved commit and package')
            if str(data.server) in row['confirmations']:
                raise HTTPException(409, 'Server already confirmed')
            row['confirmations'][str(data.server)] = dict(actor=data.actor, evidence=data.evidence, at=stamp())
            if len(row['confirmations']) == 3:
                row['stage'] = 'Released to Prod'
        else:
            raise HTTPException(422, 'Unknown action')
        row['version'] += 1
        row['updatedAt'] = stamp()
        row['history'].append(dict(action=data.action, actor=data.actor, evidence=data.evidence, server=data.server if data.action == 'confirm' else None, at=row['updatedAt']))
        db.execute('UPDATE records SET payload=? WHERE id=?', (json.dumps(row), identifier))
        return row

class Compare(BaseModel):
    repo: str
    base: str = Field(default='master', min_length=1, max_length=200)
    branches: list[str] = Field(min_length=2, max_length=8)

@router.post('/overlaps')
def overlaps(data: Compare):
    token, repos, _ = config('gitlab')
    if not token or data.repo not in repos:
        raise HTTPException(400, 'Configure this repository in GITLAB_REPOS and its read-only token')
    branches = list(dict.fromkeys(b.strip() for b in data.branches if b.strip()))
    if len(branches) < 2 or any(len(b) > 200 for b in branches):
        raise HTTPException(422, 'Provide two to eight distinct branch names')
    snapshots, warnings = [], []
    project = quote(data.repo, safe='')
    base_info = request_json('gitlab', f'/projects/{project}/repository/branches/{quote(data.base, safe="")}')
    base_sha = base_info['commit']['id']
    for branch in branches:
        info = request_json('gitlab', f'/projects/{project}/repository/branches/{quote(branch, safe="")}')
        sha = info['commit']['id']
        result = request_json('gitlab', f'/projects/{project}/repository/compare?' + urlencode({'from': base_sha, 'to': sha, 'straight': 'false'}))
        diffs = result.get('diffs', [])
        paths = sorted({p for d in diffs for p in (d.get('old_path'), d.get('new_path')) if p})
        incomplete = bool(result.get('compare_timeout') or result.get('overflow') or any(d.get('too_large') or d.get('collapsed') for d in diffs))
        if incomplete:
            warnings.append(f'{branch}: GitLab reported incomplete diff data')
        snapshots.append(dict(branch=branch, commit=sha, lastAuthor=info['commit'].get('author_name', 'Unknown'), files=paths))
    pairs = []
    for i, a in enumerate(snapshots):
        for b in snapshots[i+1:]:
            common = sorted(set(a['files']) & set(b['files']))
            if common:
                pairs.append(dict(branchA=a['branch'], branchB=b['branch'], files=common))
    return dict(repo=data.repo, baseCommit=base_sha, checkedAt=stamp(), branches=snapshots, overlaps=pairs, warnings=warnings, note='Path overlaps indicate coordination needs, not proven merge conflicts. Last commit author is not necessarily the current owner. Only selected branches are checked.')

def answer_delivery(question):
    from backend.main import list_claims
    q = question.lower()
    if any(w in q for w in ('jira', 'csm', 'gitlab')) or not any(w in q for w in ('release record', 'deploy', 'proceed', 'reservation', 'reserved', 'ownership', 'cab', 'qa approved', 'handover')):
        return None
    rows, claims = releases(), list_claims()
    terms = set(q.replace('?', '').split()) - set('can i we proceed who is working on the a an show all release releases record records deploy deployment with status for of and to what ownership reservation reservations reserved cab qa approved handover'.split())
    matches = [r for r in rows if not terms or any(t in ' '.join(str(r[k]) for k in ('resource','ticket','owner','branch','package')).lower() for t in terms)]
    if 'cab' in q:
        matches = [r for r in matches if 'CAB' in r['stage']]
    active = [c for c in claims if not terms or any(t in (c['resource']+' '+c['owner']+' '+c['ticket']).lower() for t in terms)]
    sources = [dict(id=r['id'], title=r['resource']+' / '+r['ticket'], status=r['stage'], owner=r['owner'], stage=r['stage'], system='WorkHub', related=[], url='', updatedAt=r['updatedAt']) for r in matches]
    lines = [f"[{r['id']}] {r['resource']} ({r['ticket']}): {r['stage']}; owner {r['owner']}; package {r['package']}; commit {r['commit']}; manual server confirmations {len(r['confirmations'])}/3. Updated {r['updatedAt']}." for r in matches]
    lines += [f"Active reservation: {c['resource']} by {c['owner']} ({c['ticket']}); expires at {c['expiresAt']} milliseconds UTC." for c in active]
    if not active:
        lines.append('No matching active owner is recorded. This does not establish that nobody is working.')
    if not matches:
        lines.append('No matching release record is available. Record the ticket, commit and package in Delivery coordination.')
    if 'proceed' in q or 'deploy' in q:
        lines.append('Check branch overlaps in Delivery coordination and coordinate with recorded owners. Production requires recorded QA and CAB approvals. This answer does not verify server contents or authorize deployment.')
    sources += [dict(id=c['id'], title=c['resource'], status='Reserved', owner=c['owner'], stage='Active reservation', system='WorkHub', related=[]) for c in active]
    return dict(answer='\n'.join(lines), sources=sources, mode='workspace', warnings=['Shared WorkHub records; confirmations and actor names are entered by people.'])
