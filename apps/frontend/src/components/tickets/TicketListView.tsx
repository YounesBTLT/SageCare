import { useEffect, useState, useRef } from "react";
import { Link, useSearchParams, useLocation } from "react-router";
import {
  Plus,
  Search,
  SlidersHorizontal,
  Table2,
  Columns3,
  ArrowUp,
  ArrowDown,
  Ellipsis,
  UserRoundPlus,
  RefreshCw,
  GripVertical,
  X,
  ChevronLeft,
  ChevronRight,
  Inbox,
} from "lucide-react";
import { useAuth } from "@/features/auth/auth-context";
import { useTickets } from "@/hooks/useTickets";
import { ErrorState } from "../common/ErrorState";
import { LoadingState } from "../common/LoadingState";
import { TicketState, Urgency } from "../common/Design";
import { ticketStatusLabels, ticketPriorityLabels } from "@/utils/ticketLabels";
import {
  transitions,
  canAssignTicket,
  canTakeTicket,
} from "@/utils/ticketPermissions";
import { ticketService } from "@/services/ticketService";
import { userMessage } from "@/services/api-client";
import type {
  ApiTicketStatus,
  ApiTicketPriority,
  TicketListItem,
  TicketQueryParams,
} from "@/types/ticket";
import { QueueActions, type QueueSelection } from "./QueueActions";
import "./tickets.css";

const states = Object.keys(ticketStatusLabels) as ApiTicketStatus[];
const orders = {
  updated_at: "Dernière activité",
  created_at: "Création",
  priority: "Priorité",
  status: "Statut",
};
const sizes = [10, 20, 50, 100];
const fullName = (u: TicketListItem["assigned_technician"]) =>
  u ? [u.first_name, u.last_name].join(" ") : "Non affecté";
