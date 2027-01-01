import { Routes, Route, Navigate } from "react-router";
import useAuth from "../hooks/useAuth";
import DashboardLayout from "../layouts/DashboardLayout";
import ProtectedRoute from "./ProtectedRoute";
import Login from "../pages/Login";
import FacilitySelection from "../pages/FacilitySelection";
import Dashboard from "../pages/Dashboard";
import Patients from "../pages/Patients";
import NotFound from "../pages/NotFound";
import OPDQueue from "../pages/OPDQueue";

function PatientAccess() {
    const { can } = useAuth();
    return can("patient.search") ? <Patients /> : <p role="alert">Patient search access denied.</p>;
}

export default function AppRoutes() {
    return (
        <Routes>
            <Route index element={<Navigate to="/login" replace />} />
            <Route path="login" element={<Login />} />
            <Route element={<ProtectedRoute requireScope={false} />}>
                <Route path="select-facility" element={<FacilitySelection />} />
            </Route>
            <Route element={<ProtectedRoute />}>
                <Route element={<DashboardLayout />}>
                    <Route path="dashboard" element={<Dashboard />} />
                    <Route path="patients" element={<PatientAccess />} />
                    <Route path="opd-queue" element={<OPDQueue />} />
                </Route>
            </Route>
            <Route path="*" element={<NotFound />} />
        </Routes>
    );
}