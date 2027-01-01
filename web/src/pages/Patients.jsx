import { useRef, useState } from "react";
import useAuth from "../hooks/useAuth";
import { searchPatients } from "../services/patientService";
import Button from "../components/common/Button";
import Input from "../components/common/Input";
import Card from "../components/common/Card";
import Badge from "../components/common/Badge";
import PageHeader from "../components/common/PageHeader";
import DataTable from "../components/common/DataTable";
import EmptyState from "../components/common/EmptyState";
import LoadingState from "../components/common/LoadingState";
import ErrorState from "../components/common/ErrorState";
import "../styles/patients.css";

const initial = { patient_number: "", phone: "", full_name: "", date_of_birth: "", village: "" };
const columns = [
    { key: "patient_number", label: "Patient number" },
    { key: "full_name", label: "Full name" },
    { key: "phone_masked", label: "Masked phone", render: row => row.phone_masked ?? "Not provided" },
    { key: "match_type", label: "Match", render: row => <Badge variant="warning">{row.match_type}</Badge> },
];

function PatientSearch({ scope }) {
    const [criteria, setCriteria] = useState(initial);
    const [submitted, setSubmitted] = useState(null);
    const [result, setResult] = useState(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    const sequence = useRef(0);

    function resetResults() {
        sequence.current += 1;
        setSubmitted(null);
        setResult(null);
        setBusy(false);
        setError("");
    }
    function change(event) {
        const { name, value } = event.target;
        resetResults();
        setCriteria(previous => ({ ...previous, [name]: value }));
    }
    async function run(values, page = 1) {
        const id = ++sequence.current;
        setSubmitted({ ...values });
        setBusy(true);
        setError("");
        setResult(null);
        try {
            const response = await searchPatients({ ...values, page }, scope);
            if (id === sequence.current) setResult(response);
        } catch (err) {
            if (id === sequence.current) setError(err.message || "Unable to search.");
        } finally {
            if (id === sequence.current) setBusy(false);
        }
    }
    function submit(event) {
        event.preventDefault();
        if (!busy) void run(criteria);
    }
    const paging = result?.pagination;

    return (
        <div className="patient-workspace">
            <PageHeader title="Patient Management" description="Search for possible duplicate patient records." />
            <p className="patient-demo">Local demo — synthetic records only. Facility: {scope.facility.name}</p>
            <Card title="Patient search">
                <p>Use an exact patient number, a complete phone number, or full name with date of birth or village.</p>
                <form onSubmit={submit}>
                    <div className="patient-search-grid">
                        <Input label="Patient number" name="patient_number" maxLength={30} value={criteria.patient_number} onChange={change} autoComplete="off" />
                        <Input label="Complete phone" name="phone" type="tel" maxLength={16} value={criteria.phone} onChange={change} autoComplete="off" />
                        <Input label="Full name" name="full_name" maxLength={150} value={criteria.full_name} onChange={change} autoComplete="off" />
                        <Input label="Date of birth" name="date_of_birth" type="date" value={criteria.date_of_birth} onChange={change} />
                        <Input label="Village" name="village" maxLength={120} value={criteria.village} onChange={change} autoComplete="off" />
                    </div>
                    <div className="ui-button-group">
                        <Button type="submit" loading={busy}>Search patients</Button>
                        <Button variant="secondary" onClick={() => { resetResults(); setCriteria(initial); }}>Clear</Button>
                    </div>
                </form>
                <p className="patient-note">Demo example: Synthetic Patient A + Test Village, or TEST-01-0001. Do not enter real patient information.</p>
            </Card>
            <Card title="Search results">
                {busy ? <LoadingState message="Searching authorized records..." /> :
                    error ? <ErrorState message={error} /> :
                    !result ? <EmptyState title="Search for a patient" description="Enter qualifying search criteria to view possible matches." /> :
                    result.results.length === 0 ? <EmptyState title="No matching records" description="Check the search criteria and try again." /> :
                    <DataTable columns={columns} rows={result.results} caption="Possible duplicate records" />}
                {paging && (
                    <div className="patient-pagination">
                        <Button variant="secondary" disabled={!paging.has_previous || busy} onClick={() => run(submitted, paging.page - 1)}>Previous</Button>
                        <span>Page {paging.page} · Up to {paging.page_size} records</span>
                        <Button variant="secondary" disabled={!paging.has_next || busy} onClick={() => run(submitted, paging.page + 1)}>Next</Button>
                    </div>
                )}
                <p className="patient-note">Results are read-only. A possible match does not confirm identity or authorize a merge.</p>
            </Card>
        </div>
    );
}

export default function Patients() {
    const { scope, can } = useAuth();
    if (!scope || !can("patient.search")) return <ErrorState message="Patient search access denied." />;
    // Reset all patient state when the selected facility or membership changes.
    return <PatientSearch key={`${scope.facility.id}:${scope.membership.id}`} scope={scope} />;
}