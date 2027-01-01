import { useId } from "react";

export default function Input({
    label,
    error,
    id,
    ...props
}) {
    const generatedId = useId();
    const inputId = id || generatedId;

    return (
        <div className="ui-field">
            <label htmlFor={inputId}>{label}</label>

            <input
                {...props}
                id={inputId}
                className="ui-input"
                aria-invalid={Boolean(error)}
                aria-describedby={
                    error ? `${inputId}-error` : undefined
                }
            />

            {error && (
                <span
                    id={`${inputId}-error`}
                    className="ui-field-error"
                    role="alert"
                >
                    {error}
                </span>
            )}
        </div>
    );
}
