import runpy
from pathlib import Path

from fastapi.testclient import TestClient

from backend import db
from backend.main import app


def test_seed_reads_only_the_queue_records(monkeypatch):
    opened = []
    read_text = Path.read_text

    def recording_read_text(path, *args, **kwargs):
        opened.append(path)
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", recording_read_text)
    db.seed()
    assert {p.parent for p in opened} == {db.DATA}
    assert {p.name for p in opened} == {
        "claims.json",
        "policies.json",
        "customers.json",
        "plans.json",
    }


def test_seed_resets_the_database():
    with db.connect() as conn:
        conn.execute("UPDATE claims SET status = 'decided'")
    db.seed()
    with db.connect() as conn:
        statuses = {row[0] for row in conn.execute("SELECT status FROM claims")}
    assert statuses == {"waiting"}


def test_seed_command(capsys):
    runpy.run_module("backend.seed", run_name="__main__")
    assert "Seeded" in capsys.readouterr().out


def test_first_start_seeds_the_database(tmp_path, monkeypatch):
    path = tmp_path / "new.db"
    monkeypatch.setenv("UNDERCOVER_DB", str(path))
    with TestClient(app) as client:
        assert len(client.get("/api/claims").json()) == 25
    assert path.exists()
