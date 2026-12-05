"""Work the claims queue from the command line."""

import sys
import uuid
from typing import Any

import httpx

from agent import main as agent
from agent import tools


def get(path: str) -> Any:
    """Read something from the backend."""
    with tools.backend() as client:
        response = client.get(path)
    response.raise_for_status()
    return response.json()


def line(claim: dict[str, Any]) -> str:
    """Describe where a claim stands in one line."""
    payout = "" if claim["payout"] is None else f"${claim['payout']:,.2f}"
    decision = claim["decision"] or "no decision"
    return f"{claim['claim_id']}  {decision}  {payout}  {claim['status']}"


def work(claim_id: str) -> None:
    """Work one claim on a new thread and print where it ends up."""
    agent.run(claim_id, f"{claim_id}-{uuid.uuid4().hex[:8]}")
    print(line(get(f"/api/claims/{claim_id}")))


def main(args: list[str]) -> None:
    """Work the claim named in args, or else every waiting claim in queue order."""
    try:
        claim_ids = args or [
            c["claim_id"] for c in get("/api/claims") if c["status"] == "waiting"
        ]
        if not claim_ids:
            print("No claims are waiting.")
        for claim_id in claim_ids:
            work(claim_id)
    except httpx.ConnectError:
        sys.exit("The backend isn't running: start it with npm run dev")
    except httpx.HTTPStatusError as error:
        sys.exit(error.response.json()["detail"])
