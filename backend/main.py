"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException

from backend import db
from backend.models import Claim, ClaimSummary, Customer, Instructions, Policy

INSTRUCTIONS = Path(__file__).resolve().parent / "instructions.md"
CLAIMS = (
    "SELECT claims.*, json_extract(customers.record, '$.name') AS customer_name"
    " FROM claims JOIN customers USING (customer_id)"
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Seed the database on the first start."""
    if not db.db_path().exists():
        db.seed()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)
Db = Annotated[sqlite3.Connection, Depends(db.get_db)]


def claim_data(row: sqlite3.Row) -> dict[str, Any]:
    """Merge a claim's submitted record with where it stands."""
    data = dict(row)
    return json.loads(data.pop("record")) | data


def claim_row(conn: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    """Fetch one claim, or answer 404."""
    row = conn.execute(f"{CLAIMS} WHERE claim_id = ?", (claim_id,)).fetchone()
    if row is None:
        raise HTTPException(404, f"No claim {claim_id}")
    return row


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims(conn: Db) -> list[ClaimSummary]:
    """List the claims queue in order, with where each claim stands."""
    rows = conn.execute(f"{CLAIMS} ORDER BY position")
    return [ClaimSummary.model_validate(claim_data(row)) for row in rows]


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str, conn: Db) -> Claim:
    """Get a claim in full, with its decision and payment."""
    return Claim.model_validate(claim_data(claim_row(conn, claim_id)))


@app.get("/api/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str, conn: Db) -> Policy:
    """Get a policy with its plan's limits."""
    row = conn.execute(
        "SELECT policies.record, plans.record AS plan FROM policies"
        " JOIN plans ON plans.plan = json_extract(policies.record, '$.plan')"
        " WHERE policy_id = ?",
        (policy_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(404, f"No policy {policy_id}")
    return Policy.model_validate(
        json.loads(row["record"]) | {"plan_limits": json.loads(row["plan"])}
    )


@app.get("/api/customers/{customer_id}", operation_id="get_customer")
def get_customer(customer_id: str, conn: Db) -> Customer:
    """Get a customer's name and claim history."""
    row = conn.execute(
        "SELECT record FROM customers WHERE customer_id = ?", (customer_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, f"No customer {customer_id}")
    return Customer.model_validate_json(row["record"])


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> Instructions:
    """Get the agent's instructions, followed by the policy wording."""
    wording = (db.DATA / "policy_wording.md").read_text(encoding="utf-8")
    return Instructions(text=INSTRUCTIONS.read_text(encoding="utf-8") + wording)
