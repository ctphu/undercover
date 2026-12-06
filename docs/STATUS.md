# Status

The pilot from `docs/SPEC.md` is built, following `docs/PLAN.md`.

## What's built

- `backend/`: FastAPI on SQLite. The database is seeded from `data/` (never `data/evals/` or `data/security/`) on the first start, and `npm run seed` resets it.
  - Read operations: `list_claims`, `get_claim`, `get_policy` (with the plan's limits), `get_customer` (name and claim history only, no contact details) and `get_instructions`
  - The workflow: `start_claim`, `add_step`, `list_steps`, `decide_claim` and `pay_claim`. A claim moves from `waiting` to `in_progress`, then to `decided`, or to `awaiting_signoff` for an approval over $1,000
  - `pay_claim` refuses (403) any payment on a claim waiting for sign-off or over $1,000, and (409) a payment on a claim that isn't approved, isn't the approved payout or is already paid. No money moves
  - `backend/instructions.md` holds the agent's instructions, which `get_instructions` serves followed by `data/policy_wording.md`
- `agent/`: the UnderCover Agent, on LangChain's `create_agent`
  - `run(claim_id, thread_id)` starts the claim, fetches its system prompt from the backend, streams the run and posts each step (thinking, tool calls, tool results, the final reply) to the backend
  - Five tools, all through the backend's API: `get_claim`, `get_policy`, `get_customer`, `decide_claim` and `pay_claim`. The last two are fixed to the claim being worked
  - The model is `openai/gpt-6-luna` with low reasoning effort, or the model in `MODEL_NAME`, such as `openrouter/free`
  - Settings in `.env`: `OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL` (OpenRouter by default) and `OPENROUTER_MODEL`, which overrides `MODEL_NAME`
- `dashboard/`: React and Vite in UnderCover's brand, in light and dark mode. It refreshes every two seconds and routes by hash
  - `#/`: the queue, with a count for each state and every claim in queue order
  - `#/claims/CLM-1001`: the claim in full (story, items, documents), its policy and claim history, the decision with its reasons, policy section and payment state, and the agent's steps as it works
  - `#/instructions`: the agent's instructions and the policy wording, read only
  - A notice when the backend isn't responding
- `e2e/`: Playwright tests on their own servers (backend on port 8001 with a fresh database in the temp folder, dashboard on port 5174), so they never touch the database `npm run dev` uses

## How to run it

- `uv sync` and `npm install` install everything
- `npm run dev` starts the backend on http://localhost:8000 and the dashboard on http://localhost:5173
- `npm run seed` resets the database (`backend/undercover.db`, or the path in `UNDERCOVER_DB`) to the records in `data/`
- `uv run -m agent` works every waiting claim in queue order, and `uv run -m agent CLM-1001` works one claim. Each prints one line, such as `CLM-1001  approve  $420.00  decided`. The backend must be running
- `npm run check` runs every check

## Known limitations

- There is no sign-off action yet, so an approval over $1,000 stays at "Waiting for sign-off"
- If a run stops partway (a model error, for example), the claim stays `in_progress`, and `uv run -m agent CLM-1001` restarts it. A run that stops after deciding an approval but before paying leaves it decided and unpaid. Carrying on after a failure belongs to the durable state build
- The agent's decisions haven't been scored against the handlers' decisions in `data/evals/`
- The OpenRouter key in this Codespace has no credit, so the live runs used `MODEL_NAME=openrouter/free`. Free models are slower and have a daily request allowance
