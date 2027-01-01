import { useEffect, useState } from "react";
import { ClipboardList, Clock, Stethoscope, CheckCircle, RefreshCw } from "lucide-react";
import useAuth from "../hooks/useAuth";
import { getQueue } from "../services/queueService";
import { canViewQueue, filterQueue, queueStats, statusLabels } from "../mocks/queueView";
import Badge from "../components/common/Badge";
import Button from "../components/common/Button";
import Card from "../components/common/Card";
import DataTable from "../components/common/DataTable";
import EmptyState from "../components/common/EmptyState";
import ErrorState from "../components/common/ErrorState";
import LoadingState from "../components/common/LoadingState";
import PageHeader from "../components/common/PageHeader";
import StatCard from "../components/common/StatCard";
import "../styles/queue.css";

const variants = {
    WAITING: "warning",
    CALLED: "info",
    IN_PROGRESS: "info",
    COMPLETED: "success",
    SKIPPED: "neutral",
    CANCELLED: "neutral"
};
const columns = [
    { key: "id", label: "Demo reference" },
    { key: "label", label: "Synthetic patient" },
    { key: "status", label: "Illustrative status", render: row => <Badge variant={variants[row.status] ?? "neutral"}>{statusLabels[row.status] ?? row.status}</Badge> }
];

function QueueWorkspace({ scope }) {
    const [snapshot, setSnapshot] = useState(null);
    const [busy, setBusy] = useState(true);
    const [error, setError] = useState("");
    const [status, setStatus] = useState("ALL");
    const [revision, setRevision] = useState(0);

    useEffect(() => {
        let cancelled = false;
        let timer;
        let inFlight = false;
        async function load() {
            if (cancelled || inFlight) return;
            if (typeof document !== "undefined" && document.hidden) return;
            inFlight = true;
            setBusy(true);
            let denied = false;
            try {
                const response = await getQueue(scope);
                if (!cancelled) { setSnapshot(response); setError(""); }
            } catch (err) {
                denied = err.status === 401 || err.status === 403;
                if (!cancelled) {
                    if (denied) setSnapshot(null);
                    setError(denied ? "Queue access unavailable. Check your session and working membership." : "Unable to refresh the demo queue.");
                }
            } finally {
                inFlight = false;
                if (!cancelled) {
                    setBusy(false);
                    // Schedule only after the previous request settles. Stop on access denial.
                    if (!denied) schedule();
                }
            }
        }
        function schedule() {
            clearTimeout(timer);
            if (typeof document !== "undefined" && document.hidden) return;
            timer = setTimeout(load, 10000);
        }
        function handleVisibility() {
            if (document.hidden) {
                clearTimeout(timer);
                timer = undefined;
            } else if (!inFlight) {
                load();
            }
        }
        schedule();
        timer = setTimeout(load, 0);
        document.addEventListener("visibilitychange", handleVisibility);
        return () => {
            cancelled = true;
            clearTimeout(timer);
            document.removeEventListener("visibilitychange", handleVisibility);
        };
    }, [scope, revision]);

    function refresh() {
        if (busy) return;
        setBusy(true);
        setRevision(value => value + 1);
    }

    const stats = snapshot ? queueStats(snapshot.entries) : null;
    const rows = snapshot ? filterQueue(snapshot.entries, status) : [];
    return (
        <div className="queue-workspace">
            <PageHeader title="OPD Queue" description="Read-only outpatient operations preview." actions={<Button variant="secondary" onClick={refresh} disabled={busy}><RefreshCw size={17} aria-hidden="true" />{busy ? "Refreshing..." : "Refresh"}</Button>} />
            <p className="queue-demo"><strong>Local demonstration only.</strong> Queue statuses and reference labels are illustrative, not official tokens or clinical decisions. No live patients or backend queue connection.</p>
            <div className="ui-stat-grid">
                <StatCard label="Demo entries" value={stats?.total} icon={ClipboardList} />
                <StatCard label="Waiting" value={stats?.waiting} icon={Clock} />
                <StatCard label="In consultation" value={stats?.consultation} icon={Stethoscope} />
                <StatCard label="Completed" value={stats?.completed} icon={CheckCircle} />
            </div>
            <Card title="Current queue">
                <div className="queue-toolbar">
                    <label htmlFor="queue-status">Status filter</label>
                    <select id="queue-status" value={status} onChange={event => setStatus(event.target.value)}>
                        <option value="ALL">All statuses</option>
                        {Object.entries(statusLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
                    </select>
                    <span role="status">{error && snapshot ? "Stale demo snapshot" : snapshot ? `Last refreshed ${new Date(snapshot.fetchedAt).toLocaleTimeString()}` : "Awaiting data"}</span>
                </div>
                {error && <ErrorState message={error} onRetry={busy ? undefined : refresh} />}
                {!snapshot && busy && !error && <LoadingState message="Loading synthetic queue..." />}
                {snapshot && (rows.length ? <DataTable columns={columns} rows={rows} caption="Illustrative queue entries" /> : <EmptyState title="No matching entries" description="Try another status filter." />)}
                <p className="queue-note">Refreshes after each 10-second polling interval. Display order is illustrative, not the official call order. Queue allocation, priority and transitions remain backend responsibilities.</p>
            </Card>
        </div>
    );
}

export default function OPDQueue() {
    const { scope } = useAuth();
    if (!canViewQueue(scope)) return <ErrorState message="OPD queue access denied." />;
    return <QueueWorkspace key={`${scope.facility.id}:${scope.membership.id}`} scope={scope} />;
}