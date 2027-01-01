import { Link } from "react-router";
import { Building2, Users, ShieldCheck } from "lucide-react";
import useAuth from "../hooks/useAuth";
import PageHeader from "../components/common/PageHeader";
import Card from "../components/common/Card";
import Badge from "../components/common/Badge";
import StatCard from "../components/common/StatCard";

export default function Dashboard() {
    const { user, scope, can } = useAuth();
    const patientSearch = can("patient.search");

    return (
        <>
            <PageHeader title="Dashboard" description="Facility operations workspace" />
            <section className="staff-welcome">
                <div>
                    <p>STAFF WORKSPACE</p>
                    <h2>Welcome, {user.display_name}</h2>
                    <span>You are working at {scope.facility.name}.</span>
                </div>
                <Badge variant="success">Demo session active</Badge>
            </section>
            <div className="staff-stat-grid">
                <StatCard label="Working facility" value={scope.facility.code ?? "--"}
                    icon={Building2} description={scope.facility.name} />
                <StatCard label="Patient search" value={patientSearch ? "Available" : "Restricted"}
                    icon={Users} description="Based on your current membership" />
                <StatCard label="Access role" value={scope.membership.role}
                    icon={ShieldCheck} description="Current facility membership" />
            </div>
            <div className="staff-card-grid">
                <Card title="Quick actions">
                    {patientSearch && (
                        <Link className="staff-action" to="/patients">
                            <Users size={20} aria-hidden="true" />
                            <span><strong>Find a patient</strong><small>Open patient management</small></span>
                        </Link>
                    )}
                    <Link className="staff-action" to="/select-facility">
                        <Building2 size={20} aria-hidden="true" />
                        <span><strong>Change working facility</strong><small>Choose an authorized membership</small></span>
                    </Link>
                </Card>
                <Card title="Operations overview">
                    <p className="staff-muted">Operational totals are not available yet. Patient statistics and OPD data will appear only after the relevant contracts and access rules are integrated.</p>
                    <Badge>Awaiting data integration</Badge>
                </Card>
            </div>
            <p className="staff-footer">Development environment. Do not enter real patient information.</p>
        </>
    );
}