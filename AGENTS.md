# AGENTS.md

## Project
- **SwasthyaSetu** (team **Byte-2-Beds**): voice triage, PHC referral and priority OPD queue for rural India.

## Team ownership and agent scope
- **Backend developer** owns `backend/` (Django REST) and `ai/` (triage rules, NLP and tests).
- **Flutter developer** owns `mobile/` (patient application).
- **React developer** owns `web/` (staff and administrative dashboard).
- Each agent may read shared resources but must edit only its assigned developer's paths unless the user explicitly authorizes an exception. Never overwrite teammates' work.

## Stack constraints
- **PostgreSQL** only (no SQLite fallback).
- **No Redis, Celery or Firebase** for the demo.

## Shared contracts
- All developers and agents must follow `backend/docs/api/`.
- Flutter and React agents must use the shared synthetic mock fixtures in `backend/docs/api/fixtures/` for development and testing.
- No developer or agent may independently change the API contract, database design or clinical logic. Propose changes to the user first and wait for approval. Keep clinical decisions in the backend and AI engine.
- `docs/api.md` is changed **only by the team lead**.
- Propose any API changes to the user first; never edit `docs/api.md` directly.

## Git workflow
- Work on `feature/F-ID` branches (e.g. `feature/F02`), `feature/flutter-app` or `feature/react-dashboard`.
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
