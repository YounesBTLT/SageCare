import { apiRequest } from "@/services/api-client";
import type { RagAnswerResponse, RagQueryRequest } from "@/types/rag";

const RAG_TIMEOUT_MS = Number(import.meta.env.VITE_RAG_TIMEOUT_MS || 60000);

export const ragService = {
  query: (question: string, conversationPublicId?: string) =>
    apiRequest<RagAnswerResponse>(
      "/rag/query",
      {
        method: "POST",
        body: JSON.stringify({
          question,
          ...(conversationPublicId
            ? { conversation_public_id: conversationPublicId }
            : {}),
        } satisfies RagQueryRequest),
      },
      { timeoutMs: RAG_TIMEOUT_MS },
    ),
};
