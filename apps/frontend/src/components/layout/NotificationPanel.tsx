import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useAuth } from "@/features/auth/auth-context";
import { useNotificationCount } from "@/features/notifications/notification-context";
import { notificationService } from "@/services/notificationService";
import type { NotificationItem } from "@/types/notification";
import {
  formatNotificationDate,
  getNotificationTarget,
} from "@/utils/notificationUtils";
export function NotificationPanel({ onClose }: { onClose: () => void }) {
  const { user } = useAuth(),
    { unreadCount, markOneReadLocally, markAllReadLocally } =
      useNotificationCount(),
    navigate = useNavigate();
  const [items, setItems] = useState<NotificationItem[]>([]),
    [loading, setLoading] = useState(true),
    [error, setError] = useState<unknown>(null),
    [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await notificationService.list({
        page: 1,
        page_size: 5,
        sort_order: "desc",
      });
      setItems(
        user?.role === "client"
          ? data.items.filter(
              (item) => item.notification_type !== "ticket_internal_event",
            )
          : data.items,
      );
    } catch (reason) {
      setError(reason);
    } finally {
      setLoading(false);
    }
  }, [user?.role]);
  useEffect(() => {
    void load();
    const close = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [load, onClose]);
  const open = async (item: NotificationItem) => {
    if (!item.is_read)
      try {
        await notificationService.markRead(item.public_id);
        setItems((current) =>
          current.map((value) =>
            value.public_id === item.public_id
              ? { ...value, is_read: true }
              : value,
          ),
        );
        markOneReadLocally();
      } catch {
        /* La navigation reste disponible; prochain refresh réparera le compteur. */
      }
    const target = user ? getNotificationTarget(item, user.role) : null;
    if (target) navigate(target);
    onClose();
  };
  const readAll = async () => {
    setBusy(true);
    try {
      await notificationService.markAllRead();
      setItems((current) =>
        current.map((item) => ({ ...item, is_read: true })),
      );
      markAllReadLocally();
    } catch (reason) {
      setError(reason);
    } finally {
      setBusy(false);
    }
  };
  const all = user ? `/${user.role}/notifications` : "/";
  return (
    <div
      role="dialog"
      aria-label="Notifications"
      className="sc-pop fixed inset-x-3 top-[64px] max-h-[75dvh] overflow-auto sm:absolute sm:left-auto sm:right-0 sm:top-11 sm:w-96 bg-white rounded-2xl shadow-xl border border-slate-200 py-2 z-50"
    >
      <div className="px-4 py-2.5 border-b flex justify-between items-center">
        <p className="font-semibold text-xs text-slate-700">Notifications</p>
        <button
          disabled={!unreadCount || busy}
          onClick={() => void readAll()}
          className="text-[11px] text-[#1B4F8A] disabled:opacity-40"
        >
          Tout marquer comme lu
        </button>
      </div>
      {loading ? (
        <LoadingState />
      ) : error ? (
        <div className="p-2">
          <ErrorState
            message="Les notifications sont temporairement indisponibles."
            onRetry={() => void load()}
          />
        </div>
      ) : items.length === 0 ? (
        <p className="p-6 text-center text-xs text-slate-500">
          Vous n’avez aucune notification.
        </p>
      ) : (
        items.map((item) => (
          <button
            key={item.public_id}
            onClick={() => void open(item)}
            className={`w-full px-4 py-3 hover:bg-slate-50 flex items-start gap-3 text-left ${item.is_read ? "opacity-70" : "bg-blue-50/40"}`}
          >
            <span
              className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${item.is_read ? "bg-slate-300" : "bg-blue-500"}`}
            />
            <span className="min-w-0">
              <span className="block text-xs font-semibold text-slate-700 truncate">
                {item.title}
              </span>
              <span className="block text-[11px] text-slate-600 line-clamp-2">
                {item.message}
              </span>
              <span className="block text-[10px] text-slate-400 mt-1">
                {formatNotificationDate(item.created_at)}
              </span>
            </span>
          </button>
        ))
      )}
      <div className="border-t px-4 py-2 text-center">
        <Link
          to={all}
          onClick={onClose}
          className="text-xs font-semibold text-[#1B4F8A]"
        >
          Voir toutes les notifications
        </Link>
      </div>
    </div>
  );
}
