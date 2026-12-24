import { useEffect, useState } from "react";
import { Activity, ChevronDown, ChevronUp, Search } from "lucide-react";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { auditLogService } from "@/services/auditLogService";
import { userMessage } from "@/services/api-client";
import type {
  AuditLog,
  AuditLogList,
  AuditSeverity,
  AuditStatus,
} from "@/types/auditLog";
const resources = [
  "authentication",
  "user",
  "ticket",
  "attachment",
  "assistant_ai",
  "system",
];
const labels: Record<string, string> = {
  SUCCESS: "Succès",
  FAILURE: "Échec",
  INFO: "Information",
  WARNING: "Attention",
  ERROR: "Erreur",
  CRITICAL: "Critique",
  authentication: "Authentification",
  user: "Utilisateur",
  ticket: "Ticket",
  attachment: "Pièce jointe",
  assistant_ai: "Assistant IA",
  system: "Système",
  client: "Client",
  technician: "Technicien",
  admin: "Administrateur",
};
const label = (value: string) =>
  labels[value] ??
  value
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/^./, (letter) => letter.toUpperCase());
export function AdminLogsPage() {
  const [data, setData] = useState<AuditLogList | null>(null),
    [loading, setLoading] = useState(true),
    [error, setError] = useState<unknown>(null),
    [page, setPage] = useState(1),
    [searchInput, setSearchInput] = useState(""),
    [search, setSearch] = useState(""),
    [action, setAction] = useState(""),
    [resource, setResource] = useState(""),
    [severity, setSeverity] = useState<AuditSeverity | "">(""),
    [status, setStatus] = useState<AuditStatus | "">(""),
    [date, setDate] = useState(""),
    [expanded, setExpanded] = useState<string | null>(null),
    [reload, setReload] = useState(0);
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput.trim());
      setPage(1);
    }, 350);
    return () => clearTimeout(timer);
  }, [searchInput]);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    auditLogService
      .list({
        page,
        page_size: 25,
        search: search || undefined,
        action: action || undefined,
        resource_type: resource || undefined,
        severity: severity || undefined,
        status: status || undefined,
        date_from: date ? `${date}T00:00:00Z` : undefined,
        date_to: date ? `${date}T23:59:59Z` : undefined,
        sort_order: "desc",
      })
      .then((value) => active && setData(value))
      .catch((reason) => active && setError(reason))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [page, search, action, resource, severity, status, date, reload]);
  const reset = () => {
    setSearchInput("");
    setSearch("");
    setAction("");
    setResource("");
    setSeverity("");
    setStatus("");
    setDate("");
    setPage(1);
  };
  return (
    <div className="p-6 space-y-5">
      <header>
        <h1 className="flex items-center gap-2 text-xl font-bold">
          <Activity size={20} />
          Journaux d’activité
        </h1>
        <p className="mt-1 text-xs text-slate-500">
          Historique métier et sécurité de SageCare · {data?.total || 0}{" "}
          événements
        </p>
      </header>
      <section
        aria-label="Filtres des journaux"
        className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 md:grid-cols-3 xl:grid-cols-7"
      >
        <label className="relative xl:col-span-2">
          <span className="sr-only">Rechercher</span>
          <Search size={14} className="absolute left-3 top-3 text-slate-400" />
          <input
            value={searchInput}
            onChange={(event) => setSearchInput(event.target.value)}
            placeholder="Ticket, email, action…"
            className="w-full rounded-xl border py-2.5 pl-9 pr-3 text-xs"
          />
        </label>
        <input
          aria-label="Action"
          value={action}
          onChange={(event) => {
            setAction(event.target.value.toUpperCase());
            setPage(1);
          }}
          placeholder="Action"
          className="rounded-xl border px-3 py-2 text-xs"
        />
        <select
          aria-label="Ressource"
          value={resource}
          onChange={(event) => {
            setResource(event.target.value);
            setPage(1);
          }}
          className="rounded-xl border px-3 py-2 text-xs"
        >
          <option value="">Toutes les ressources</option>
          {resources.map((value) => (
            <option key={value} value={value}>
              {label(value)}
            </option>
          ))}
        </select>
        <select
          aria-label="Niveau"
          value={severity}
          onChange={(event) => {
            setSeverity(event.target.value as AuditSeverity | "");
            setPage(1);
          }}
          className="rounded-xl border px-3 py-2 text-xs"
        >
          <option value="">Tous les niveaux</option>
          {["INFO", "WARNING", "ERROR", "CRITICAL"].map((value) => (
            <option key={value}>{value}</option>
          ))}
        </select>
        <select
          aria-label="Statut"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as AuditStatus | "");
            setPage(1);
          }}
          className="rounded-xl border px-3 py-2 text-xs"
        >
          <option value="">Tous les statuts</option>
          <option value="SUCCESS">Succès</option>
          <option value="FAILURE">Échec</option>
        </select>
        <input
          aria-label="Date"
          type="date"
          value={date}
          onChange={(event) => {
            setDate(event.target.value);
            setPage(1);
          }}
          className="rounded-xl border px-3 py-2 text-xs"
        />
        <button
          onClick={reset}
          className="text-xs font-medium text-[#1B4F8A] xl:col-start-7"
        >
          Réinitialiser
        </button>
      </section>
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          message={userMessage(error)}
          onRetry={() => setReload((value) => value + 1)}
        />
      ) : !data?.items.length ? (
        <div className="rounded-2xl border bg-white p-12 text-center text-sm text-slate-500">
          Aucun événement trouvé.
        </div>
      ) : (
        <>
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
            <div
              className="overflow-x-auto"
              role="region"
              aria-label="Événements du journal"
              tabIndex={0}
            >
              <table
                aria-label="Journal d’activité"
                className="sc-records sc-audit w-full text-left text-xs"
              >
                <thead className="bg-slate-50 text-slate-500">
                  <tr>
                    {[
                      "Date",
                      "Utilisateur",
                      "Rôle",
                      "Action",
                      "Ressource",
                      "Description",
                      "Statut",
                      "Niveau",
                      "",
                    ].map((value) => (
                      <th
                        scope="col"
                        key={value}
                        className="px-3 py-3 font-semibold"
                      >
                        {value}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((item) => (
                    <LogRow
                      key={item.public_id}
                      item={item}
                      open={expanded === item.public_id}
                      onToggle={() =>
                        setExpanded(
                          expanded === item.public_id ? null : item.public_id,
                        )
                      }
                    />
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <nav className="flex justify-center gap-3 text-xs">
            <button
              disabled={page <= 1}
              onClick={() => setPage((value) => value - 1)}
            >
              Précédente
            </button>
            <span>
              Page {page} sur {data.total_pages}
            </span>
            <button
              disabled={page >= data.total_pages}
              onClick={() => setPage((value) => value + 1)}
            >
              Suivante
            </button>
          </nav>
        </>
      )}
    </div>
  );
}
function LogRow({
  item,
  open,
  onToggle,
}: {
  item: AuditLog;
  open: boolean;
  onToggle: () => void;
}) {
  const actor = item.actor
    ? `${item.actor.first_name} ${item.actor.last_name}`
    : item.actor_email || "Système";
  return (
    <>
      <tr className="border-t align-top">
        <td className="whitespace-nowrap px-3 py-3">
          {new Date(item.created_at).toLocaleString("fr-FR")}
        </td>
        <td className="px-3 py-3">
          <div>{actor}</div>
          <div className="text-[10px] text-slate-400">{item.actor_email}</div>
        </td>
        <td className="px-3 py-3">
          {item.actor_role ? label(item.actor_role.toLowerCase()) : "—"}
        </td>
        <td className="px-3 py-3 font-mono text-[11px] text-[#1B4F8A]">
          {item.action}
        </td>
        <td className="px-3 py-3">
          {label(item.resource_type)}
          {item.resource_id && (
            <div
              className="max-w-28 truncate text-[10px] text-slate-400"
              title={item.resource_id}
            >
              #{item.resource_id}
            </div>
          )}
        </td>
        <td className="max-w-sm whitespace-normal px-3 py-3">
          {item.description}
        </td>
        <td className="px-3 py-3">
          <Badge value={item.status} />
        </td>
        <td className="px-3 py-3">
          <Badge value={item.severity} />
        </td>
        <td className="px-3 py-3">
          <button
            aria-expanded={open}
            aria-controls={open ? `event-${item.public_id}` : undefined}
            aria-label={`Détails ${item.action}`}
            onClick={onToggle}
          >
            {open ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
          </button>
        </td>
      </tr>
      {open && (
        <tr id={`event-${item.public_id}`} className="bg-slate-50">
          <td colSpan={9} className="px-4 py-3">
            <div className="grid gap-2 text-[11px] md:grid-cols-3">
              <p>
                <b>Identifiant :</b> {item.public_id}
              </p>
              <p>
                <b>Adresse IP :</b> {item.ip_address || "Non disponible"}
              </p>
              <p>
                <b>Date ISO :</b> {item.created_at}
              </p>
            </div>
            {item.metadata && (
              <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-slate-900 p-3 text-xs text-slate-100">
                {JSON.stringify(item.metadata, null, 2)}
              </pre>
            )}
          </td>
        </tr>
      )}
    </>
  );
}
function Badge({ value }: { value: string }) {
  const danger = ["FAILURE", "ERROR", "CRITICAL"].includes(value),
    warning = value === "WARNING";
  return (
    <span
      className={`rounded-full px-2 py-1 text-[10px] font-semibold ${danger ? "bg-red-50 text-red-700" : warning ? "bg-amber-50 text-amber-700" : "bg-emerald-50 text-emerald-700"}`}
    >
      {label(value)}
    </span>
  );
}
