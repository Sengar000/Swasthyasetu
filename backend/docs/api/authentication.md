# Authentication and authorization

[Overview](README.md) · [Phase 2 operations](phase-2.md) · [Shared standards](standards.md)

Django User, Group, Permission and PostgreSQL-backed sessions serve both clients. This keeps server revocation and avoids JWT refresh infrastructure. Provision users, verified patient links, facilities and memberships through restricted administration for the prototype. No public signup, phone-only linkage or role assignment.

1. Bootstrap with P2-01. Retain CSRF cookie and masked token. Send X-CSRFToken on every unsafe method including login, search, multipart and logout. Explicitly protect login before authentication. Require trusted origin checks and HTTPS on pilot devices. Do not disable CSRF for native clients.
2. P2-02 rotates session and CSRF. Store the replacement, then P2-03 restores permitted contexts. Require HttpOnly session cookies, Secure on HTTPS and same-site Lax defaults. No wildcard credentialed origins. Demo inactivity targets are 30 minutes for staff and 60 for patients with a 12-hour absolute maximum. The login expires_at is the current deadline. Revalidate account and membership on each operation.
3. P2-04 invalidates server session. Clear displayed data and local credentials, lock pending outbox records for authorized recovery. On 401 require sign-in. On CSRF failure rebootstrap, check session and require confirmation before replaying a write.

## Access labels in the contract

Public bypasses session only for the named operation. Session means authenticated user. Scope always means session plus X-Facility-ID and for staff X-Membership-ID. Facility discovery and auth/me derive scope from the session. Never accept facility headers as proof. Validate membership user, role, active facility and validity dates. Roles are alternatives subject to capability and object checks.

| Role | Boundary |
|---|---|
| P | Patient with verified link to this facility-local record, own permitted fields only |
| A | ASHA. Until Phase 5, supervised at the facility only. After assignment rollout check active area, case and dates. |
| R | Receptionist, registration and queue. Assisted clinical access only in current witnessed intake. |
| D | Doctor with care relationship or authorized facility duty. Only role for overrides. |
| PH | Pharmacist, authorized inventory only |
| FA | Facility administrator. Operational scope. Restricted functions require explicit capability. |
| C | CMO. Assigned facility aggregates and authorized escalations only. |
| SA | Platform administrator. No implicit chart access. Scoped staff administration requires explicit grant. |

For supervised-A the supervising R or D authenticates and performs the action under their own membership. Record the assisting ASHA membership in assisted_by_id on encounters when verified and in allowlisted audit metadata for other actions. No password sharing, delegation by header or autonomous ASHA directory access. Require a currently verified assistant selection by the supervisor through approved administration before attributing assistance. Until such a selection is supported record STAFF_ASSISTED only. ASHA_ASSISTED is reserved for verified attribution. The respondent is distinct from the recorder.

Apply scope to search, joins, exports, downloads and foreign keys. Forbid role union. Return 404 for hidden objects and 403 for disallowed actions on visible objects. Check effective purpose-specific consent before each use. Separate administrator privileges from clinical review.

## Guests and emergency assistance

No account or phone is required for staff-assisted care. Guests may prepare a temporary in-memory form. Authorized staff verify the person and applicable consent and enter durable records. No anonymous search, intake writes, queue lookup or alert writes. Clear the shared screen on exit.

Make qualified-review-approved guidance and calling options available before sign-in, offline, without consent capture or registration. Never imply help was dispatched without confirmation. A staff member can raise a manual emergency alert without an encounter. Do not wait for triage, a token or provider connectivity.
