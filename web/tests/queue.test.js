import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { canViewQueue, queueSnapshot, queueStats, filterQueue } from "../src/mocks/queueView.js";
const bundle = JSON.parse(readFileSync(new URL("../src/mocks/queue-fixtures.json", import.meta.url), "utf8"));
const scope = role => ({ facility: { id: bundle.facility_id, is_active: true }, membership: { id: "member", facility_id: bundle.facility_id, is_active: true, role } });
test("documented receptionist and doctor demo reads allowed", () => {
    assert.equal(canViewQueue(scope("RECEPTIONIST")), true);
    assert.equal(canViewQueue(scope("DOCTOR")), true);
});
test("unknown, missing and administrator roles denied by default", () => {
    for (const role of ["PATIENT", "FACILITY_ADMIN", "ASHA", undefined]) assert.equal(canViewQueue(scope(role)), false);
    assert.equal(canViewQueue(null), false);
});
test("inactive, expired and mismatched memberships denied", () => {
    const a = scope("RECEPTIONIST"); a.membership.is_active = false;
    const b = scope("DOCTOR"); b.membership.valid_until = "2026-01-01";
    const c = scope("DOCTOR"); c.membership.facility_id = "other";
    const d = scope("DOCTOR"); d.facility.is_active = false;
    for (const item of [a,b,c,d]) assert.equal(canViewQueue(item, "2026-12-31"), false);
});
test("cross-facility snapshot returns no demo data", () => assert.deepEqual(queueSnapshot(bundle, "other"), []));
test("counts derive from four illustrative records", () => assert.deepEqual(queueStats(queueSnapshot(bundle, bundle.facility_id)), { total: 4, waiting: 2, consultation: 1, completed: 1 }));
test("status filter does not reorder or mutate data", () => {
    const entries = queueSnapshot(bundle, bundle.facility_id);
    assert.deepEqual(filterQueue(entries, "WAITING").map(row => row.id), ["DEMO-A", "DEMO-D"]);
    assert.equal(filterQueue(entries, "ALL").length, 4);
    assert.equal(filterQueue(entries, "UNKNOWN").length, 0);
});
test("status values match the QueueEntry database states", () => {
    const entries = queueSnapshot(bundle, bundle.facility_id);
    for (const row of entries) {
        assert.ok(["WAITING", "CALLED", "IN_PROGRESS", "COMPLETED", "SKIPPED", "CANCELLED"].includes(row.status));
    }
});
test("snapshots are isolated and contain no official token or priority", () => {
    const entries = queueSnapshot(bundle, bundle.facility_id);
    for (const row of entries) assert.deepEqual(Object.keys(row).sort(), ["id", "label", "status"]);
    entries[0].status = "CHANGED";
    assert.equal(queueSnapshot(bundle, bundle.facility_id)[0].status, "WAITING");
});