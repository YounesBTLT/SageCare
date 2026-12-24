import { ErrorState } from "@/components/common/ErrorState";
import { useEffect, useState } from "react";
import { useParams } from "react-router";
import { AdminUserProfileCard } from "@/components/admin-user-details/AdminUserProfileCard";
import { AdminUserTickets } from "@/components/admin-user-details/AdminUserTickets";
import { AdminUserNotFound } from "@/components/admin-user-details/AdminUserNotFound";
import { LoadingState } from "@/components/common/LoadingState";
import { ApiError, userMessage } from "@/services/api-client";
import { userService } from "@/services/userService";
import { ticketService } from "@/services/ticketService";
import type { UserDetail } from "@/types/user";
import type { TicketListResponse } from "@/types/ticket";
export function AdminUserDetailsPage() {
  const { userId = "" } = useParams();
  return <UserRecord key={userId} userId={userId} />;
}
function UserRecord({ userId }: { userId: string }) {
  const [user, setUser] = useState<UserDetail | null>(null),
    [tickets, setTickets] = useState<TicketListResponse | null>(null),
    [loading, setLoading] = useState(true),
    [notFound, setNotFound] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const load = async () => {
    setLoading(true);
    setError("");
    setNotFound(false);
    let u: UserDetail;
    try {
      u = await userService.getUserById(userId);
      setUser(u);
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) setNotFound(true);
      else setError(userMessage(e));
      setLoading(false);
      return;
    }
    try {
      setTickets(
        await ticketService.list({
          page_size: 100,
          ...(u.role === "client"
            ? { client_public_id: u.public_id }
            : u.role === "technician"
              ? { technician_public_id: u.public_id }
              : {}),
        }),
      );
    } catch (e) {
      setError(userMessage(e));
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => {
    void load();
  }, [userId]);
  if (loading) return <LoadingState />;
  if (notFound) return <AdminUserNotFound />;
  if (!user)
    return (
      <div className="p-6">
        <ErrorState message={error} onRetry={() => void load()} />
      </div>
    );
  const toggle = async () => {
    if (
      user.is_active &&
      !confirm(
        "Désactiver ce compte ? L’utilisateur ne pourra plus se connecter.",
      )
    )
      return;
    setBusy(true);
    setError("");
    try {
      setUser(
        await (user.is_active
          ? userService.deactivateUser(user.public_id)
          : userService.activateUser(user.public_id)),
      );
    } catch (e) {
      setError(userMessage(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="p-6 space-y-5">
      {error && (
        <ErrorState
          message={error}
          onRetry={!tickets ? () => void load() : undefined}
        />
      )}
      <AdminUserProfileCard
        user={user}
        ticketCount={tickets?.total}
        onToggle={() => void toggle()}
        busy={busy}
      />
      {tickets && (
        <AdminUserTickets all={user.role === "admin"} tickets={tickets.items} />
      )}
    </div>
  );
}
