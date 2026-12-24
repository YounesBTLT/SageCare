import { Overview } from "@/components/dashboard/Overview";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { useAdminDashboard } from "@/hooks/useAdminDashboard";
import { userMessage } from "@/services/api-client";

export function AdminDashboardPage() {
  // Le jour partiel au début de la réponse est écarté par le sélecteur UTC.
  const { data, loading, error, reload } = useAdminDashboard(366);
  if (loading) return <LoadingState />;
  if (error || !data)
    return (
      <ErrorState message={userMessage(error)} onRetry={() => void reload()} />
    );
  const k = data.kpis;
  return (
    <Overview
      role="admin"
      admin={data}
      at={data.generated_at}
      refresh={reload}
      counts={{
        total: k.total_tickets,
        open: k.open_tickets,
        progress: k.in_progress_tickets,
        waiting: k.waiting_client_tickets,
        resolved: k.resolved_tickets,
        critical: k.critical_tickets,
      }}
    />
  );
}
