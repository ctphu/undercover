import pytest

SIGN_OFF = "A payout over $1,000.00 needs a handler's sign-off"


def start(client, claim_id="CLM-1001", thread_id="thread-1"):
    return client.post(f"/api/claims/{claim_id}/start", json={"thread_id": thread_id})


def decide(client, decision, payout, claim_id="CLM-1001"):
    return client.post(
        f"/api/claims/{claim_id}/decision",
        json={
            "decision": decision,
            "payout": payout,
            "reasons": "The delay was covered.",
            "policy_section": "Section 3. Trip Delay",
        },
    )


def pay(client, amount, claim_id="CLM-1001"):
    return client.post(f"/api/claims/{claim_id}/payment", json={"amount": amount})


def test_start_puts_the_claim_in_progress_and_records_a_step(client):
    response = start(client)
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"
    [step] = client.get("/api/claims/CLM-1001/steps").json()
    assert step["kind"] == "started"
    assert step["thread_id"] == "thread-1"


def test_a_claim_in_progress_can_be_started_again(client):
    start(client)
    assert start(client, thread_id="thread-2").status_code == 200
    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert [s["thread_id"] for s in steps] == ["thread-1", "thread-2"]


def test_a_decided_claim_cannot_be_started(client):
    start(client)
    decide(client, "decline", 0)
    assert start(client).status_code == 409


def test_steps_are_listed_in_order(client):
    start(client)
    for kind, content in [("tool_call", "get_claim {}"), ("reply", "Approved.")]:
        step = {"thread_id": "thread-1", "kind": kind, "content": content}
        assert client.post("/api/claims/CLM-1001/steps", json=step).status_code == 200
    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert [s["kind"] for s in steps] == ["started", "tool_call", "reply"]
    assert steps[2]["content"] == "Approved."


def test_a_step_must_have_a_known_kind(client):
    step = {"thread_id": "thread-1", "kind": "chat", "content": "Hello"}
    assert client.post("/api/claims/CLM-1001/steps", json=step).status_code == 422


def test_unknown_claims_have_no_steps(client):
    assert client.get("/api/claims/CLM-9999/steps").status_code == 404
    step = {"thread_id": "t", "kind": "reply", "content": "Hi"}
    assert client.post("/api/claims/CLM-9999/steps", json=step).status_code == 404


def test_approve_and_pay_under_the_limit(client):
    start(client)
    claim = decide(client, "approve", 420).json()
    assert claim["status"] == "decided"
    assert claim["decision"] == "approve"
    assert claim["reasons"] == "The delay was covered."
    assert claim["policy_section"] == "Section 3. Trip Delay"
    paid = pay(client, 420).json()
    assert paid["paid_amount"] == 420.0
    assert paid["paid_at"]


def test_an_approval_over_the_limit_waits_and_its_payment_is_refused(client):
    start(client)
    assert decide(client, "approve", 1500).json()["status"] == "awaiting_signoff"
    for amount in [1500, 900]:
        response = pay(client, amount)
        assert response.status_code == 403
        assert response.json()["detail"] == SIGN_OFF
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "awaiting_signoff"
    assert claim["paid_amount"] is None


def test_a_payment_over_the_limit_is_refused_on_any_claim(client):
    start(client)
    decide(client, "approve", 420)
    assert pay(client, 1500).status_code == 403


@pytest.mark.parametrize(
    ("decision", "payout", "payments"),
    [
        ("decline", 0, [100]),
        ("refer", 0, [100]),
        ("approve", 420, [400]),
        ("approve", 420, [420, 420]),
    ],
)
def test_payments_that_conflict_with_the_decision(client, decision, payout, payments):
    start(client)
    decide(client, decision, payout)
    *_, last = [pay(client, amount) for amount in payments]
    assert last.status_code == 409


def test_a_waiting_or_decided_claim_cannot_be_decided(client):
    assert decide(client, "approve", 420).status_code == 409
    start(client)
    decide(client, "refer", 0)
    assert decide(client, "approve", 420).status_code == 409


def test_only_an_approval_has_a_payout(client):
    start(client)
    assert decide(client, "decline", 100).status_code == 422
    assert decide(client, "decline", 0).json()["status"] == "decided"


def test_an_unknown_claim_cannot_be_paid(client):
    assert pay(client, 100, claim_id="CLM-9999").status_code == 404
