import { Bot, ChevronRight } from "lucide-react";
import { Link } from "react-router";
import { suggestedChatQuestions as suggestedQuestions } from "@/constants/chat";

export function ClientQuickActions() {
  return (
    <section className="bg-violet-50 rounded-2xl border border-violet-200 p-5">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-9 h-9 bg-violet-600 rounded-xl flex items-center justify-center flex-shrink-0">
          <Bot size={17} className="text-white" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-slate-800">
            Assistant SageCare
          </h3>
          <p className="text-xs text-slate-500">
            Réponses basées sur la base de connaissances
          </p>
        </div>
      </div>
      <div className="space-y-2 mb-4">
        {suggestedQuestions.map((question) => (
          <Link
            key={question}
            to="/client/chat"
            className="w-full text-left text-xs py-2 px-3 bg-white rounded-xl border border-violet-200 hover:border-violet-400 hover:shadow-sm transition-all text-slate-600 flex items-center justify-between group"
          >
            {question}
            <ChevronRight
              size={12}
              className="text-violet-400 group-hover:translate-x-0.5 transition-transform flex-shrink-0"
            />
          </Link>
        ))}
      </div>
      <Link
        to="/client/chat"
        className="w-full bg-violet-600 text-white text-xs py-2.5 rounded-xl font-semibold hover:bg-violet-700 transition-colors flex items-center justify-center gap-2"
      >
        <Bot size={14} /> Poser une question à l'IA
      </Link>
    </section>
  );
}
