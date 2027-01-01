import bundle from "../mocks/queue-fixtures.json" with { type: "json" };
import { queueSnapshot } from "../mocks/queueView.js";
import { assertMockQueueScope } from "./authService.js";
import { scopedRead } from "./mockRequest.js";

// Provisional, read-only synthetic queue; not a server response contract.
export async function getQueue(scope) {
    const facilityId = scope?.facility?.id;
    const membershipId = scope?.membership?.id;
    return scopedRead({
        authorize: () => assertMockQueueScope(facilityId, membershipId),
        execute: () => ({ entries: queueSnapshot(bundle, facilityId), fetchedAt: new Date().toISOString() })
    });
}