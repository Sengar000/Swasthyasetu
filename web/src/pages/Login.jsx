import { useState } from "react";
import { Navigate } from "react-router";
import useAuth from "../hooks/useAuth";
import Button from "../components/common/Button";
import Input from "../components/common/Input";
import Card from "../components/common/Card";

export default function Login() {
    const { user, scope, signIn } = useAuth();
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [visible, setVisible] = useState(false);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

    if (user) return <Navigate to={scope ? "/dashboard" : "/select-facility"} replace />;

    async function submit(event) {
        event.preventDefault();
        if (busy) return;
        setBusy(true);
        setError("");
        try {
            await signIn({ username: username.trim(), password });
            setPassword("");
        } catch (err) {
            setError(err.message || "Unable to sign in.");
        } finally {
            setBusy(false);
        }
    }

    return (
        <main className="auth-screen">
            <Card className="auth-card">
                <p className="auth-brand">SwasthyaSetu</p>
                <h1>Staff sign in</h1>
                <p className="auth-muted">Healthcare staff portal</p>
                <p className="auth-demo">Local demo - synthetic data only</p>
                <form onSubmit={submit}>
                    <Input label="Username" name="username" value={username}
                        onChange={event => setUsername(event.target.value)}
                        autoComplete="username" required disabled={busy} />
                    <Input label="Password" name="password" value={password}
                        onChange={event => setPassword(event.target.value)}
                        type={visible ? "text" : "password"}
                        autoComplete="current-password" required disabled={busy} />
                    <label className="auth-toggle">
                        <input type="checkbox" checked={visible}
                            onChange={event => setVisible(event.target.checked)} /> Show password
                    </label>
                    {error && <p className="ui-field-error" role="alert">{error}</p>}
                    <Button type="submit" loading={busy} className="auth-submit">Sign in</Button>
                </form>
                <p className="auth-muted">Demo username: <code>demo_reception</code></p>
                <p className="auth-muted">Demo password: <code>{"<placeholder>"}</code></p>
            </Card>
        </main>
    );
}