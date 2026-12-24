import { Check, Pause, X } from "lucide-react";
import type { ApiTicketStatus } from "@/types/ticket";
import { getTicketStatusLabel } from "@/utils/ticketLabels";
export function returnPath(path: unknown, role: string) {
  const root = "/" + role + "/tickets";
  if (typeof path !== "string") return root;
  const route = path.split("?")[0];
  return route === root ||
    (role === "technician" && route === root + "/assigned")
    ? path
    : root;
}
export function TicketProgress({ status }: { status: ApiTicketStatus }) {
  const steps: ApiTicketStatus[] =
    status === "cancelled"
      ? ["open", "cancelled"]
      : [
          "open",
          status === "waiting_client" ? "waiting_client" : "in_progress",
          "resolved",
          "closed",
        ];
  const index = steps.indexOf(status);
  return (
    <ol className="tk-progress" aria-label="Étape actuelle du traitement">
      {steps.map((step, i) => (
        <li
          key={step}
          aria-current={i === index ? "step" : undefined}
          data-stage={i < index ? "done" : i === index ? step : "pending"}
        >
          <span>
            {i < index ? (
              <Check size={14} />
            ) : step === "waiting_client" ? (
              <Pause size={13} />
            ) : step === "cancelled" ? (
              <X size={14} />
            ) : (
              i + 1
            )}
          </span>
          {getTicketStatusLabel(step)}
        </li>
      ))}
    </ol>
  );
}
