"""The UnderCover Agent."""

import json
import os
from collections.abc import Iterator
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent import tools

load_dotenv(override=True)

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"


def model() -> ChatOpenAI:
    """Return the model in OPENROUTER_MODEL or MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("OPENROUTER_MODEL") or os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=os.getenv("OPENROUTER_BASE_URL") or DEFAULT_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def post(path: str, body: dict[str, Any]) -> None:
    """Send something to the backend."""
    with tools.backend() as client:
        client.post(path, json=body).raise_for_status()


def instructions() -> str:
    """Fetch the agent's instructions, with the policy wording, from the backend."""
    with tools.backend() as client:
        response = client.get("/api/instructions")
    response.raise_for_status()
    return response.json()["text"]


def steps(message: BaseMessage) -> list[tuple[str, str]]:
    """Turn one message of the agent's run into the steps a handler sees."""
    if not isinstance(message, AIMessage):
        return [("tool_result", message.text)]
    found = []
    if message.text:
        found.append(("thinking" if message.tool_calls else "reply", message.text))
    for call in message.tool_calls:
        found.append(("tool_call", f"{call['name']} {json.dumps(call['args'])}"))
    return found


def messages(agent: Any, claim_id: str, thread_id: str) -> Iterator[BaseMessage]:
    """Run the agent on a claim and yield each new message as it comes."""
    for update in agent.stream(
        {"messages": [{"role": "user", "content": f"Please decide claim {claim_id}."}]},
        config={"configurable": {"thread_id": thread_id}},
        stream_mode="updates",
    ):
        for value in update.values():
            yield from value["messages"]


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Work one claim, record each step, and return the final reply."""
    post(f"/api/claims/{claim_id}/start", {"thread_id": thread_id})
    agent = create_agent(
        llm or model(), tools=tools.make_tools(claim_id), system_prompt=instructions()
    )
    reply = ""
    for message in messages(agent, claim_id, thread_id):
        for kind, content in steps(message):
            step = {"thread_id": thread_id, "kind": kind, "content": content}
            post(f"/api/claims/{claim_id}/steps", step)
            reply = content if kind == "reply" else reply
    return reply
