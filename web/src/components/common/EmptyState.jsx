import { Inbox } from "lucide-react";

export default function EmptyState({
    title = "No records found",
    description = "There is nothing to display.",
    action
}) {
    return (
        <div className="ui-feedback">
            <Inbox size={36} aria-hidden="true" />
            <h3>{title}</h3>
            <p>{description}</p>
            {action}
        </div>
    );
}
