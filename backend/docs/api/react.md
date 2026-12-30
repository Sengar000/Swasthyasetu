# React integration

[Overview](README.md) · [Authorization](authentication.md) · [Core](phase-2.md) · [Triage](phase-3.md) · [Later workflows](provisional.md)

Use a same-origin development proxy and pilot origin. Centralize cookie credentials, CSRF header rotation and facility/membership headers. Never put tokens or patient charts in localStorage. Call P2-01/02/03 on sign-in and P2-03 on restoration. Select one context with P2-05. P2-06 is restricted. On role switch cancel in-flight requests, clear prior caches and ignore late responses. P2-04 invalidates the session. Handle 401 by clearing sensitive screens and 403 by checking permissions or CSRF, without retry loops.

- Reception uses P2-07 before P2-08. Verify possible duplicates with the patient. Use P2-09/10 with ETags. On 412 show current values and require a deliberate resubmission. Use P2-11/12 before P2-13/14. Disable held processing immediately.
- Supervised intake uses P3-01/02 and P3-03/04, then P3-05/07/08/10. Do not persist voice, transcripts or read-back audio in browser storage, service worker caches, metrics or crash reports.
- Doctors use P3-05/06 to compare original and confirmed revisions and P3-09 for reasoned overrides. Show engine and effective priorities separately with draft status. On 409 refresh history. Never retry a clinical action silently.
- Later staff dashboards poll alerts every 5 seconds, queues every 5–10 seconds, referrals every 15 seconds, availability every 30 seconds and aggregate/stock data every 60–120 seconds. Avoid overlapping requests and honor Retry-After. Mark stale data. Polling is not guaranteed emergency dispatch.

Test role denial, cross-site object hiding, stale ETags, shared-screen clearing, server outage and scope changes against [synthetic examples](fixtures/edges.json).
