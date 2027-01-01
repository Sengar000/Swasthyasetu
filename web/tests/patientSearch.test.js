import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { searchFixture } from "../src/mocks/patientSearch.js";
const bundle = JSON.parse(readFileSync(new URL("../src/mocks/patient-fixtures.json", import.meta.url), "utf8"));
const match = bundle.search.response.body.results[0];
test("documented fixture request returns masked response", () => {
    assert.deepEqual(searchFixture(bundle, bundle.search.request.body), bundle.search.response.body);
});
test("exact patient number returns record", () => {
    assert.equal(searchFixture(bundle, { patient_number: match.patient_number }).results[0].id, match.id);
});
test("name and DOB return known fixture record", () => {
    assert.equal(searchFixture(bundle, { full_name: match.full_name, date_of_birth: bundle.date_of_birth }).results.length, 1);
});
test("name alone and empty query are too broad", () => {
    for (const criteria of [{}, { full_name: match.full_name }]) {
        assert.throws(() => searchFixture(bundle, criteria), { code: "SEARCH_TOO_BROAD" });
    }
});
test("no matching number and no known phone return empty results", () => {
    for (const criteria of [{ patient_number: "NO-MATCH" }, { phone: "0000000000" }]) {
        assert.deepEqual(searchFixture(bundle, criteria).results, []);
    }
});
test("invalid phone, date and page rejected", () => {
    for (const criteria of [{ phone: "123" }, { full_name: match.full_name, date_of_birth: "2026-02-31" }, { patient_number: match.patient_number, page: 0 }]) {
        assert.throws(() => searchFixture(bundle, criteria), { code: "INVALID_SEARCH" });
    }
});
test("pagination and masking preserved", () => {
    const result = searchFixture(bundle, { patient_number: match.patient_number, page: 2 });
    assert.equal(result.pagination.page_size, 10);
    assert.equal(result.pagination.has_previous, true);
    assert.deepEqual(result.results, []);
    assert.equal(match.phone_masked, null);
});