const date = (s: string) =>
  new Date(s).toLocaleDateString("fr-FR", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
export function TicketListView({
  role,
  assignedOnly = false,
}: {
  role: "admin" | "client" | "technician";
  assignedOnly?: boolean;
}) {
  const { user } = useAuth();
  const [url, setUrl] = useSearchParams();
  const { pathname, search } = useLocation();
  const back = pathname + search;
  const board = url.get("view") === "board";
  const status = states.find((s) => s === url.get("status"));
  const priority = Object.keys(ticketPriorityLabels).find(
    (p) => p === url.get("priority"),
  ) as ApiTicketPriority | undefined;
  const assigned = assignedOnly
    ? true
    : url.get("assigned") === "yes"
      ? true
      : url.get("assigned") === "no"
        ? false
        : undefined;
  const sort = (Object.keys(orders).find((s) => s === url.get("sort")) ||
    "updated_at") as keyof typeof orders;
  const order = url.get("order") === "asc" ? "asc" : "desc";
  const page = Math.max(1, Math.trunc(Number(url.get("page"))) || 1);
  const size = sizes.find((n) => n === Number(url.get("size"))) || 20;
  const [advanced, expand] = useState(
    !!url.get("product") || url.has("assigned"),
  );
  const [input, setInput] = useState(url.get("search") || "");
  const [product, setProduct] = useState(url.get("product") || "");
  const [selected, select] = useState<QueueSelection | null>(null);
  const [notice, notify] = useState("");
  const [failure, fail] = useState("");
  const [busy, setBusy] = useState(false);
  const [drag, setDrag] = useState<TicketListItem | null>(null);
  const [over, setOver] = useState("");
  const canvas = useRef<HTMLDivElement>(null);
  const params: TicketQueryParams = {
    page: board ? 1 : page,
    page_size: board ? 100 : size,
    sort_by: sort,
    sort_order: order,
    assigned,
    status,
    priority,
    search: url.get("search") || undefined,
    product: url.get("product") || undefined,
  };
  const { data, loading, error, reload } = useTickets(params, board);
  function update(changes: Record<string, string>, replace = false) {
    const next = new URLSearchParams(url);
    if (!("page" in changes)) next.delete("page");
    for (const [k, v] of Object.entries(changes))
      v ? next.set(k, v) : next.delete(k);
    setUrl(next, { replace });
  }
  useEffect(() => {
    setInput(url.get("search") || "");
    setProduct(url.get("product") || "");
  }, [url.get("search"), url.get("product")]);
  useEffect(() => {
    if (
      input.trim() === (url.get("search") || "") &&
      product.trim() === (url.get("product") || "")
    )
      return;
    const id = setTimeout(
      () => update({ search: input.trim(), product: product.trim() }, true),
      350,
    );
    return () => clearTimeout(id);
  }, [input, product, search]);
  useEffect(() => {
    setDrag(null);
    setOver("");
    select(null);
  }, [back]);
  useEffect(() => {
    if (
      !loading &&
      !error &&
      data &&
      !board &&
      page > Math.max(data.total_pages, 1)
    )
      update({ page: String(Math.max(1, data.total_pages)) }, true);
  }, [data, loading, error, board, page]);
  const reset = () => {
    setInput("");
    setProduct("");
    update({ status: "", priority: "", search: "", product: "", assigned: "" });
  };
  const filtered = Boolean(
    status ||
    priority ||
    product ||
    input ||
    (!assignedOnly && assigned !== undefined),
  );
  const done = (message: string) => {
    select(null);
    notify(message);
    fail("");
    void reload();
  };
  if (!user) return null;
  const take = async (t: TicketListItem) => {
    if (busy || !canTakeTicket(user, t)) return;
    setBusy(true);
    fail("");
    notify("");
    try {
      await ticketService.take(t.public_id);
      done(t.reference + " · Pris en charge");
    } catch (e) {
      fail(userMessage(e));
      void reload();
    } finally {
      setBusy(false);
    }
  };
  const open = (t: TicketListItem) => (
    <Link
      className="tk-subject"
      draggable={false}
      state={{ back }}
      to={`/${role}/tickets/${t.public_id}`}
    >
      <span className="tk-id">{t.reference}</span>
      <strong>{t.title}</strong>
      <small>{[t.product, t.category].filter(Boolean).join(" · ")}</small>
    </Link>
  );
  const owner = (t: TicketListItem) =>
    canAssignTicket(user, t) ? (
      <button
        className="tk-link"
        title="Modifier l’affectation"
        onClick={() => select({ ticket: t, assign: true })}
      >
        <UserRoundPlus size={15} />
        {t.assigned_technician ? fullName(t.assigned_technician) : "Affecter"}
      </button>
    ) : canTakeTicket(user, t) ? (
      <button className="tk-link" disabled={busy} onClick={() => void take(t)}>
        Prendre en charge
      </button>
    ) : (
      <span>{fullName(t.assigned_technician)}</span>
    );
  const actions = (t: TicketListItem) => (
    <button
      className="sc-icon"
      disabled={busy}
      title="Actions rapides"
      aria-label={"Actions rapides " + t.reference}
      onClick={() => select({ ticket: t })}
    >
      <Ellipsis size={19} />
    </button>
  );
  const header = (key: keyof typeof orders) => (
    <th
      aria-sort={
        sort === key ? (order === "asc" ? "ascending" : "descending") : "none"
      }
    >
      <button
        onClick={() =>
          update({
            sort: key,
            order: sort === key && order === "desc" ? "asc" : "desc",
          })
        }
      >
        {orders[key]}
        {sort === key &&
          (order === "asc" ? <ArrowUp size={14} /> : <ArrowDown size={14} />)}
      </button>
    </th>
  );
  const allowed = drag ? transitions(user, drag) : [];
  const count = data?.total || 0;
  const pages = Math.max(1, data?.total_pages || 1);
  return (
    <div className="tk-queue p-6">
      <div className="tk-line">
        <div>
          <h1 className="text-xl font-bold">
            {role === "client" || assignedOnly
              ? "Mes tickets"
              : "Tous les tickets"}
          </h1>
          <p aria-live="polite">
            {loading
              ? "Recherche…"
              : error
                ? "Liste indisponible"
                : count +
                  " ticket" +
                  (count > 1 ? "s" : "") +
                  (filtered ? " · sélection filtrée" : "")}
          </p>
        </div>
        <div className="tk-row">
          <div className="tk-switch">
            {[false, true].map((b) => (
              <button
                key={String(b)}
                onClick={() => update({ view: b ? "board" : "" })}
                aria-pressed={b === board}
              >
                {b ? <Columns3 size={16} /> : <Table2 size={16} />}
                {b ? "Kanban" : "Liste"}
              </button>
            ))}
          </div>
          <button
            className="tk-btn"
            aria-label="Actualiser"
            title="Actualiser"
            disabled={loading}
            onClick={() => void reload()}
          >
            <RefreshCw size={16} />
          </button>
          {role === "client" && (
            <Link
              state={{ back }}
              to="/client/tickets/new"
              className="tk-btn tk-primary"
            >
              <Plus size={17} />
              Nouveau ticket
            </Link>
          )}
        </div>
      </div>
      <section className="tk-tools" aria-label="Recherche et filtres">
        <div className="tk-row">
          <div className="tk-search">
            <Search size={17} />
            <input
              type="search"
              aria-label="Rechercher"
              aria-keyshortcuts="Control+/ Meta+/"
              placeholder="Rechercher…"
              aria-description="Référence, titre, produit ou description"
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
          </div>
          <select
            aria-label="Statut"
            value={status || ""}
            onChange={(e) => update({ status: e.target.value })}
          >
            <option value="">Tous les statuts</option>
            {states.map((s) => (
              <option key={s} value={s}>
                {ticketStatusLabels[s]}
              </option>
            ))}
          </select>
          <select
            aria-label="Priorité"
            value={priority || ""}
            onChange={(e) => update({ priority: e.target.value })}
          >
            <option value="">Toutes les priorités</option>
            {Object.entries(ticketPriorityLabels).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
          <button
            className="tk-btn"
            aria-expanded={advanced}
            onClick={() => expand(!advanced)}
          >
            <SlidersHorizontal size={15} />
            Filtres
            {product || (!assignedOnly && assigned !== undefined) ? " •" : ""}
          </button>
          {filtered && (
            <button className="tk-link" onClick={reset}>
              <X size={15} />
              Réinitialiser
            </button>
          )}
        </div>
        {advanced && (
          <div className="tk-row tk-extra">
            <label>
              Produit exact
              <input
                maxLength={255}
                placeholder="Nom du produit"
                value={product}
                onChange={(e) => setProduct(e.target.value)}
              />
            </label>
            {!assignedOnly && (
              <label>
                Affectation
                <select
                  value={url.get("assigned") || ""}
                  onChange={(e) => update({ assigned: e.target.value })}
                >
                  <option value="">Toutes</option>
                  <option value="no">Non affectés</option>
                  <option value="yes">
                    {role === "technician" ? "Mes tickets" : "Affectés"}
                  </option>
                </select>
              </label>
            )}
          </div>
        )}
      </section>
      <div className="tk-line tk-sort">
        <div className="tk-row">
          <button aria-pressed={!filtered} onClick={reset}>
            Tous
          </button>
          {(["open", "in_progress", "waiting_client"] as const).map((s) => (
            <button
              key={s}
              aria-pressed={status === s}
              onClick={() => update({ status: status === s ? "" : s })}
            >
              {ticketStatusLabels[s]}
            </button>
          ))}
          <button
            aria-pressed={priority === "critical"}
            onClick={() =>
              update({ priority: priority === "critical" ? "" : "critical" })
            }
          >
            Critiques
          </button>
        </div>
        <div className="tk-row">
          <select
            aria-label="Trier par"
            value={sort}
            onChange={(e) => update({ sort: e.target.value })}
          >
            {Object.entries(orders).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
          <button
            className="tk-btn"
            aria-label={
              order === "asc"
                ? "Passer en ordre décroissant"
                : "Passer en ordre croissant"
            }
            onClick={() => update({ order: order === "asc" ? "desc" : "asc" })}
          >
            {order === "asc" ? <ArrowUp size={16} /> : <ArrowDown size={16} />}
          </button>
        </div>
      </div>
      {notice && (
        <div role="status" className="tk-line tk-notice">
          {notice}
          <button aria-label="Masquer" onClick={() => notify("")}>
            <X size={15} />
          </button>
        </div>
      )}
      {failure && <ErrorState message={failure} />}
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message={userMessage(error)}
          onRetry={() => void reload()}
        />
      ) : !data?.items.length ? (
        <div className="tk-empty">
          <Inbox size={30} />
          {filtered
            ? "Aucun ticket ne correspond à ces filtres."
            : "Aucun ticket dans cette file."}
          {!filtered && role === "client" && (
            <Link className="tk-link" to="/client/tickets/new" state={{ back }}>
              Créer une demande de support
            </Link>
          )}
          {filtered && (
            <button className="tk-link" onClick={reset}>
              Effacer les filtres
            </button>
          )}
        </div>
      ) : board ? (
        <div>
          <div className="tk-line tk-help">
            <p>
              {status
                ? "Un seul statut est affiché. Effacez le filtre pour voir toutes les cartes."
                : "Utilisez les actions rapides de la carte ou glissez-la vers une colonne autorisée."}
            </p>
            <div className="tk-row">
              {[-1, 1].map((direction) => (
                <button
                  className="tk-btn"
                  key={direction}
                  aria-label={
                    direction < 0
                      ? "Colonnes précédentes"
                      : "Colonnes suivantes"
                  }
                  onClick={() =>
                    canvas.current?.scrollBy({ left: direction * 298 })
                  }
                >
                  {direction < 0 ? (
                    <ChevronLeft size={16} />
                  ) : (
                    <ChevronRight size={16} />
                  )}
                </button>
              ))}
            </div>
          </div>
          <div
            className="tk-board"
            ref={canvas}
            aria-label="Colonnes Kanban"
            tabIndex={0}
          >
            {states.map((s) => {
              const items = data.items.filter((t) => t.status === s);
              const ok = allowed.includes(s);
              return (
                <section
                  key={s}
                  data-drop={
                    ok
                      ? over === s
                        ? "over"
                        : "allowed"
                      : drag
                        ? "blocked"
                        : ""
                  }
                  onDragOver={(e) => {
                    if (ok) {
                      e.preventDefault();
                      e.dataTransfer.dropEffect = "move";
                      setOver(s);
                    }
                  }}
                  onDragLeave={(e) => {
                    if (!(
                      e.relatedTarget instanceof Node &&
                      e.currentTarget.contains(e.relatedTarget)
                    ))
                      setOver("");
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    if (
                      drag &&
                      ok &&
                      e.dataTransfer.getData("text/plain") === drag.public_id
                    )
                      select({ ticket: drag, target: s });
                    setDrag(null);
                    setOver("");
                  }}
                >
                  <div className="tk-line">
                    <TicketState status={s} />
                    <b>{items.length}</b>
                  </div>
                  {items.map((t) => {
                    const movable = !busy && transitions(user, t).length > 0;
                    return (
                      <article
                        key={t.public_id}
                        draggable={movable}
                        onDragStart={(e) => {
                          if (!movable) {
                            e.preventDefault();
                            return;
                          }
                          e.dataTransfer.setData("text/plain", t.public_id);
                          e.dataTransfer.effectAllowed = "move";
                          setDrag(t);
                        }}
                        onDragEnd={() => {
                          setDrag(null);
                          setOver("");
                        }}
                      >
                        <div className="tk-line">
                          <div className="tk-row">
                            {movable && <GripVertical size={15} />}
                            <Urgency priority={t.priority} />
                          </div>
                          {actions(t)}
                        </div>
                        {open(t)}
                        {role !== "client" && (
                          <small>{fullName(t.client)}</small>
                        )}
                        <div className="tk-line">
                          {owner(t)}
                          <small>{date(t.updated_at)}</small>
                        </div>
                      </article>
                    );
                  })}
                  {!items.length && (
                    <p>
                      {status && status !== s ? "Hors filtre" : "Aucun ticket"}
                    </p>
                  )}
                </section>
              );
            })}
          </div>
        </div>
      ) : (
        <>
          <div className="tk-table">
            <table>
              <thead>
                <tr>
                  <th>Ticket</th>
                  {role !== "client" && <th>Client</th>}
                  <th>Technicien</th>
                  {header("priority")}
                  {header("status")}
                  {header(sort === "created_at" ? "created_at" : "updated_at")}
                  <th>
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((t) => (
                  <tr key={t.public_id}>
                    <td>{open(t)}</td>
                    {role !== "client" && (
                      <td data-label="Client">{fullName(t.client)}</td>
                    )}
                    <td data-label="Technicien">{owner(t)}</td>
                    <td>
                      <Urgency priority={t.priority} />
                    </td>
                    <td>
                      <TicketState status={t.status} />
                    </td>
                    <td>
                      <time
                        title={new Date(
                          sort === "created_at" ? t.created_at : t.updated_at,
                        ).toLocaleString("fr-FR")}
                      >
                        {date(
                          sort === "created_at" ? t.created_at : t.updated_at,
                        )}
                      </time>
                    </td>
                    <td>{actions(t)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <nav className="tk-line" aria-label="Pagination des tickets">
            <div className="tk-row">
              <select
                aria-label="Tickets par page"
                value={size}
                onChange={(e) => update({ size: e.target.value })}
              >
                {sizes.map((n) => (
                  <option value={n} key={n}>
                    {n} par page
                  </option>
                ))}
              </select>
              {(page - 1) * size + 1}–{Math.min(page * size, count)} sur {count}
            </div>
            <div className="tk-row">
              <button
                disabled={page <= 1}
                aria-label="Page précédente"
                onClick={() => update({ page: String(page - 1) })}
              >
                <ChevronLeft size={15} />
              </button>
              {Array.from(
                { length: Math.min(5, pages) },
                (_, i) => Math.max(1, Math.min(page - 2, pages - 4)) + i,
              ).map((n) => (
                <button
                  aria-current={page === n ? "page" : undefined}
                  key={n}
                  onClick={() => update({ page: String(n) })}
                >
                  {n}
                </button>
              ))}
              <button
                disabled={page >= pages}
                aria-label="Page suivante"
                onClick={() => update({ page: String(page + 1) })}
              >
                <ChevronRight size={15} />
              </button>
            </div>
          </nav>
        </>
      )}
      {selected && (
        <QueueActions
          selection={selected}
          user={user}
          back={back}
          close={() => select(null)}
          done={done}
        />
      )}
    </div>
  );
}
