export default function Button({
    children,
    variant = "primary",
    type = "button",
    loading = false,
    disabled = false,
    className = "",
    ...props
}) {
    return (
        <button
            {...props}
            type={type}
            disabled={disabled || loading}
            aria-busy={loading}
            className={`ui-button ui-button--${variant} ${className}`}
        >
            {loading ? "Please wait..." : children}
        </button>
    );
}
