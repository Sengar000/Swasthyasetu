import bundle from "../mocks/patient-fixtures.json" with { type: "json" };
import { searchFixture } from "../mocks/patientSearch.js";
import { assertMockScope } from "./authService.js";
import { scopedRead } from "./mockRequest.js";

// Simulates the documented duplicate-search POST. No actual HTTP.
export async function searchPatients(criteria, scope) {
    const facilityId = scope?.facility?.id;
    const membershipId = scope?.membership?.id;
    const query = structuredClone(criteria);
    return scopedRead({
        authorize: () => assertMockScope(facilityId, membershipId, "patient.search"),
        execute: () => searchFixture(bundle, query),
        latency: 300
    });
}