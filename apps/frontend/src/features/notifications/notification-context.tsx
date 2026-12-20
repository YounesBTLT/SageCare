import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useAuth } from "@/features/auth/auth-context";
import { notificationService } from "@/services/notificationService";

interface NotificationValue {
  unreadCount: number;
  loading: boolean;
  error: unknown;
  reloadCount: () => Promise<void>;
  markOneReadLocally: () => void;
  markAllReadLocally: () => void;
}

const NotificationContext = createContext<NotificationValue | null>(null);

export function NotificationProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const userId = user?.public_id ?? null;
  const loadedUserRef = useRef<string | null>(null);
  const currentUserRef = useRef<string | null>(userId);
  const [unreadCount, setCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);

  currentUserRef.current = userId;

  const reloadCount = useCallback(async () => {
    if (!userId) {
      setCount(0);
      setError(null);
      return;
    }

    const requestedUserId = userId;
    setLoading(true);
    try {
      const data = await notificationService.count();
      if (currentUserRef.current === requestedUserId) {
        setCount(data.unread_count);
        setError(null);
      }
    } catch (reason) {
      if (currentUserRef.current === requestedUserId) setError(reason);
    } finally {
      if (currentUserRef.current === requestedUserId) setLoading(false);
    }
  }, [userId]);

  useEffect(() => {
    if (!userId) {
      loadedUserRef.current = null;
      setCount(0);
      setLoading(false);
      setError(null);
      return;
    }

    if (loadedUserRef.current === userId) return;
    loadedUserRef.current = userId;
    void reloadCount();
  }, [userId, reloadCount]);

  const markOneReadLocally = useCallback(() => {
    setCount((count) => Math.max(0, count - 1));
  }, []);
  const markAllReadLocally = useCallback(() => setCount(0), []);

  const value = useMemo(
    () => ({
      unreadCount,
      loading,
      error,
      reloadCount,
      markOneReadLocally,
      markAllReadLocally,
    }),
    [unreadCount, loading, error, reloadCount, markOneReadLocally, markAllReadLocally],
  );

  return <NotificationContext.Provider value={value}>{children}</NotificationContext.Provider>;
}

export function useNotificationCount() {
  const value = useContext(NotificationContext);
  if (!value) throw new Error("useNotificationCount doit être utilisé dans NotificationProvider");
  return value;
}
