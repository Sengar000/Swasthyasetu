import fixtures from "../mocks/auth-fixtures.json" with { type: "json" };
import { canViewQueue } from "../mocks/queueView.js";
import { mockDelay, mockError } from "./mockRequest.js";

// In-memory demo session; never a production authorization boundary.
const fixture = id => fixtures.find(item => item.id === id);
const copy = value => structuredClone(value);
let session = false;
let csrf = null;
let generation = 0;
let workingScope = null;

function failure(id) {
    const { status, body } = fixture(id).error;
    throw mockError(status, body.error.code, body.error.message, {
        fields: body.error.fields ?? {}, retryable: body.error.retryable ?? false,
        request_id: body.request_id
    });
}
function csrfFailure() {
    throw mockError(403, "DEMO_CSRF_INVALID", "Mock CSRF verification failed.");
}
function deny() {
    throw mockError(403, "DEMO_SCOPE_DENIED", "Access denied for this working membership.");
}
function assertSession() {
    if (!session) failure("P2-03");
}
function clearSession() {
    session = false;
    csrf = null;
    workingScope = null;
    generation += 1;
}
export async function getCsrf() {
    await mockDelay();
    csrf = fixture("P2-01").response.body.csrf_token;
    return { csrf_token: csrf };
}
export async function login(credentials, token) {
    await mockDelay();
    if (!csrf || token !== csrf) csrfFailure();
    const item = fixture("P2-02");
    const expected = item.request.body;
    if (credentials.username !== expected.username || credentials.password !== expected.password) failure("P2-02");
    const body = copy(item.response.body);
    session = true;
    csrf = body.csrf_token;
    workingScope = null;
    generation += 1;
    return body;
}
export async function getMe() {
    await mockDelay();
    assertSession();
    return copy(fixture("P2-03").response.body);
}
export async function getFacilities() {
    await mockDelay();
    assertSession();
    return copy(fixture("P2-05").response.body);
}
export async function logout() {
    const invalid = session && !csrf;
    // Invalidate immediately, before the simulated network delay.
    clearSession();
    await mockDelay();
    if (invalid) failure("P2-04");
}
function resolveMembership(facilityId, membershipId) {
    assertSession();
    if (!csrf) csrfFailure();
    const today = new Date().toISOString().slice(0, 10);
    const membership = fixture("P2-03").response.body.memberships.find(item =>
        item.id === membershipId && item.facility_id === facilityId && item.is_active === true &&
        (!item.valid_from || item.valid_from <= today) && (!item.valid_until || item.valid_until >= today));
    const facility = fixture("P2-05").response.body.results.find(item => item.id === facilityId && item.is_active === true);
    if (!membership || !facility) deny();
    return { membership, facility };
}
export function selectMockScope(facilityId, membershipId) {
    resolveMembership(facilityId, membershipId);
    workingScope = { facilityId, membershipId };
    generation += 1;
}
function assertMockMembership(facilityId, membershipId, isAllowed) {
    const scope = resolveMembership(facilityId, membershipId);
    if (!workingScope || workingScope.facilityId !== facilityId || workingScope.membershipId !== membershipId || !isAllowed(scope)) deny();
    return generation;
}
export function assertMockScope(facilityId, membershipId, capability) {
    return assertMockMembership(facilityId, membershipId, ({ membership }) => membership.capabilities?.includes(capability));
}
export function assertMockQueueScope(facilityId, membershipId) {
    return assertMockMembership(facilityId, membershipId, canViewQueue);
}