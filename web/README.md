# SwasthyaSetu — Staff Portal

React + Vite frontend for a local healthcare staff workflow demonstration. The application runs entirely with synthetic data and an in-memory mock service layer. It does not require a running Django server or database for this milestone.

## Getting started

Use a Node.js version supported by the repository's installed Vite and ESLint packages, npm, and Git. From the repository root:

```sh
cd web
npm ci
npm run dev
```

Open the URL printed by Vite (normally `http://localhost:5173`).

## Demo workflow

1. Sign in with the synthetic fixture username `demo_reception` and password `<placeholder>` (including the angle brackets). Never enter real credentials.
2. Select Synthetic PHC (`TEST-01`) and its receptionist membership.
3. Open Dashboard to view the selected facility, staff role and available actions.
4. Open Patients. Search using `TEST-01-0001`, or full name `Synthetic Patient A` and village `Test Village`. The matching result is a masked, read-only possible duplicate; it does not confirm patient identity. Name-only searches are rejected. An unknown patient number returns no matches.
5. Open OPD Queue. The demo contains four entries: two waiting, one in consultation and one completed. Use the status filter and refresh control. Polling is configured for ten-second intervals. Display order is illustrative, not an official call order.
6. Change facility or sign out. Mock authentication is held in memory; reloading the page clears the session.

## Commands

```sh
npm test
npm run lint
npm run build
npm run preview -- --host 127.0.0.1 --port 4173 --strictPort
```

The last command serves the compiled build locally at `http://127.0.0.1:4173`. Vite preview is for local verification, not production hosting.

## Structure

```text
src/
  components/common/  Reusable interface components
  context/            Authentication state and provider
  hooks/              Authentication hook
  layouts/            Staff dashboard shell
  mocks/              Synthetic fixtures and pure mock operations
  pages/              Login, facility selection, dashboard, patients and OPD
  routes/             Application routing and access guards
  services/           Authentication, patient, queue and shared mock request layer
  styles/             Shared and page-specific CSS
 tests/               Node unit and mock-service integration tests
```

## API contracts and scope

- Shared contract references: `../backend/docs/api/react.md`, `authentication.md`, `phase-2.md` and `provisional.md` in the same API documentation directory.
- Authentication and patient search use synthetic examples copied from the shared backend fixtures. Patient search follows P2-07 (`POST /api/v1/patients/search/`).
- The queue listing (`GET /api/v1/queues/entries/`) is provisional. Its demo response schema and statuses are illustrative; there is no live queue connection, official token generation, clinical prioritization, call-next operation or queue mutation.
- The mock layer checks session state, selected facility and membership and rejects stale reads after context changes or logout. Client-side checks are not production authorization. Real Django sessions, CSRF headers, same-origin integration, server-side permissions and clinical workflows require separate implementation and testing.
- Never use real patient records in this demo. Do not store patient charts or authentication tokens in browser storage.

## Verification and handoff

The Phase 9 local implementation reported 22 passing tests (7 patient search, 7 queue, 8 service integration), passing ESLint and a successful production build. A local production-preview demonstration was also recorded. Repeat the checks above after changes. Before release, manually verify invalid credentials, logout and protected-route redirection, narrow-screen layout, queue filters and refresh/polling behavior.

Development branch: `feature/react-dashboard`; intended review target: `dev`. Keep changes scoped to `web/`. Do not commit generated `dist/` or `node_modules/` files. Push or merge only with team authorization.
