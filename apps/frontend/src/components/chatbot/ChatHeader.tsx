import { Bot } from "lucide-react";

export function ChatHeader() {
  return (
    <header className="bg-white border-b border-slate-200 px-5 py-3.5 flex items-center gap-3 flex-shrink-0">
      <div className="w-9 h-9 bg-[#1B4F8A] rounded-xl flex items-center justify-center flex-shrink-0">
        <Bot size={17} className="text-white" />
      </div>
      <div>
        <h1 className="text-sm font-semibold text-slate-800">
          Assistant SageCare
        </h1>
        <p className="text-[11px] text-slate-500">
          Réponses basées sur la base de connaissances Sage/ERP
        </p>
      </div>
    </header>
  );
}
