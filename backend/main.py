from contextlib import contextmanager
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from backend.source_control import router as source_control_router
from backend.assistant import router as assistant_router

ROOT = Path(__file__).resolve().parent.parent
DATABASE = ROOT / "workhub.sqlite"
TTL_MS = 7_200_000
app = FastAPI(title="IQ WorkHub API", version="2.1.0")
app.include_router(source_control_router)
app.include_router(assistant_router)
from backend.delivery import router as delivery_router
app.include_router(delivery_router)


def now():
    return int(time.time() * 1000)


def key(value: str):
    return " ".join(value.strip().lower().split())


@contextmanager
def connection():
    db = sqlite3.connect(DATABASE, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS claims (id TEXT PRIMARY KEY, resource TEXT UNIQUE NOT NULL, owner TEXT NOT NULL, ticket TEXT NOT NULL, expiresAt INTEGER NOT NULL)")
            db.execute("DELETE FROM claims WHERE expiresAt <= ?", (now(),))
            yield db
    finally:
        db.close()


class Resource(BaseModel):
    resource: str = Field(min_length=2, max_length=200)


class ClaimInput(Resource):
    owner: str = Field(min_length=1, max_length=80)
    ticket: str = Field(default="", max_length=80)


class Claim(ClaimInput):
    id: str
    expiresAt: int


@app.get("/api/claims", response_model=list[Claim])
def list_claims():
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT * FROM claims ORDER BY expiresAt DESC")]


@app.post("/api/claims", status_code=201, response_model=Claim)
def create_claim(data: ClaimInput):
    resource = key(data.resource)
    if len(resource) < 2 or not data.owner.strip():
        raise HTTPException(400, "Resource and owner required")
    claim = dict(id=str(uuid4()), resource=resource, owner=data.owner.strip(), ticket=data.ticket, expiresAt=now() + TTL_MS)
    try:
        with connection() as db:
            db.execute("INSERT INTO claims (id,resource,owner,ticket,expiresAt) VALUES (:id,:resource,:owner,:ticket,:expiresAt)", claim)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Resource already claimed") from None
    return claim


@app.post("/api/check")
def check_claim(data: Resource):
    with connection() as db:
        row = db.execute("SELECT * FROM claims WHERE resource = ?", (key(data.resource),)).fetchone()
        return {"claim": dict(row) if row else None}


@app.delete("/api/claims/{claim_id}", status_code=204)
def release_claim(claim_id: str):
    with connection() as db:
        if not db.execute("DELETE FROM claims WHERE id = ?", (claim_id,)).rowcount:
            raise HTTPException(404, "Claim not found")
    return Response(status_code=204)


@app.post("/api/claims/{claim_id}/renew")
def renew_claim(claim_id: str):
    with connection() as db:
        if not db.execute("UPDATE claims SET expiresAt = ? WHERE id = ?", (now() + TTL_MS, claim_id)).rowcount:
            raise HTTPException(404, "Claim not found")
    return {"ok": True}


if (ROOT / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "dist", html=True), name="frontend")
