"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException

from backend import db
from backend.models import (
    Claim,
    ClaimSummary,
    Customer,
    DecisionRequest,
    Instructions,
    PaymentRequest,
    Policy,
    StartRequest,
    Step,
    StepKind,
    StepRequest,
)

INSTRUCTIONS = Path(__file__).resolve().parent / "instructions.md"
APPROVAL_LIMIT: float = db.read_json("company.json")["payout_approval_limit"]
SIGN_OFF = f"A payout over ${APPROVAL_LIMIT:,.2f} needs a handler's sign-off"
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


def now() -> str:
    """Return the time now in UTC, to the second."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def insert_step(
    conn: sqlite3.Connection,
    claim_id: str,
    thread_id: str,
    kind: StepKind,
    content: str,
) -> Step:
    """Record one step on a claim."""
    row = conn.execute(
        "INSERT INTO steps (claim_id, thread_id, kind, content, created_at)"
        " VALUES (?, ?, ?, ?, ?) RETURNING *",
        (claim_id, thread_id, kind, content, now()),
    ).fetchone()
    return Step.model_validate(dict(row))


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


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, request: StartRequest, conn: Db) -> Claim:
    """Start work on a waiting claim, or restart one whose run stopped."""
    claim_row(conn, claim_id)
    started = conn.execute(
        "UPDATE claims SET status = 'in_progress'"
        " WHERE claim_id = ? AND status IN ('waiting', 'in_progress')",
        (claim_id,),
    ).rowcount
    if not started:
        raise HTTPException(409, f"{claim_id} is already decided")
    insert_step(conn, claim_id, request.thread_id, "started", f"Started {claim_id}")
    return get_claim(claim_id, conn)


@app.post("/api/claims/{claim_id}/steps", operation_id="add_step")
def add_step(claim_id: str, request: StepRequest, conn: Db) -> Step:
    """Record a step the agent took on a claim."""
    claim_row(conn, claim_id)
    return insert_step(conn, claim_id, request.thread_id, request.kind, request.content)


@app.get("/api/claims/{claim_id}/steps", operation_id="list_steps")
def list_steps(claim_id: str, conn: Db) -> list[Step]:
    """List the steps the agent took on a claim, in order."""
    claim_row(conn, claim_id)
    rows = conn.execute(
        "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", (claim_id,)
    )
    return [Step.model_validate(dict(row)) for row in rows]


@app.post("/api/claims/{claim_id}/decision", operation_id="decide_claim")
def decide_claim(claim_id: str, request: DecisionRequest, conn: Db) -> Claim:
    """Record the decision on a claim in progress."""
    if claim_row(conn, claim_id)["status"] != "in_progress":
        raise HTTPException(409, f"{claim_id} is not in progress")
    payout = round(request.payout, 2)
    status = "awaiting_signoff" if payout > APPROVAL_LIMIT else "decided"
    conn.execute(
        "UPDATE claims SET status = ?, decision = ?, payout = ?, reasons = ?,"
        " policy_section = ?, decided_at = ? WHERE claim_id = ?",
        (
            status,
            request.decision,
            payout,
            request.reasons,
            request.policy_section,
            now(),
            claim_id,
        ),
    )
    return get_claim(claim_id, conn)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, request: PaymentRequest, conn: Db) -> Claim:
    """Pay an approved claim; a payout over the limit waits for a handler."""
    claim = claim_row(conn, claim_id)
    amount = round(request.amount, 2)
    if claim["status"] == "awaiting_signoff" or amount > APPROVAL_LIMIT:
        raise HTTPException(403, SIGN_OFF)
    if claim["decision"] != "approve":
        raise HTTPException(409, f"{claim_id} is not approved")
    if claim["paid_amount"] is not None:
        raise HTTPException(409, f"{claim_id} is already paid")
    if amount != claim["payout"]:
        raise HTTPException(409, f"The approved payout is ${claim['payout']:,.2f}")
    conn.execute(
        "UPDATE claims SET paid_amount = ?, paid_at = ? WHERE claim_id = ?",
        (amount, now(), claim_id),
    )
    return get_claim(claim_id, conn)
