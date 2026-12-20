export interface KnowledgeArticle { id: number; title: string; product: string; category: string; summary: string; updated: string; validated: boolean; views: number; ragUsage: number }
export interface KnowledgeArticleDetails { problem: string; probableCause: string; solution: string; steps: string[]; source: string; relatedArticleIds: number[] }
