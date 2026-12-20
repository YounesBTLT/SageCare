import { Calendar, Tag } from "lucide-react";
import type { KnowledgeArticle } from "@/types/knowledge";

export function ArticleDetailsHeader({ article }: { article: KnowledgeArticle }) {
  return (
    <header className="p-5 sm:p-7 border-b border-slate-100">
      <div className="flex flex-wrap gap-2 mb-3">
        <span className="text-[11px] bg-blue-50 text-blue-700 border border-blue-200 px-2 py-1 rounded-full font-semibold">{article.product}</span>
        <span className="text-[11px] bg-slate-50 text-slate-600 border border-slate-200 px-2 py-1 rounded-full">{article.category}</span>
        {article.validated && <span className="text-[11px] bg-green-50 text-green-700 border border-green-200 px-2 py-1 rounded-full font-semibold">✓ Article validé</span>}
      </div>
      <h1 className="text-xl sm:text-2xl font-bold text-slate-800 leading-tight">{article.title}</h1>
      <div className="flex flex-wrap gap-4 text-xs text-slate-500 mt-4">
        <span className="flex items-center gap-1.5"><Calendar size={13} /> Mis à jour le {article.updated}</span>
        <span className="flex items-center gap-1.5"><Tag size={13} /> {article.category}</span>
      </div>
    </header>
  );
}
