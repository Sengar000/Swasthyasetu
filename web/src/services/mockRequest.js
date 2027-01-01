// Shared mock transport. No fetch, cookies, browser storage or real credentials.
export const MOCK_API_MODE = "local-fixtures";
export const mockDelay = (ms = 200) => new Promise(resolve => setTimeout(resolve, ms));

export function mockError(status, code, message, details = {}) {
    return Object.assign(new Error(message), { status, code, ...details });
}

export async function scopedRead({ authorize, execute, latency = 250 }) {
    const generation = authorize();
    await mockDelay(latency);
    if (authorize() !== generation) {
        throw mockError(401, "DEMO_CONTEXT_CHANGED", "Demo session or working context changed. Please try again.");
    }
    return execute();
}