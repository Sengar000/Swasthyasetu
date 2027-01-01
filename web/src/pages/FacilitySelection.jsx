import { useState } from "react";
import { useNavigate } from "react-router";
import useAuth from "../hooks/useAuth";
import Card from "../components/common/Card";
import Button from "../components/common/Button";
import EmptyState from "../components/common/EmptyState";

export default function FacilitySelection() {
    const { user, choices, scope, selectScope, signOut } = useAuth();
    const [selected, setSelected] = useState(scope?.membership.id || "");
    const [error, setError] = useState("");
    const [busy, setBusy] = useState(false);
    const navigate = useNavigate();

    function submit(event) {
        event.preventDefault();
        try {
            selectScope(selected);
            navigate("/dashboard", { replace: true });
        } catch (err) {
            setError(err.message);
        }
    }

    async function leave() {
        setBusy(true);
        try { await signOut(); } finally { navigate("/login", { replace: true }); }
    }

    return (
        <main className="auth-screen">
            <Card className="auth-card">
                <p className="auth-brand">SwasthyaSetu</p>
                <h1>Select working facility</h1>
                <p className="auth-muted">Signed in as {user.display_name}</p>
                {choices.length ? (
                    <form onSubmit={submit}>
                        <fieldset className="auth-choices" disabled={busy}>
                            <legend>Authorized facility and membership</legend>
                            {choices.map(({ facility, membership }) => (
                                <label className="auth-choice" key={membership.id}>
                                    <input type="radio" name="membership" value={membership.id}
                                        checked={selected === membership.id}
                                        onChange={event => setSelected(event.target.value)} required />
                                    <span><strong>{facility.name}</strong><br />
                                        {facility.code} - {membership.role}</span>
                                </label>
                            ))}
                        </fieldset>
                        {error && <p role="alert" className="ui-field-error">{error}</p>}
                        <Button type="submit" disabled={!selected || busy} className="auth-submit">Continue</Button>
                    </form>
                ) : <EmptyState title="No authorized facilities" description="No active membership is available in the demo." />}
                <Button variant="secondary" onClick={leave} disabled={busy} className="auth-submit">Sign out</Button>
            </Card>
        </main>
    );
}