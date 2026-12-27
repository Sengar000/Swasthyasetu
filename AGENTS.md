# AGENTS.md

## Project
- **SwasthyaSetu** (team **Byte-2-Beds**): voice triage, PHC referral and priority OPD queue for rural India.

## Monorepo layout
- `backend/` — Django REST
- `ai/` — triage rules, NLP, tests
- `web/`
- `mobile/`
- `docs/`
- **Scope: own and edit `backend/` and `ai/` only.** Do not overwrite teammates' work or edit other folders unless explicitly asked.

## Stack constraints
- **PostgreSQL** (SQLite fallback for local runs).
- **No Redis, Celery or Firebase** for the demo.

## API docs
- `docs/api.md` is changed **only by the team lead**.
- Propose any API changes to the user first; never edit `docs/api.md` directly.

## Git workflow
- Work on feature branches named `feature/F-ID` (e.g. `feature/F02`).
- Merge into `dev` only. **Never merge into `main`.**
- **Never push unless the user asks.**

## Data & security
- Use **fake patient data only**.
- **Never store raw voice** recordings/data.
- Keep secrets/keys in `.env`; `.env` must be listed in `.gitignore`.

## Working style
- Keep code **simple and commented**.
- Do **one phase at a time**.
- Run tests after changes and tell the user how to verify/check the result.
