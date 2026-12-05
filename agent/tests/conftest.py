import httpx
import pytest
from fastapi.testclient import TestClient

from agent import tools
from backend import db
from backend.main import app


@pytest.fixture(autouse=True)
def backend(tmp_path, monkeypatch):
    """Point the agent's own httpx client at the backend app, on a fresh database."""
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    db.seed()
    app_client = TestClient(app)

    def forward(request: httpx.Request) -> httpx.Response:
        response = app_client.request(
            request.method,
            str(request.url),
            content=request.content,
            headers=dict(request.headers),
        )
        return httpx.Response(
            response.status_code,
            headers=list(response.headers.items()),
            content=response.content,
        )

    monkeypatch.setattr(
        tools,
        "backend",
        lambda: httpx.Client(
            base_url="http://testserver", transport=httpx.MockTransport(forward)
        ),
    )
    return app_client
