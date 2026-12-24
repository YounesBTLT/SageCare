import { Inbox } from "lucide-react";
import type { ReactNode } from "react";
export function EmptyState({
  message = "Aucun résultat",
  action,
}: {
  message?: string;
  action?: ReactNode;
}) {
  return (
    <div className="sc-empty">
      <Inbox size={38} strokeWidth={1.6} aria-hidden="true" />
      <p role="status">{message}</p>
      {action}
    </div>
  );
}
