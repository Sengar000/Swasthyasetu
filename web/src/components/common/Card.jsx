export default function Card({
    title,
    children,
    className = ""
}) {
    return (
        <section className={`ui-card ${className}`}>
            {title && <h2>{title}</h2>}
            {children}
        </section>
    );
}
