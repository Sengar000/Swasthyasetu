import test from "node:test";
import assert from "node:assert/strict";
import fixtures from "../src/mocks/auth-fixtures.json" with { type: "json" };
import patients from "../src/mocks/patient-fixtures.json" with { type: "json" };
import * as auth from "../src/services/authService.js";
import { searchPatients } from "../src/services/patientService.js";
import { getQueue } from "../src/services/queueService.js";
import { MOCK_API_MODE } from "../src/services/mockRequest.js";

const get = id => fixtures.find(item => item.id === id);
const credentials = get("P2-02").request.body;
const query = patients.search.request.body;
const facility = get("P2-05").response.body.results.find(item => item.code === "TEST-01");
const membership = get("P2-03").response.body.memberships.find(item => item.facility_id === facility.id && item.role === "RECEPTIONIST");
const scope = { facility, membership };
async function signIn(select = true) {
    const { csrf_token } = await auth.getCsrf();
    await auth.login(credentials, csrf_token);
    if (select) auth.selectMockScope(facility.id, membership.id);
}
test.afterEach(async () => { await auth.logout(); });
test("mock-only transport rejects unauthenticated reads", async () => {
    assert.equal(MOCK_API_MODE, "local-fixtures");
    await assert.rejects(searchPatients(query, scope), { status: 401 });
    await assert.rejects(getQueue(scope), { status: 401 });
});
test("invalid CSRF and invalid login do not establish a session", async () => {
    const { csrf_token } = await auth.getCsrf();
    await assert.rejects(auth.login(credentials, "invalid-token"), { status: 403 });
    await assert.rejects(auth.login({ ...credentials, password: "wrong-demo-password" }, csrf_token), { code: get("P2-02").error.body.error.code });
    await assert.rejects(auth.getMe(), { status: 401 });
});
test("authenticated but unselected context cannot read patients or queue", async () => {
    await signIn(false);
    await assert.rejects(searchPatients(query, scope), { status: 403 });
    await assert.rejects(getQueue(scope), { status: 403 });
});
test("selected context retrieves both fixture-backed services", async () => {
    await signIn();
    const [result, queue] = await Promise.all([searchPatients(query, scope), getQueue(scope)]);
    assert.deepEqual(result, patients.search.response.body);
    assert.equal(queue.entries.length, 4);
    assert.ok(Number.isFinite(Date.parse(queue.fetchedAt)));
});
test("forged membership, facility and capabilities cannot grant access", async () => {
    await signIn();
    const otherFacility = { ...scope, facility: { ...facility, id: "other" } };
    const otherMember = { ...scope, membership: { ...membership, id: "other", role: "DOCTOR" } };
    await assert.rejects(getQueue(otherFacility), { status: 403 });
    await assert.rejects(searchPatients(query, otherMember), { status: 403 });
    assert.throws(() => auth.assertMockScope(facility.id, membership.id, "demo.not_granted"), { status: 403 });
});
test("broad search retains documented error code", async () => {
    await signIn();
    await assert.rejects(searchPatients({ full_name: query.full_name }, scope), { status: 400, code: "SEARCH_TOO_BROAD" });
});
test("reselection invalidates in-flight patient and queue reads", async () => {
    await signIn();
    const pending = Promise.all([assert.rejects(searchPatients(query, scope), { code: "DEMO_CONTEXT_CHANGED" }), assert.rejects(getQueue(scope), { code: "DEMO_CONTEXT_CHANGED" })]);
    auth.selectMockScope(facility.id, membership.id);
    await pending;
    assert.equal((await getQueue(scope)).entries.length, 4);
});
test("logout invalidates in-flight and subsequent reads", async () => {
    await signIn();
    const pending = Promise.all([assert.rejects(searchPatients(query, scope), { status: 401 }), assert.rejects(getQueue(scope), { status: 401 })]);
    await auth.logout();
    await pending;
    await assert.rejects(auth.getMe(), { status: 401 });
    await assert.rejects(getQueue(scope), { status: 401 });
});