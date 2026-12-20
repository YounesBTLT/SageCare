import { CheckCircle, FileText, Lightbulb, Ticket } from "lucide-react";
import { Link } from "react-router";
import type { KnowledgeArticle, KnowledgeArticleDetails } from "@/types/knowledge";

export function ArticleDetailsContent({ details, relatedArticles }: { details: KnowledgeArticleDetails; relatedArticles: KnowledgeArticle[] }) {
  return (
    <div className="p-5 sm:p-7 space-y-7">
      <section><h2 className="text-sm font-semibold text-slate-800 flex items-center gap-2 mb-2"><FileText size={16} className="text-blue-600" /> Problème</h2><p className="text-sm text-slate-600 leading-relaxed">{details.problem}</p></section>
      <section><h2 className="text-sm font-semibold text-slate-800 flex items-center gap-2 mb-2"><Lightbulb size={16} className="text-amber-500" /> Cause probable</h2><p className="text-sm text-slate-600 leading-relaxed">{details.probableCause}</p></section>
      <section className="bg-blue-50 border border-blue-100 rounded-2xl p-5"><h2 className="text-sm font-semibold text-blue-900 mb-2">Solution</h2><p className="text-sm text-blue-800 leading-relaxed">{details.solution}</p></section>
      <section><h2 className="text-sm font-semibold text-slate-800 mb-3">Étapes de résolution</h2><ol className="space-y-3">{details.steps.map((step, index) => <li key={step} className="flex gap-3 text-sm text-slate-600"><span className="w-6 h-6 rounded-full bg-[#1B4F8A] text-white text-xs font-semibold flex items-center justify-center flex-shrink-0">{index + 1}</span><span className="pt-0.5">{step}</span></li>)}</ol></section>
      <section className="border-t border-slate-100 pt-5"><p className="text-xs text-slate-500"><strong className="text-slate-700">Source :</strong> {details.source}</p></section>
      {relatedArticles.length > 0 && <section><h2 className="text-sm font-semibold text-slate-800 mb-3">Articles liés</h2><div className="grid sm:grid-cols-2 gap-3">{relatedArticles.map((item) => <Link key={item.id} to={`/client/knowledge/${item.id}`} className="p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors"><span className="block text-xs font-semibold text-slate-800">{item.title}</span><span className="block text-[11px] text-slate-500 mt-1">{item.product}</span></Link>)}</div></section>}
      <div className="flex flex-col sm:flex-row gap-3 pt-2"><button type="button" className="flex-1 border border-green-200 text-green-700 rounded-xl py-3 text-xs font-semibold hover:bg-green-50 flex items-center justify-center gap-2"><CheckCircle size={15} /> Cette solution m’a aidé</button><Link to="/client/tickets/new" className="flex-1 bg-[#1B4F8A] text-white rounded-xl py-3 text-xs font-semibold hover:bg-[#163f70] flex items-center justify-center gap-2"><Ticket size={15} /> Créer un ticket</Link></div>
    </div>
  );
}
