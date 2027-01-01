import { AlertCircle } from "lucide-react";
import Button from "./Button";

export default function ErrorState({
    message = "Something went wrong.",
    onRetry
}) {
    return (
        <div className="ui-feedback ui-feedback--error">
            <AlertCircle size={36} aria-hidden="true" />
            <p role="alert">{message}</p>

            {onRetry && (
                <Button
                    variant="secondary"
                    onClick={onRetry}
                >
                    Try again
                </Button>
            )}
        </div>
    );
}
