// Provisional read-only role policy: R and D. FA authorization is not established.
export function canViewQueue(scope, today = new Date().toISOString().slice(0, 10)) {
    const { membership, facility } = scope ?? {};
    return Boolean(facility?.id && facility.is_active === true && membership?.id &&
        membership.facility_id === facility.id && membership.is_active === true &&
        (!membership.valid_from || membership.valid_from <= today) &&
        (!membership.valid_until || membership.valid_until >= today) &&
        ["RECEPTIONIST", "DOCTOR"].includes(membership.role));
}

export const statusLabels = Object.freeze({
    WAITING: "Waiting",
    CALLED: "Called",
    IN_PROGRESS: "In progress",
    COMPLETED: "Completed",
    SKIPPED: "Skipped",
    CANCELLED: "Cancelled"
});

export function queueSnapshot(bundle, facilityId) {
    // Never return the demo facility's records for another facility.
    return structuredClone(facilityId === bundle.facility_id ? bundle.entries : []);
}

export function queueStats(entries) {
    return {
        total: entries.length,
        waiting: entries.filter(row => row.status === "WAITING").length,
        consultation: entries.filter(row => row.status === "IN_PROGRESS").length,
        completed: entries.filter(row => row.status === "COMPLETED").length
    };
}

export function filterQueue(entries, status) {
    return status === "ALL" ? [...entries] : entries.filter(row => row.status === status);
}