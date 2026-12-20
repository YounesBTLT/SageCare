export interface RagQueryRequest{question:string;conversation_public_id?:string;}
export interface RagSource{source_id:string;article_uid:string;title:string;produit:string|null;source_url?:string|null;excerpt?:string|null;}
export type RagAnswerStatus="answered"|"insufficient_context"|"llm_unavailable"|"rag_disabled";
export interface RagAnswerResponse{answer:string;sources:RagSource[];conversation_public_id:string|null;query_id:string;answer_status:RagAnswerStatus;created_at:string;}
export type ChatMessageRole="user"|"assistant";
export interface RagChatMessage{id:string;role:ChatMessageRole;text:string;sources?:RagSource[];status?:RagAnswerStatus;}
