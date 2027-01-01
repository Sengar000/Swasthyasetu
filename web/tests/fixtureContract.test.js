import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const web = relative => JSON.parse(readFileSync(new URL(`../src/mocks/${relative}`, import.meta.url), "utf8"));
const sharedPhase2 = JSON.parse(readFileSync(new URL("../../backend/docs/api/fixtures/phase-2.json", import.meta.url), "utf8"));

test("React auth fixtures match shared Phase 2 examples", () => {
    const reactAuth = web("auth-fixtures.json");
    for (const id of ["P2-01", "P2-02", "P2-03", "P2-04", "P2-05"]) {
        const shared = sharedPhase2.find(item => item.id === id);
        const local = reactAuth.find(item => item.id === id);
        assert.ok(shared, `shared fixture ${id} is missing`);
        assert.deepEqual(local, shared, `auth fixture ${id} drifted from the shared contract`);
    }
});

test("React patient fixture matches the shared P2-07 example", () => {
    const shared = sharedPhase2.find(item => item.id === "P2-07");
    const local = web("patient-fixtures.json").search;
    assert.deepEqual(local, shared, "patient fixture drifted from P2-07");
});
