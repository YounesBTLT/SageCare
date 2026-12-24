import { useState, useEffect, useRef, useCallback } from "react";
import { Bell, Menu, Search, ChevronRight, X } from "lucide-react";
import { Link, useLocation } from "react-router";
import { ThemeButton } from "../common/Design";
import { navigationByRole } from "./navigation";
import { NotificationPanel } from "./NotificationPanel";
import { UserMenu } from "./UserMenu";
import type { UserRole } from "@/types/user";
import { useNotificationCount } from "@/features/notifications/notification-context";

export function Topbar({
  role,
  onOpenMenu,
}: {
  role: UserRole;
  onOpenMenu: () => void;
}) {
  const [menu, setMenu] = useState<"open" | "closing" | "closed">("closed");
  const open = menu === "open",
    exiting = menu === "closing";
  useEffect(() => {
    if (!exiting) return;
    const timer = window.setTimeout(() => setMenu("closed"), 135);
    return () => clearTimeout(timer);
  }, [exiting]);
  const [query, setQuery] = useState("");
  const { unreadCount } = useNotificationCount();
  const { pathname } = useLocation();
  const search = useRef<HTMLDialogElement>(null);
  const bell = useRef<HTMLDivElement>(null);
  const close = useCallback(() => {
    setMenu((current) =>
      current !== "open"
        ? current
        : window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
          ? "closed"
          : "closing",
    );
  }, []);
  const links = navigationByRole[role];
  const active =
    links.find((i) => i.href === pathname) ??
    links.find((i) => pathname.startsWith(i.href + "/"));
  const normalize = (s: string) =>
    s
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .trim();
  const matches = links.filter((i) =>
    normalize(i.label).includes(normalize(query)),
  );
  function showSearch() {
    setMenu("closed");
    setQuery("");
    search.current?.showModal();
    search.current?.querySelector("input")?.focus();
  }
  useEffect(() => {
    function keys(e: KeyboardEvent) {
      if (
        e.defaultPrevented ||
        e.isComposing ||
        e.repeat ||
        document.querySelector("dialog[open],[role=dialog][aria-modal=true]")
      )
        return;
      if (
        e.altKey ||
        (e.shiftKey && e.key !== "/") ||
        (e.target instanceof Element &&
          e.target.closest("input,textarea,select,[contenteditable]"))
      )
        return;
      if ((e.ctrlKey || e.metaKey) && e.key === "/") {
        const field =
          document.querySelector<HTMLInputElement>(".tk-search input, #solution-search");
        if (field) {
          e.preventDefault();
          close();
          field.focus();
          field.select();
        }
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        showSearch();
      }
    }
    function outside(e: PointerEvent) {
      if (!bell.current?.contains(e.target as Node)) close();
    }
    document.addEventListener("keydown", keys);
    document.addEventListener("pointerdown", outside);
    return () => {
      document.removeEventListener("keydown", keys);
      document.removeEventListener("pointerdown", outside);
    };
  }, [close]);
  return (
    <header className="sc-top">
      <button
        type="button"
        onClick={onOpenMenu}
        aria-label="Ouvrir le menu"
        className="lg:hidden p-2"
      >
        <Menu size={20} />
      </button>
      <div className="sc-crumb">
        <span>SageCare</span>
        <ChevronRight size={14} />
        <strong>
          {active?.label ??
            (pathname.includes("notifications")
              ? "Notifications"
              : "Mon profil")}
        </strong>
      </div>
      <button
        className="sc-finder"
        aria-label="Recherche globale"
        aria-keyshortcuts="Control+k Meta+k"
        onClick={showSearch}
      >
        <Search size={17} />
        <span>Rechercher une page</span>
        <kbd>Ctrl K</kbd>
      </button>
      <dialog
        className="sc-command"
        aria-label="Rechercher une page"
        ref={search}
        onKeyDown={(event) => {
          if (event.nativeEvent.isComposing) return;
          const input = search.current?.querySelector("input");
          const results = Array.from(
            search.current?.querySelectorAll("nav a") ?? [],
          );
          if (event.key === "Enter" && event.target === input) {
            event.preventDefault();
            (results[0] as HTMLElement)?.click();
            return;
          }
          if (!input || !["ArrowDown", "ArrowUp"].includes(event.key)) return;
          const entries = [input, ...results] as HTMLElement[];
          event.preventDefault();
          entries[
            (entries.indexOf(event.target as HTMLElement) +
              (event.key === "ArrowDown" ? 1 : -1) +
              entries.length) %
              entries.length
          ]?.focus();
        }}
        onClick={(e) => {
          if (e.target === search.current) search.current?.close();
        }}
      >
        <div>
          <div className="flex items-center gap-3 p-4 border-b">
            <Search size={18} />
            <input
              value={query}
              aria-label="Rechercher une page"
              placeholder="Rechercher une page…"
              onChange={(e) => setQuery(e.target.value)}
            />
            <button
              onClick={() => search.current?.close()}
              aria-label="Fermer la recherche"
            >
              <X size={18} />
            </button>
          </div>
          <nav>
            {matches.map(({ href, label, icon: Icon }) => (
              <Link
                key={href}
                to={href}
                onClick={() => search.current?.close()}
              >
                <Icon size={18} />
                {label}
              </Link>
            ))}
            {!matches.length && (
              <div className="sc-empty">
                <p>Aucune page trouvée.</p>
                <button
                  className="tk-link"
                  onClick={() => {
                    setQuery("");
                    search.current?.querySelector("input")?.focus();
                  }}
                >
                  Effacer la recherche
                </button>
              </div>
            )}
          </nav>
          <footer className="sc-keys">
            <span>
              <kbd>↑ ↓</kbd> Parcourir
            </span>
            <span>
              <kbd>Entrée</kbd> Ouvrir
            </span>
            <span>
              <kbd>Échap</kbd> Fermer
            </span>
            {pathname.endsWith("/tickets") ||
            pathname.endsWith("/tickets/assigned") ? (
              <span>
                <kbd>Ctrl /</kbd> Filtrer les tickets
              </span>
            ) : null}
          </footer>
        </div>
      </dialog>
      <ThemeButton />
      <div className="relative" ref={bell}>
        <button
          className="sc-icon relative"
          onClick={() => (open ? close() : setMenu("open"))}
          data-hint="Notifications"
          aria-label="Afficher les notifications"
          aria-expanded={open}
        >
          <Bell size={19} />
          {unreadCount > 0 && (
            <span
              className="sc-count"
              aria-label={`${unreadCount} notifications non lues`}
            >
              {unreadCount > 99 ? "99+" : unreadCount}
            </span>
          )}
        </button>
        {(open || exiting) && (
          <div
            ref={(node) => {
              node?.toggleAttribute("inert", !open);
            }}
            data-exit={exiting}
          >
            <NotificationPanel onClose={close} />
          </div>
        )}
      </div>
      <UserMenu role={role} />
    </header>
  );
}
