# Flutter integration

[Overview](README.md) · [Session rules](authentication.md) · [Core](phase-2.md) · [Triage](phase-3.md) · [Later workflows](provisional.md)

## First compatibility gate

Run this spike before building dependent screens. Use a synthetic account, controlled HTTPS test host or approved emulator/USB forwarding. A phone's loopback is not the PC. Keep PostgreSQL private. Start with an empty cookie jar.

1. GET P2-01. Verify cookie capture and masked token handling. POST P2-02 with cookies and X-CSRFToken. For native HTTPS requests send the configured trusted API origin where required by Django CSRF checks. Never accept a caller-selected origin or disable CSRF.
2. Verify session cookie and rotated token survive P2-03 and a protected POST, including multipart. Confirm a missing or stale CSRF token fails with 403. Expire the session and verify 401, reauthentication and restoration of authorized scope only.
3. Exercise restart with platform-protected session storage, logout P2-04, immediate shared-screen clearing and server invalidation. Switch users and facilities. Confirm no prior patient data or pending work is exposed. Record device, OS and pass/fail without secrets. This test is pending implementation.

## Screen flow

Show local emergency options before login and offline. Use P3-01/02 or bundled reviewed assets. For anonymous assistance keep drafts in memory until staff supervision. P2-03/05 select scope, P2-07/08 are staff only, P2-09/10 handle profile, P2-11/12 consent and P2-13/14 visit. P3-03/04 generate intake, P3-05/07 clarify, P3-10 speaks approved wording and P3-08 confirms. Display provisional and clinically unvalidated states. Never turn a provider error into a normal finding.

Stream microphone input from memory only. Avoid file-backed recorder and HTTP plugins. Disable caches, dumps, body logs and automatic retransmission. Offer visual and ASHA alternatives. Lock the protected structured outbox per user and facility on logout. Preserve original IDs through retries, show 72-hour review flags and reconcile before clearing. Never issue an offline OPD number.
