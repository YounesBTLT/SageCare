import {
  Moon,
  Sun,
  ChevronsUp,
  ChevronUp,
  Minus,
  ChevronDown,
} from "lucide-react";
import { useState } from "react";
import {
  getTicketStatusLabel,
  getTicketPriorityLabel,
} from "@/utils/ticketLabels";

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <span className="sc-brand">
      <svg
        width="36"
        height="36"
        viewBox="0 0 36 36"
        fill="none"
        aria-hidden="true"
      >
        <rect width="36" height="36" rx="11" fill="var(--action)" />
        <path d="M8 20 15 10H27L20 20Z" fill="white" />
        <path d="m9 26 5-7h13l-5 7z" fill="#85E5E0" />
        <path d="M8 21h13l7-10" stroke="var(--action)" strokeWidth="2.2" />
      </svg>
      {!compact && "SageCare"}
    </span>
  );
}

export function ThemeButton() {
  const [dark, setDark] = useState(() =>
    document.documentElement.classList.contains("dark"),
  );
  const label = dark ? "Activer le mode clair" : "Activer le mode sombre";
  return (
    <button
      className="sc-icon"
      data-hint={label}
      aria-label={label}
      type="button"
      onClick={() => {
        document.documentElement.classList.toggle("dark", !dark);
        setDark(!dark);
        try {
          localStorage.setItem("sagecare.theme", dark ? "light" : "dark");
        } catch {
          /* stockage désactivé */
        }
      }}
    >
      {dark ? <Sun size={19} /> : <Moon size={18} />}
    </button>
  );
}

export function TicketState({ status }: { status: string }) {
  return (
    <span className="sc-state" data-status={status}>
      {getTicketStatusLabel(status)}
    </span>
  );
}
export function Urgency({ priority }: { priority: string }) {
  const Icon =
    priority === "critical"
      ? ChevronsUp
      : priority === "high"
        ? ChevronUp
        : priority === "low"
          ? ChevronDown
          : Minus;
  return (
    <span className="sc-priority" data-priority={priority}>
      <Icon size={16} strokeWidth={2.6} />
      {getTicketPriorityLabel(priority)}
    </span>
  );
}
