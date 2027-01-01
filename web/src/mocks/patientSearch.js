// Pure fixture-backed duplicate search. Not a production matching algorithm.
const limits = { patient_number: 30, phone: 16, full_name: 150, date_of_birth: 10, village: 120 };
const normalize = value => String(value ?? "").trim().toLowerCase();
function error(message, code, status = 400) {
    return Object.assign(new Error(message), { code, status });
}
export function searchFixture(bundle, criteria) {
    const { search, date_of_birth } = bundle;
    const values = {};
    for (const [key, max] of Object.entries(limits)) {
        const value = String(criteria[key] ?? "").trim();
        if (value.length > max) throw error(`${key} is too long.`, "INVALID_SEARCH");
        if (value) values[key] = value;
    }
    const { patient_number, phone, full_name, village } = values;
    const dob = values.date_of_birth;
    const page = criteria.page ?? 1;
    if (!Number.isInteger(page) || page < 1) throw error("Invalid page.", "INVALID_SEARCH");
    // Demo-only phone syntax assumption; the contract does not define normalization.
    if (phone && !/^\+?\d{10,15}$/.test(phone)) throw error("Enter a complete phone number (10–15 digits, optional +).", "INVALID_SEARCH");
    if (dob && (!/^\d{4}-\d{2}-\d{2}$/.test(dob) || !Number.isFinite(Date.parse(dob)) || new Date(dob).toISOString().slice(0, 10) !== dob)) {
        throw error("Enter a valid date of birth.", "INVALID_SEARCH");
    }
    if (!patient_number && !phone && !(full_name && (dob || village))) {
        const { status, body } = search.error;
        throw error(body.error.message, body.error.code, status);
    }
    // Only the known synthetic record is searchable. Never infer a hidden phone.
    const expected = search.request.body;
    const rows = search.response.body.results.filter(row =>
        (!patient_number || normalize(patient_number) === normalize(row.patient_number)) &&
        !phone &&
        (!full_name || normalize(full_name) === normalize(row.full_name)) &&
        (!village || normalize(village) === normalize(expected.village)) &&
        (!dob || dob === date_of_birth));
    const size = search.response.body.pagination.page_size;
    return {
        results: structuredClone(rows.slice((page - 1) * size, page * size)),
        pagination: { page, page_size: size, has_next: page * size < rows.length, has_previous: page > 1 }
    };
}