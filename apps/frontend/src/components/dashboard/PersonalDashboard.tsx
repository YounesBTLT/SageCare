import { useEffect, useState } from "react";
import { useAuth } from "@/features/auth/auth-context";
import { ticketService } from "@/services/ticketService";
import { userMessage } from "@/services/api-client";
import { ErrorState } from "../common/ErrorState";
import { LoadingState } from "../common/LoadingState";
import { Overview, type Counts } from "./Overview";

export function PersonalDashboard({ role }: { role: "client" | "technician" }) {
  const { user } = useAuth();
  const [revision, refresh] = useState(0);
  const [result, set] = useState<{ counts: Counts; at: string } | null>(null);
  const [error, fail] = useState<unknown>(null);
  useEffect(() => {
    let stop = false;
    set(null);
    fail(null);
    const params = {
      page_size: 1,
      ...(role === "technician" ? { assigned: true } : {}),
    };
    // Les totaux restent disponibles même si une page de détail échoue.
    Promise.all([
      ticketService.list(params),
      ticketService.list({ ...params, status: "open" }),
      ticketService.list({ ...params, status: "in_progress" }),
      ticketService.list({ ...params, status: "waiting_client" }),
      ticketService.list({ ...params, status: "resolved" }),
      ticketService.list({ ...params, priority: "critical" }),
    ])
      .then(([total, open, progress, waiting, resolved, critical]) => {
        if (!stop)
          set({
            at: new Date().toISOString(),
            counts: {
              total: total.total,
              open: open.total,
              progress: progress.total,
              waiting: waiting.total,
              resolved: resolved.total,
              critical: critical.total,
            },
          });
      })
      .catch((reason) => {
        if (!stop) fail(reason);
      });
    return () => {
      stop = true;
    };
  }, [role, revision, user?.public_id]);
  const retry = () => refresh((n) => n + 1);
  if (error) return <ErrorState message={userMessage(error)} onRetry={retry} />;
  if (!result) return <LoadingState />;
  return (
    <Overview
      role={role}
      name={
        role === "client"
          ? user?.first_name || "Client"
          : user
            ? [user.first_name, user.last_name].join(" ")
            : "Technicien"
      }
      refresh={retry}
      {...result}
    />
  );
}
