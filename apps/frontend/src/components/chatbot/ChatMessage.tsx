import { Bot, Database, Ticket } from "lucide-react";
import { Link } from "react-router";
import { Avatar } from "@/components/common/Avatar";
import { SourceCard } from "@/components/chatbot/SourceCard";
import type { ChatMessage as Message } from "@/types/chatbot";
import { StructuredAnswer } from "@/components/chatbot/StructuredAnswer";

interface ChatMessageProps {
  message: Message;
  ticketPath: string;
  canOpenSources: boolean;
}

export function ChatMessage({
  message,
  ticketPath,
  canOpenSources,
}: ChatMessageProps) {
  const isUser = message.role === "user";
  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
      {isUser ? (
        <Avatar name="Vous" className="w-8 h-8 text-xs" shape="rounded-full" />
      ) : (
        <div className="w-8 h-8 bg-[#1B4F8A] rounded-xl flex items-center justify-center flex-shrink-0 mt-0.5">
          <Bot size={15} className="text-white" />
        </div>
      )}
      <div
        className={`max-w-2xl min-w-0 break-words flex flex-col gap-2 ${isUser ? "items-end" : "items-start"}`}
      >
        <div
          className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${isUser ? "bg-[#1B4F8A] text-white rounded-tr-sm" : "bg-white border border-slate-200 text-slate-700 rounded-tl-sm"}`}
        >
          {isUser ? message.text : <StructuredAnswer text={message.text} />}
        </div>
        {!isUser && (
          <div className="w-full space-y-2">
            {message.sources && message.sources.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-2xl p-4">
                <p className="text-[11px] font-semibold text-slate-500 mb-2.5 flex items-center gap-1.5">
                  <Database size={12} /> Sources utilisées
                </p>
                <div className="space-y-2">
                  {message.sources.map((source) => (
                    <SourceCard
                      key={source.source_id}
                      source={source}
                      canOpenSource={canOpenSources}
                    />
                  ))}
                </div>
              </div>
            )}
            <div className="flex items-center gap-2 flex-wrap">
              <Link
                to={ticketPath}
                className="flex items-center gap-1.5 text-[11px] text-[#1B4F8A] hover:bg-blue-50 px-3 py-1.5 rounded-xl transition-colors border border-blue-200 font-semibold focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-500"
              >
                <Ticket size={12} /> Créer un ticket
              </Link>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
