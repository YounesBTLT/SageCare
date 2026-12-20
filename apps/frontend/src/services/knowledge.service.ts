import type { KnowledgeArticle } from "@/types/knowledge";
export interface KnowledgeQuery { search?: string; product?: string; mode?: "keywords" | "semantic" }
export interface KnowledgeService { list(query?: KnowledgeQuery): Promise<KnowledgeArticle[]>; get(id: number): Promise<KnowledgeArticle> }
