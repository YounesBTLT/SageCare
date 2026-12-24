import { useState } from "react";
import { ChatComposer } from "@/components/chatbot/ChatComposer";
import { ChatHeader } from "@/components/chatbot/ChatHeader";
import { ChatMessageList } from "@/components/chatbot/ChatMessageList";
import { ragErrorMessage } from "@/services/ragError";
import { ragService } from "@/services/ragService";
import type { RagChatMessage } from "@/types/rag";
import { useAuth } from "@/features/auth/auth-context";

export function ChatAssistant({
  ticketPath = "/client/tickets/new",
}: {
  sourceBasePath?: string;
  ticketPath?: string;
}) {
  const { user } = useAuth();
  const [messages, setMessages] = useState<RagChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = async () => {
    const question = input.trim();
    if (!question || typing) return;
    const user: RagChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      text: question,
    };
    setMessages((current) => [...current, user]);
    setInput("");
    setError(null);
    setTyping(true);
    try {
      const result = await ragService.query(question);
      setMessages((current) => [
        ...current,
        {
          id: result.query_id,
          role: "assistant",
          text: result.answer,
          sources: result.sources,
          status: result.answer_status,
        },
      ]);
    } catch (reason) {
      setMessages((current) =>
        current.filter((message) => message.id !== user.id),
      );
      setInput(question);
      setError(ragErrorMessage(reason));
    } finally {
      setTyping(false);
    }
  };

  return (
    <div className="flex h-full overflow-hidden">
      <div className="flex-1 flex flex-col overflow-hidden bg-background">
        <ChatHeader />
        <ChatMessageList
          messages={messages}
          typing={typing}
          ticketPath={ticketPath}
          canOpenSources={user?.role !== "client"}
        />
        {error && (
          <div
            role="alert"
            className="mx-5 mb-2 flex items-center justify-between gap-3 text-xs text-red-700 bg-red-50 border border-red-200 rounded-xl p-3"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={() => void sendMessage()}
              disabled={typing}
              className="shrink-0 font-semibold underline"
            >
              Réessayer
            </button>
          </div>
        )}
        <ChatComposer
          input={input}
          typing={typing}
          showSuggestions={messages.length === 0}
          onInputChange={setInput}
          onSend={() => void sendMessage()}
        />
      </div>
    </div>
  );
}
