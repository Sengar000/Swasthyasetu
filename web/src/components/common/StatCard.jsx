import Card from "./Card";

export default function StatCard({
    label,
    value,
    icon: Icon,
    description
}) {
    return (
        <Card className="ui-stat-card">
            <div className="ui-stat-header">
                <span>{label}</span>
                {Icon && <Icon size={22} aria-hidden="true" />}
            </div>

            <strong className="ui-stat-value">
                {value ?? "--"}
            </strong>

            {description && <small>{description}</small>}
        </Card>
    );
}
