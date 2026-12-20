import { useState } from "react";
import { ChevronLeft, Send } from "lucide-react";
import { Link, useNavigate } from "react-router";
import { ticketService } from "@/services/ticketService";
import { userMessage } from "@/services/api-client";

export function ClientNewTicketPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ title: "", description: "", product: "", category: "" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (loading) return;
    setError("");
    setLoading(true);
    try {
      const ticket = await ticketService.create({
        title: form.title.trim(),
        description: form.description.trim(),
        product: form.product.trim() || null,
        category: form.category.trim() || null,
      });
      navigate(`/client/tickets/${ticket.public_id}`, { replace: true });
    } catch (reason) {
      setError(userMessage(reason));
    } finally {
      setLoading(false);
    }
  };

  return <div className="p-6 max-w-2xl">
    <Link to="/client/tickets" className="flex gap-1 text-xs text-slate-500 mb-5"><ChevronLeft size={13}/>Retour</Link>
    <h1 className="text-xl font-bold text-slate-800 mb-1">Créer un ticket</h1>
    <p className="text-xs text-slate-500 mb-5">Décrivez votre problème avec le plus de détails possible.</p>
    {error && <div role="alert" className="bg-red-50 text-red-700 p-3 rounded-xl text-xs mb-4">{error}</div>}
    <form onSubmit={submit} className="bg-white rounded-2xl border p-6 space-y-5">
      <label className="block text-xs font-semibold">Titre *<input required minLength={3} maxLength={255} value={form.title} onChange={e=>setForm({...form,title:e.target.value})} className="mt-2 w-full px-4 py-3 border rounded-xl font-normal"/></label>
      <label className="block text-xs font-semibold">Description détaillée *<textarea required minLength={10} maxLength={10000} rows={6} value={form.description} onChange={e=>setForm({...form,description:e.target.value})} className="mt-2 w-full px-4 py-3 border rounded-xl font-normal"/></label>
      <div className="grid sm:grid-cols-2 gap-4">
        <label className="text-xs font-semibold">Produit<input value={form.product} onChange={e=>setForm({...form,product:e.target.value})} className="mt-2 w-full px-4 py-3 border rounded-xl font-normal"/></label>
        <label className="text-xs font-semibold">Catégorie<input value={form.category} onChange={e=>setForm({...form,category:e.target.value})} className="mt-2 w-full px-4 py-3 border rounded-xl font-normal"/></label>
      </div>
      <button disabled={loading} className="w-full bg-[#1B4F8A] text-white py-3 rounded-xl text-xs font-semibold disabled:opacity-50 flex justify-center gap-2"><Send size={13}/>{loading?"Création…":"Créer le ticket"}</button>
    </form>
  </div>;
}
