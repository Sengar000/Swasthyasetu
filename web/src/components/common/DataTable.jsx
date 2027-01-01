import EmptyState from "./EmptyState";

export default function DataTable({
    columns,
    rows = [],
    rowKey = "id",
    caption = "Records"
}) {
    if (!rows.length) {
        return <EmptyState />;
    }

    return (
        <div className="ui-table-wrapper">
            <table className="ui-table">
                <caption>{caption}</caption>
                <thead>
                    <tr>
                        {columns.map(column => (
                            <th key={column.key} scope="col">
                                {column.label}
                            </th>
                        ))}
                    </tr>
                </thead>

                <tbody>
                    {rows.map(row => (
                        <tr key={row[rowKey]}>
                            {columns.map(column => (
                                <td key={column.key}>
                                    {column.render
                                        ? column.render(row)
                                        : row[column.key] ?? "--"}
                                </td>
                            ))}
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}
