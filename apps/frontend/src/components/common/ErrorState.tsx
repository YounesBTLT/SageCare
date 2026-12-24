import { Button, Notice } from "./Primitives";
export function ErrorState({
  message = "Une erreur est survenue",
  onRetry,
}: {
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <Notice
      tone="error"
      action={
        onRetry && (
          <Button variant="quiet" onClick={onRetry}>
            Réessayer
          </Button>
        )
      }
    >
      {message}
    </Notice>
  );
}
