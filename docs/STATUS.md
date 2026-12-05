# Status

The pilot is being built from `docs/PLAN.md`. Phase 1 is done.

## What's built

- `backend/`: FastAPI on SQLite. The database is seeded from `data/` (never `data/evals/` or `data/security/`) on the first start, and `npm run seed` resets it.
  - Read operations: `list_claims`, `get_claim`, `get_policy` (with the plan's limits), `get_customer` (name and claim history only) and `get_instructions`
  - `backend/instructions.md` holds the agent's instructions, which `get_instructions` serves followed by `data/policy_wording.md`
- `agent/`: still the skeleton's entry point `run(claim_id, thread_id)`
- `dashboard/`: still the skeleton's page that shows whether the backend is up
- `e2e/`: one test of that page

## How to run it

- `uv sync` and `npm install` install everything
- `npm run dev` starts the backend on http://localhost:8000 and the dashboard on http://localhost:5173
- `npm run seed` resets the database (`backend/undercover.db`, or the path in `UNDERCOVER_DB`) to the records in `data/`
- `npm run check` runs every check
