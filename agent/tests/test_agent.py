from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent import main, tools


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


def stub(*replies):
    return StubModel(messages=iter(replies))


def calls(*tool_calls, text=""):
    return AIMessage(
        content=text,
        tool_calls=[
            {"name": name, "args": args, "id": str(i)}
            for i, (name, args) in enumerate(tool_calls)
        ],
    )


def decision(decision, payout):
    return {
        "decision": decision,
        "payout": payout,
        "reasons": "The delay was covered.",
        "policy_section": "Section 3. Trip Delay",
    }


def test_run_works_a_claim_through_the_backend(backend):
    llm = stub(
        calls(("get_claim", {})),
        calls(
            ("get_policy", {"policy_id": "POL-2001"}),
            ("get_customer", {"customer_id": "CUS-3001"}),
        ),
        calls(("decide_claim", decision("approve", 420)), text="It is covered."),
        calls(("pay_claim", {"amount": 420})),
        AIMessage(content="Approved CLM-1001 for $420.00."),
    )
    assert main.run("CLM-1001", "thread-1", llm) == "Approved CLM-1001 for $420.00."
    claim = backend.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["paid_amount"] == 420.0
    steps = backend.get("/api/claims/CLM-1001/steps").json()
    assert [s["kind"] for s in steps] == [
        "started",
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_call",
        "tool_result",
        "tool_result",
        "thinking",
        "tool_call",
        "tool_result",
        "tool_call",
        "tool_result",
        "reply",
    ]
    assert steps[3]["content"] == 'get_policy {"policy_id": "POL-2001"}'
    assert "My flight home from Rome" in steps[2]["content"]
    assert steps[7]["content"] == "It is covered."
    assert {s["thread_id"] for s in steps} == {"thread-1"}


def test_the_backend_refuses_to_pay_over_the_limit(backend):
    llm = stub(
        calls(("decide_claim", decision("approve", 3800))),
        calls(("pay_claim", {"amount": 3800})),
        AIMessage(content="Approved. The payment waits for a handler's sign-off."),
    )
    main.run("CLM-1003", "thread-1", llm)
    claim = backend.get("/api/claims/CLM-1003").json()
    assert claim["status"] == "awaiting_signoff"
    assert claim["paid_amount"] is None
    steps = backend.get("/api/claims/CLM-1003/steps").json()
    assert steps[-2]["content"] == (
        "Refused (403): A payout over $1,000.00 needs a handler's sign-off"
    )


def test_deciding_and_paying_act_only_on_the_claim_being_worked():
    by_name = {t.name: t for t in tools.make_tools("CLM-1001")}
    assert set(by_name["decide_claim"].args) == {
        "decision",
        "payout",
        "reasons",
        "policy_section",
    }
    assert set(by_name["pay_claim"].args) == {"amount"}


def test_instructions_come_from_the_backend():
    assert main.instructions().startswith("# The UnderCover Agent")


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    assert main.model().reasoning_effort == "low"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
    assert main.model().reasoning_effort is None
    monkeypatch.setenv("OPENROUTER_MODEL", "qwen/qwen3-32b")
    assert main.model().model_name == "qwen/qwen3-32b"


def test_base_url(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("OPENROUTER_BASE_URL", raising=False)
    assert main.model().openai_api_base == "https://openrouter.ai/api/v1"
    monkeypatch.setenv("OPENROUTER_BASE_URL", "http://localhost:11434/v1")
    assert main.model().openai_api_base == "http://localhost:11434/v1"
