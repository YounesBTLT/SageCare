import { Send } from "lucide-react";
import { suggestedChatQuestions } from "@/constants/chat";

interface ChatComposerProps {
  input: string;
  typing: boolean;
  showSuggestions: boolean;
  onInputChange: (value: string) => void;
  onSend: () => void;
}

export function ChatComposer({
  input,
  typing,
  showSuggestions,
  onInputChange,
  onSend,
}: ChatComposerProps) {
  return (
    <>
      {showSuggestions && (
        <div className="px-5 pb-3 flex-shrink-0 max-w-[980px] w-full mx-auto max-h-[28dvh] overflow-y-auto">
          <p className="text-[11px] text-slate-500 mb-2">
            Questions fréquentes :
          </p>
          <div className="flex flex-wrap gap-2">
            {suggestedChatQuestions.map((question) => (
              <button
                key={question}
                type="button"
                onClick={() => onInputChange(question)}
                className="text-[11px] px-3 py-2 bg-white border border-slate-200 rounded-xl text-slate-600 hover:border-[#1B4F8A] hover:text-[#1B4F8A] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              >
                {question}
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="bg-white border-t border-slate-200 p-4 flex-shrink-0">
        <div className="max-w-[940px] mx-auto flex items-center gap-3 bg-slate-50 rounded-2xl border border-slate-200 px-4 py-3">
          <label htmlFor="chat-question" className="sr-only">
            Question pour l’assistant SageCare
          </label>
          <textarea
            id="chat-question"
            value={input}
            onChange={(event) => onInputChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                onSend();
              }
            }}
            placeholder="Posez votre question Sage/ERP…"
            rows={1}
            className="flex-1 min-w-0 text-sm bg-transparent resize-none focus:outline-none text-slate-700 placeholder:text-slate-400 max-h-28"
          />
          <button
            type="button"
            onClick={onSend}
            disabled={!input.trim() || typing}
            aria-label="Envoyer la question"
            className="w-9 h-9 bg-[#1B4F8A] text-white rounded-xl flex items-center justify-center hover:bg-[#163f70] transition-colors disabled:opacity-40 flex-shrink-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2"
          >
            <Send size={15} />
          </button>
        </div>
        <p className="text-center text-[11px] text-slate-400 mt-2">
          Les réponses sont générées à partir de la base de connaissances
          SageCare.
        </p>
      </div>
    </>
  );
}
