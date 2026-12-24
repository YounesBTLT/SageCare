import { Bot } from "lucide-react";
import { ChatMessage } from "@/components/chatbot/ChatMessage";
import type { ChatMessage as Message } from "@/types/chatbot";

interface ChatMessageListProps {
  messages: Message[];
  typing: boolean;
  ticketPath: string;
  canOpenSources: boolean;
}

export function ChatMessageList({
  messages,
  typing,
  ticketPath,
  canOpenSources,
}: ChatMessageListProps) {
  return (
    <div
      className="sc-messages flex-1 overflow-y-auto p-5 space-y-5"
      aria-live="polite"
    >
      {messages.map((message) => (
        <ChatMessage
          key={message.id}
          message={message}
          ticketPath={ticketPath}
          canOpenSources={canOpenSources}
        />
      ))}
      {typing && (
        <div
          className="flex gap-3"
          role="status"
          aria-label="L’assistant prépare une réponse"
        >
          <div className="w-8 h-8 bg-[#1B4F8A] rounded-xl flex items-center justify-center flex-shrink-0">
            <Bot size={15} className="text-white" />
          </div>
          <div className="bg-white border border-slate-200 rounded-2xl rounded-tl-sm px-4 py-3">
            <div className="flex items-center gap-1" aria-hidden="true">
              {[0, 1, 2].map((index) => (
                <div
                  key={index}
                  className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce"
                  style={{ animationDelay: `${index * 150}ms` }}
                />
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
