export default function PageHeader({
    title,
    description,
    actions
}) {
    return (
        <div className="ui-page-header">
            <div>
                <h1>{title}</h1>
                {description && <p>{description}</p>}
            </div>

            {actions && <div>{actions}</div>}
        </div>
    );
}
