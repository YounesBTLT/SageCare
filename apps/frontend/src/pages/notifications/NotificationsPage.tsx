import { useCallback, useEffect, useState } from "react";
import { ConfirmAction } from "@/components/common/ConfirmAction";
import { Archive, Bell, CheckCheck, ExternalLink } from "lucide-react";
import { useNavigate, useSearchParams } from "react-router";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useAuth } from "@/features/auth/auth-context";
import { useNotificationCount } from "@/features/notifications/notification-context";
import { ApiError } from "@/services/api-client";
import { notificationService } from "@/services/notificationService";
import type {
  NotificationItem,
  NotificationListResponse,
  NotificationType,
} from "@/types/notification";
import {
  formatNotificationDate,
  getNotificationLabel,
  getNotificationTarget,
} from "@/utils/notificationUtils";
const types: NotificationType[] = [
  "ticket_created",
  "ticket_assigned",
  "ticket_reassigned",
  "ticket_status_changed",
  "ticket_message_received",
  "ticket_internal_event",
  "ticket_resolved",
  "ticket_closed",
  "ticket_reopened",
  "attachment_added",
  "critical_ticket",
];
export function NotificationsPage() {
  const { user } = useAuth(),
    { unreadCount, reloadCount } = useNotificationCount(),
    [search, setSearch] = useSearchParams(),
    navigate = useNavigate();
  const page = Math.max(1, Number(search.get("page")) || 1),
    read = search.get("read"),
    type = (search.get("type") || undefined) as NotificationType | undefined,
    includeArchived = search.get("archived") === "true";
  const [data, setData] = useState<NotificationListResponse | null>(null),
    [loading, setLoading] = useState(true),
    [error, setError] = useState<unknown>(null),
    [busy, setBusy] = useState<string | null>(null),
    [success, setSuccess] = useState<string | null>(null);
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await notificationService.list({
        page,
        page_size: 20,
        is_read: read === "true" ? true : read === "false" ? false : undefined,
        notification_type: type,
        include_archived: includeArchived,
        sort_order: "desc",
      });
      setData(
        user?.role === "client"
          ? {
              ...result,
              items: result.items.filter(
                (item) => item.notification_type !== "ticket_internal_event",
              ),
            }
          : result,
      );
    } catch (reason) {
      setError(reason);
    } finally {
      setLoading(false);
    }
  }, [page, read, type, includeArchived, user?.role]);
  useEffect(() => {
    void load();
  }, [load]);
  const update = (key: string, value: string) => {
    const next = new URLSearchParams(search);
    value ? next.set(key, value) : next.delete(key);
    if (key !== "page") next.set("page", "1");
    setSearch(next);
  };
  const mutate = async (
    key: string,
    request: () => Promise<unknown>,
    message: string,
  ) => {
    setBusy(key);
    setError(null);
    try {
      await request();
      setSuccess(message);
      await Promise.all([load(), reloadCount()]);
    } catch (reason) {
      setError(reason);
    } finally {
      setBusy(null);
    }
  };
  const open = async (item: NotificationItem) => {
    if (!item.is_read)
      try {
        await notificationService.markRead(item.public_id);
        await reloadCount();
      } catch {
        /* navigation non bloquée */
      }
    const target = user ? getNotificationTarget(item, user.role) : null;
    if (target) navigate(target);
  };
  const [archivePrompt, askArchive] = useState(false);
  const empty =
    read === "false"
      ? "Vous avez lu toutes vos notifications."
      : includeArchived
        ? "Aucune notification ne correspond à ces filtres."
        : "Vous n’avez aucune notification.";
  return (
    <div className="p-6 max-w-5xl mx-auto space-y-5">
      {archivePrompt && (
        <ConfirmAction
          title="Archiver toutes les notifications lues ?"
          action="Tout archiver"
          onDismiss={() => askArchive(false)}
          onConfirm={() => {
            askArchive(false);
            void mutate(
              "archive-read",
              () => notificationService.archiveAllRead(),
              "Les notifications lues ont été archivées.",
            );
          }}
        >
          Toutes les pages sont concernées, quels que soient les filtres. Les
          notifications resteront disponibles en incluant les archives.
        </ConfirmAction>
      )}
      <header className="flex flex-wrap justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-800 flex gap-2 items-center">
            <Bell size={20} />
            Notifications
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {unreadCount} non lue{unreadCount > 1 ? "s" : ""}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            disabled={!unreadCount || busy !== null}
            onClick={() =>
              void mutate(
                "all-read",
                () => notificationService.markAllRead(),
                "Toutes les notifications ont été marquées comme lues.",
              )
            }
            className="border px-3 py-2 rounded-xl text-xs disabled:opacity-40"
          >
            <CheckCheck size={13} className="inline mr-1" />
            Tout marquer comme lu
          </button>
          <button
            disabled={busy !== null}
            onClick={() => askArchive(true)}
            className="border px-3 py-2 rounded-xl text-xs disabled:opacity-40"
          >
            <Archive size={13} className="inline mr-1" />
            Archiver les lues
          </button>
        </div>
      </header>
      {success && (
        <p
          role="status"
          className="bg-green-50 border border-green-200 rounded-xl p-3 text-xs text-green-700"
        >
          {success}
        </p>
      )}
      {!!error && (
        <ErrorState
          message={
            error instanceof ApiError && error.status === 403
              ? "Vous n’avez pas accès à cette notification."
              : error instanceof ApiError && error.status === 404
                ? "Cette notification n’est plus disponible."
                : "Les notifications sont temporairement indisponibles."
          }
          onRetry={() => void load()}
        />
      )}
      <div className="bg-white border rounded-2xl p-3 flex flex-wrap gap-2">
        <select
          aria-label="État de lecture"
          value={read || ""}
          onChange={(event) => update("read", event.target.value)}
          className="border rounded-xl p-2 text-xs"
        >
          <option value="">Toutes</option>
          <option value="false">Non lues</option>
          <option value="true">Lues</option>
        </select>
        <select
          aria-label="Type de notification"
          value={type || ""}
          onChange={(event) => update("type", event.target.value)}
          className="border rounded-xl p-2 text-xs"
        >
          <option value="">Tous les types</option>
          {types
            .filter(
              (value) =>
                user?.role !== "client" || value !== "ticket_internal_event",
            )
            .map((value) => (
              <option key={value} value={value}>
                {getNotificationLabel(value)}
              </option>
            ))}
        </select>
        <label className="flex items-center gap-2 text-xs px-2">
          <input
            type="checkbox"
            checked={includeArchived}
            onChange={(event) =>
              update("archived", event.target.checked ? "true" : "")
            }
          />
          Inclure les archivées
        </label>
      </div>
      {loading ? (
        <LoadingState />
      ) : data && data.items.length ? (
        <div className="bg-white border rounded-2xl divide-y">
          {data.items.map((item) => (
            <article
              key={item.public_id}
              className={`p-4 flex gap-3 ${item.is_read ? "" : "bg-blue-50/30"}`}
            >
              <span
                className={`mt-1.5 w-2 h-2 rounded-full shrink-0 ${item.is_read ? "bg-slate-300" : "bg-blue-500"}`}
              />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap gap-2 items-center">
                  <h2 className="text-sm font-semibold text-slate-800">
                    {item.title}
                  </h2>
                  <span className="text-[10px] bg-slate-100 rounded-full px-2 py-0.5">
                    {getNotificationLabel(item.notification_type)}
                  </span>
                  {item.is_archived && (
                    <span className="text-[10px] bg-amber-100 text-amber-800 rounded-full px-2 py-0.5">
                      Archivée
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-600 mt-1 whitespace-pre-wrap break-words">
                  {item.message}
                </p>
                <p className="text-[11px] text-slate-400 mt-2">
                  {formatNotificationDate(item.created_at)}
                  {item.actor
                    ? ` · ${item.actor.first_name} ${item.actor.last_name}`
                    : ""}
                </p>
              </div>
              <div className="flex gap-2 items-start">
                {!item.is_read && (
                  <button
                    disabled={busy !== null}
                    aria-label={`Marquer comme lue ${item.title}`}
                    onClick={() =>
                      void mutate(
                        item.public_id,
                        () => notificationService.markRead(item.public_id),
                        "Notification marquée comme lue.",
                      )
                    }
                    className="text-[#1B4F8A] disabled:opacity-40"
                  >
                    <CheckCheck size={16} />
                  </button>
                )}
                {!item.is_archived && (
                  <button
                    disabled={busy !== null}
                    aria-label={`Archiver ${item.title}`}
                    onClick={() =>
                      void mutate(
                        item.public_id,
                        () => notificationService.archive(item.public_id),
                        "Notification archivée.",
                      )
                    }
                    className="text-amber-700 disabled:opacity-40"
                  >
                    <Archive size={15} />
                  </button>
                )}
                {getNotificationTarget(item, user!.role) && (
                  <button
                    aria-label={`Ouvrir ${item.title}`}
                    onClick={() => void open(item)}
                    className="text-slate-600"
                  >
                    <ExternalLink size={15} />
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="bg-white border rounded-2xl p-12 text-center text-sm text-slate-500">
          {empty}
        </div>
      )}
      {data && data.total_pages > 1 && (
        <nav className="flex justify-center gap-3 text-xs">
          <button
            disabled={page <= 1}
            onClick={() => update("page", String(page - 1))}
          >
            Précédente
          </button>
          <span>
            Page {page} sur {data.total_pages}
          </span>
          <button
            disabled={page >= data.total_pages}
            onClick={() => update("page", String(page + 1))}
          >
            Suivante
          </button>
        </nav>
      )}
    </div>
  );
}
