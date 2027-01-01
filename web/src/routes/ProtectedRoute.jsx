import { Navigate, Outlet } from "react-router";
import useAuth from "../hooks/useAuth";

export default function ProtectedRoute({ requireScope = true }) {
    const { user, scope } = useAuth();
    if (!user) return <Navigate to="/login" replace />;
    if (requireScope && !scope) return <Navigate to="/select-facility" replace />;
    return <Outlet />;
}