import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router";
import { Hospital, LayoutDashboard, Users, Building2, LogOut, ClipboardList } from "lucide-react";
import useAuth from "../hooks/useAuth";
import { canViewQueue } from "../mocks/queueView";
import Button from "../components/common/Button";
import "../styles/dashboard.css";

export default function DashboardLayout() {
    const { user, scope, can, signOut } = useAuth();
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    const navigate = useNavigate();

    async function leave() {
        setBusy(true);
        setError("");
        try {
            await signOut();
            navigate("/login", { replace: true });
        } catch {
            setError("Unable to sign out. Please try again.");
        } finally {
            setBusy(false);
        }
    }

    return (
        <div className="staff-shell">
            <a className="staff-skip" href="#staff-content">Skip to content</a>
            <aside className="staff-sidebar">
                <div className="staff-brand">
                    <Hospital size={26} aria-hidden="true" />
                    <div>SwasthyaSetu<small>Staff portal</small></div>
                </div>
                <div className="staff-facility">
                    <small>Working facility</small>
                    <strong>{scope.facility.name}</strong>
                    <span>{scope.facility.code}</span>
                </div>
                <nav className="staff-nav" aria-label="Staff navigation">
                    <NavLink to="/dashboard"><LayoutDashboard size={20} aria-hidden="true" />Dashboard</NavLink>
                    {can("patient.search") && (
                        <NavLink to="/patients"><Users size={20} aria-hidden="true" />Patients</NavLink>
                    )}
                    {canViewQueue(scope) && <NavLink to="/opd-queue"><ClipboardList size={20} aria-hidden="true" />OPD Queue</NavLink>}
                    <NavLink to="/select-facility"><Building2 size={20} aria-hidden="true" />Change facility</NavLink>
                </nav>
                <div className="staff-sidebar-note">Local demo · Synthetic data only</div>
            </aside>
            <div className="staff-workspace">
                <header className="staff-header">
                    <div>
                        <strong>{scope.facility.name}</strong>
                        <small>{scope.membership.role}</small>
                    </div>
                    <div className="staff-profile">
                        <span>{user.display_name}</span>
                        <Button variant="secondary" onClick={leave} loading={busy}>
                            <LogOut size={17} aria-hidden="true" />Sign out
                        </Button>
                    </div>
                    {error && <p role="alert" className="ui-field-error">{error}</p>}
                </header>
                <main id="staff-content" className="staff-content" tabIndex={-1}>
                    <Outlet />
                </main>
            </div>
        </div>
    );
}