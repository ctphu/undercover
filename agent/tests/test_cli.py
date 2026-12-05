import runpy
import sys

import httpx
import pytest

from agent import cli, tools


@pytest.fixture
def worked(backend, monkeypatch):
    """Stand in for the agent: start each claim and decline it."""
    claims = []

    def run(claim_id, thread_id):
        claims.append((claim_id, thread_id))
        backend.post(f"/api/claims/{claim_id}/start", json={"thread_id": thread_id})
        backend.post(
            f"/api/claims/{claim_id}/decision",
            json={
                "decision": "decline",
                "payout": 0,
                "reasons": "Not covered.",
                "policy_section": "Section 9. General exclusions",
            },
        )
        return "Declined."

    monkeypatch.setattr(cli.agent, "run", run)
    return claims


def test_works_one_claim(worked, capsys):
    cli.main(["CLM-1005"])
    [(claim_id, thread_id)] = worked
    assert claim_id == "CLM-1005"
    assert thread_id.startswith("CLM-1005-")
    assert capsys.readouterr().out == "CLM-1005  decline  $0.00  decided\n"


def test_works_the_waiting_claims_in_queue_order(worked, backend, capsys):
    backend.post("/api/claims/CLM-1002/start", json={"thread_id": "elsewhere"})
    cli.main([])
    expected = ["CLM-1001", *[f"CLM-{n}" for n in range(1003, 1026)]]
    assert [claim_id for claim_id, _ in worked] == expected
    assert len(capsys.readouterr().out.splitlines()) == len(expected)
    cli.main([])
    assert capsys.readouterr().out == "No claims are waiting.\n"


def test_describes_a_claim_without_a_decision():
    claim = {
        "claim_id": "CLM-1001",
        "decision": None,
        "payout": None,
        "status": "in_progress",
    }
    assert cli.line(claim) == "CLM-1001  no decision    in_progress"


def test_reports_a_refusal_from_the_backend():
    with pytest.raises(SystemExit, match="No claim CLM-9999"):
        cli.main(["CLM-9999"])


def test_reports_that_the_backend_is_down(monkeypatch):
    unreachable = httpx.Client(base_url="http://127.0.0.1:9")
    monkeypatch.setattr(tools, "backend", lambda: unreachable)
    monkeypatch.setattr(sys, "argv", ["agent"])
    with pytest.raises(SystemExit, match="The backend isn't running"):
        runpy.run_module("agent", run_name="__main__")
