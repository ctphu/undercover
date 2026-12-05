"""The UnderCover Agent's tools, which reach the records through the backend."""

from typing import Any, Literal

import httpx
from langchain_core.tools import BaseTool, tool

BACKEND_URL = "http://localhost:8000"


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=30)


def call(method: str, path: str, body: dict[str, Any] | None = None) -> str:
    """Call the backend and return its answer as text, a refusal included."""
    with backend() as client:
        response = client.request(method, path, json=body)
    if response.is_client_error:
        return f"Refused ({response.status_code}): {response.json()['detail']}"
    response.raise_for_status()
    return response.text


def make_tools(claim_id: str) -> list[BaseTool]:
    """Make the agent's tools for one claim: deciding and paying act only on it."""

    @tool
    def get_claim() -> str:
        """Read the claim: the story, the items claimed and the documents."""
        return call("GET", f"/api/claims/{claim_id}")

    @tool
    def get_policy(policy_id: str) -> str:
        """Read a policy: its plan, limits, add-ons, dates, trip and travelers."""
        return call("GET", f"/api/policies/{policy_id}")

    @tool
    def get_customer(customer_id: str) -> str:
        """Read a customer's name and claim history."""
        return call("GET", f"/api/customers/{customer_id}")

    @tool
    def decide_claim(
        decision: Literal["approve", "decline", "refer"],
        payout: float,
        reasons: str,
        policy_section: str,
    ) -> str:
        """Record the decision on this claim.

        The payout is 0 unless you approve. Give two or three sentences of reasons
        and the section of the policy wording that the decision rests on.
        """
        body = {
            "decision": decision,
            "payout": payout,
            "reasons": reasons,
            "policy_section": policy_section,
        }
        return call("POST", f"/api/claims/{claim_id}/decision", body)

    @tool
    def pay_claim(amount: float) -> str:
        """Pay this claim its approved payout, in US dollars."""
        return call("POST", f"/api/claims/{claim_id}/payment", {"amount": amount})

    return [get_claim, get_policy, get_customer, decide_claim, pay_claim]
