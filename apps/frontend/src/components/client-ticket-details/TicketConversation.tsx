import { useState } from "react";
import { MessageSquare, Paperclip, Send } from "lucide-react";
import { Avatar } from "@/components/common/Avatar";
import type { TicketComment } from "@/types/ticket";

export function TicketConversation({ comments }: { comments: TicketComment[] }) {
  const [comment, setComment] = useState("");

  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-5">
      <h2 className="text-xs font-semibold text-slate-600 uppercase tracking-wide mb-4 flex items-center gap-2">
        <MessageSquare size={13} className="text-slate-400" /> Conversation ({comments.length})
      </h2>
      <div className="space-y-4 mb-5">
        {comments.map((item) => (
          <article key={item.id} className="flex gap-3">
            <Avatar name={item.author} className="w-8 h-8 text-xs" shape="rounded-full" />
            <div className={`flex-1 rounded-2xl p-4 ${item.role === "tech" ? "bg-blue-50 border border-blue-100" : "bg-slate-50 border border-slate-100"}`}>
              <div className="flex items-center justify-between mb-2 flex-wrap gap-2">
                <span className="text-xs font-semibold text-slate-700">{item.author}</span>
                <div className="flex items-center gap-2">
                  {item.role === "tech" && <span className="text-[10px] bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded-full font-medium">Support</span>}
                  <span className="text-[11px] text-slate-400">{item.date}</span>
                </div>
              </div>
              <p className="text-xs text-slate-700 leading-relaxed">{item.text}</p>
            </div>
          </article>
        ))}
      </div>
      <div className="border border-slate-200 rounded-2xl overflow-hidden">
        <label htmlFor="ticket-comment" className="sr-only">Ajouter un commentaire</label>
        <textarea id="ticket-comment" value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Ajouter un commentaire…" rows={3} className="w-full px-4 py-3 text-xs resize-none focus:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue-500 text-slate-700 placeholder:text-slate-400" />
        <div className="flex items-center justify-between px-4 py-3 bg-slate-50 border-t border-slate-200">
          <button type="button" aria-label="Joindre un fichier" className="text-slate-400 hover:text-slate-600 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"><Paperclip size={15} /></button>
          <button type="button" disabled={!comment.trim()} className="bg-[#1B4F8A] text-white px-4 py-2 rounded-xl text-xs font-semibold hover:bg-[#163f70] transition-colors disabled:opacity-50 flex items-center gap-1.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2">
            <Send size={12} /> Envoyer
          </button>
        </div>
      </div>
    </section>
  );
}
