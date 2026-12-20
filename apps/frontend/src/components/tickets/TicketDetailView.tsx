import { useCallback, useEffect, useState } from "react";
import { ChevronLeft } from "lucide-react";
import { Link, useParams } from "react-router";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { TicketHistoryPanel } from "@/components/tickets/TicketHistoryPanel";
import { TicketAttachmentsPanel } from "@/components/tickets/TicketAttachmentsPanel";
import { AdminTicketAssignment } from "@/components/tickets/AdminTicketAssignment";
import { useAuth } from "@/features/auth/auth-context";
import { ApiError, userMessage } from "@/services/api-client";
import { ticketService } from "@/services/ticketService";
import type { ApiTicketPriority, ApiTicketStatus, TicketDetail } from "@/types/ticket";
import { canAssignTicket, canChangeTicketPriority, canEditTicket, canTakeTicket, transitions } from "@/utils/ticketPermissions";
import { getTicketPriorityLabel, getTicketStatusLabel, ticketPriorityLabels } from "@/utils/ticketLabels";

export function TicketDetailView({ role }: { role: "client" | "technician" | "admin" }) {
  const { ticketId } = useParams<{ ticketId: string }>();
  const { user } = useAuth();
  const [ticket, setTicket] = useState<TicketDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [summary, setSummary] = useState("");
  const [activityRefresh, setActivityRefresh] = useState(0);
  const load = useCallback(async () => {
    if (!ticketId) return;
    setLoading(true); setError(null);
    try { setTicket(await ticketService.get(ticketId)); } catch (reason) { setError(reason); }
    finally { setLoading(false); }
  }, [ticketId]);
  useEffect(() => { void load(); }, [load]);
  const action = async (request: () => Promise<TicketDetail>) => {
    setBusy(true); setError(null);
    try { setTicket(await request()); setActivityRefresh(value => value + 1); } catch (reason) { setError(reason); }
    finally { setBusy(false); }
  };
  const assign = async (technicianId: string) => {
    if (!ticket) return;
    setBusy(true);
    try {
      setTicket(await ticketService.assign(ticket.public_id, technicianId));
      setActivityRefresh(value => value + 1);
    } finally {
      setBusy(false);
    }
  };
  if (loading) return <LoadingState />;
  if (error && !ticket) {
    const status = error instanceof ApiError ? error.status : 0;
    return <div className="p-6"><ErrorState message={status === 404 ? "Ce ticket n’est plus disponible." : status === 403 ? "Vous n’avez pas accès à ce ticket." : userMessage(error)} onRetry={() => void load()} /></div>;
  }
  if (!ticket || !user) return null;
  const allowed = transitions(user, ticket);
  const applyStatus = (status: ApiTicketStatus) => {
    if (["closed", "cancelled"].includes(status) && !window.confirm(`Confirmer : ${getTicketStatusLabel(status)} ?`)) return;
    if (status === "resolved") {
      if (summary.trim().length < 3) { setError(new Error("Un résumé de résolution est requis.")); return; }
      void action(() => ticketService.resolve(ticket.public_id, summary.trim())); return;
    }
    void action(() => status === "closed" ? ticketService.close(ticket.public_id) : ticketService.status(ticket.public_id, status));
  };
  return <div className="p-6 max-w-6xl mx-auto space-y-5">
    <Link to={`/${role}/tickets`} className="inline-flex gap-1 text-xs text-slate-500"><ChevronLeft size={13} />Retour aux tickets</Link>
    {!!error && <ErrorState message={error instanceof Error && !(error instanceof ApiError) ? error.message : userMessage(error)} />}
    <header className="bg-white border rounded-2xl p-5"><div className="text-xs font-mono text-slate-400">{ticket.reference}</div><h1 className="text-xl font-bold text-slate-800 mt-1">{ticket.title}</h1><div className="flex gap-2 mt-3 text-xs"><span className="bg-blue-50 px-2 py-1 rounded">{getTicketStatusLabel(ticket.status)}</span><span className="bg-amber-50 px-2 py-1 rounded">{getTicketPriorityLabel(ticket.priority)}</span></div></header>
    <div className="grid lg:grid-cols-3 gap-5"><div className="lg:col-span-2 space-y-4"><section className="bg-white border rounded-2xl p-5"><h2 className="text-xs font-semibold uppercase text-slate-500 mb-3">Description initiale</h2><p className="text-sm whitespace-pre-wrap text-slate-700">{ticket.description}</p></section>{ticket.resolution_summary && <section className="bg-green-50 border border-green-200 rounded-2xl p-5"><h2 className="text-xs font-semibold text-green-800 mb-2">Résumé de résolution</h2><p className="text-sm whitespace-pre-wrap">{ticket.resolution_summary}</p></section>}</div><aside className="bg-white border rounded-2xl p-5 text-xs space-y-3"><p><b>Client :</b> {ticket.client.first_name} {ticket.client.last_name}</p><p><b>Technicien :</b> {ticket.assigned_technician ? `${ticket.assigned_technician.first_name} ${ticket.assigned_technician.last_name}` : "Non affecté"}</p><p><b>Produit :</b> {ticket.product || "Non renseigné"}</p><p><b>Catégorie :</b> {ticket.category || "Non renseignée"}</p><p><b>Créé :</b> {new Date(ticket.created_at).toLocaleString("fr-FR")}</p>{ticket.resolved_at && <p><b>Résolu :</b> {new Date(ticket.resolved_at).toLocaleString("fr-FR")}</p>}{ticket.closed_at && <p><b>Fermé :</b> {new Date(ticket.closed_at).toLocaleString("fr-FR")}</p>}</aside></div>
    <TicketHistoryPanel ticketId={ticket.public_id} role={user.role} refreshKey={activityRefresh}/>
    <TicketAttachmentsPanel ticketId={ticket.public_id} role={user.role} status={ticket.status} refreshKey={activityRefresh} onChanged={()=>setActivityRefresh(value=>value+1)}/>
    <section className="bg-white border rounded-2xl p-5 space-y-3"><h2 className="text-sm font-semibold">Actions disponibles</h2>
      {canTakeTicket(user, ticket) && <button disabled={busy} onClick={() => void action(() => ticketService.take(ticket.public_id))} className="bg-[#1B4F8A] text-white px-4 py-2 rounded-xl text-xs disabled:opacity-50">Prendre en charge</button>}
      {canChangeTicketPriority(user, ticket) && <label className="block text-xs">Priorité <select disabled={busy} value={ticket.priority} onChange={event => void action(() => ticketService.priority(ticket.public_id, event.target.value as ApiTicketPriority))} className="ml-2 border rounded p-2">{Object.entries(ticketPriorityLabels).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select></label>}
      {allowed.includes("resolved") && <textarea aria-label="Résumé de résolution" value={summary} onChange={event => setSummary(event.target.value)} placeholder="Résumé de résolution obligatoire" className="w-full border rounded-xl p-3 text-xs" />}
      <div className="flex flex-wrap gap-2">{allowed.map(status => <button disabled={busy} key={status} onClick={() => applyStatus(status)} className="border border-blue-200 text-[#1B4F8A] px-3 py-2 rounded-xl text-xs disabled:opacity-50">{status === "in_progress" && ticket.status === "resolved" ? "Rouvrir" : getTicketStatusLabel(status)}</button>)}</div>
      {canEditTicket(user, ticket) && <ClientEditForm ticket={ticket} busy={busy} onSave={payload => void action(() => ticketService.update(ticket.public_id, payload))} />}
      {canAssignTicket(user, ticket) && <AdminTicketAssignment ticket={ticket} busy={busy} onAssign={assign} />}
    </section>
  </div>;
}

function ClientEditForm({ ticket, busy, onSave }: { ticket: TicketDetail; busy: boolean; onSave: (payload: { title: string; description: string; category: string | null; product: string | null }) => void }) {
  const [open, setOpen] = useState(false);
  const [values, setValues] = useState({ title: ticket.title, description: ticket.description, category: ticket.category || "", product: ticket.product || "" });
  if (!open) return <button onClick={() => setOpen(true)} className="text-xs underline">Modifier le ticket</button>;
  return <form onSubmit={event => { event.preventDefault(); onSave({ title: values.title.trim(), description: values.description.trim(), category: values.category.trim() || null, product: values.product.trim() || null }); }} className="grid gap-2"><input required minLength={3} value={values.title} onChange={event => setValues({ ...values, title: event.target.value })} className="border p-2 rounded" /><textarea required minLength={10} value={values.description} onChange={event => setValues({ ...values, description: event.target.value })} className="border p-2 rounded" /><input value={values.product} onChange={event => setValues({ ...values, product: event.target.value })} placeholder="Produit" className="border p-2 rounded" /><input value={values.category} onChange={event => setValues({ ...values, category: event.target.value })} placeholder="Catégorie" className="border p-2 rounded" /><button disabled={busy} className="bg-[#1B4F8A] text-white p-2 rounded text-xs">Enregistrer</button></form>;
}
