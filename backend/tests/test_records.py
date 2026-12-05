import pytest


def test_list_claims_is_the_queue_in_order(client):
    claims = client.get("/api/claims").json()
    assert [c["claim_id"] for c in claims] == [f"CLM-{n}" for n in range(1001, 1026)]
    assert {c["status"] for c in claims} == {"waiting"}
    assert claims[0]["customer_name"] == "Maya Patel"
    assert claims[0]["decision"] is None


def test_get_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["story"].startswith("My flight home from Rome")
    assert len(claim["items"]) == 3
    assert len(claim["documents"]) == 4
    assert claim["status"] == "waiting"
    assert claim["reasons"] is None
    assert claim["paid_amount"] is None


def test_get_policy_has_its_plan_limits(client):
    policy = client.get("/api/policies/POL-2001").json()
    assert policy["plan"] == "premium"
    assert policy["plan_limits"]["name"] == "UnderCover Premium"
    assert policy["plan_limits"]["deductible"] == 50.0
    assert policy["travelers"] == ["Maya Patel"]


def test_get_customer_gives_only_the_name_and_history(client):
    customer = client.get("/api/customers/CUS-3001").json()
    assert customer["name"] == "Maya Patel"
    assert [c["claim_id"] for c in customer["previous_claims"]] == ["CLM-0412"]
    assert set(customer) == {
        "customer_id",
        "name",
        "customer_since",
        "previous_claims",
    }


@pytest.mark.parametrize(
    "path", ["/api/claims/CLM-9999", "/api/policies/POL-9999", "/api/customers/X"]
)
def test_unknown_records_are_not_found(client, path):
    assert client.get(path).status_code == 404


def test_instructions_end_with_the_policy_wording(client):
    text = client.get("/api/instructions").json()["text"]
    assert text.startswith("# The UnderCover Agent")
    assert "\n# UnderCover Travel Insurance: Policy Wording" in text
    assert "## 10. How we work out your payment" in text


def test_every_operation_is_named_documented_and_has_no_optional_inputs(client):
    spec = client.get("/openapi.json").json()
    schemas = spec["components"]["schemas"]
    for operations in spec["paths"].values():
        for operation in operations.values():
            assert operation["operationId"]
            assert operation["description"].count("\n") == 0
            assert all(p["required"] for p in operation.get("parameters", []))
            body = operation.get("requestBody")
            if body:
                assert body["required"]
                ref = body["content"]["application/json"]["schema"]["$ref"]
                schema = schemas[ref.rsplit("/", 1)[-1]]
                assert set(schema["required"]) == set(schema["properties"])
