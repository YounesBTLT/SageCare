export interface SageArticleListItem { article_uid:string; probleme:string; produit:string|null; type_document:string|null; source_url:string; created_at:string; updated_at:string; }
export interface SageArticleDetail extends SageArticleListItem { cause_probable:string|null; solution:string|null; etapes_resolution:string|null; mots_cles:string|null; question_possible:string|null; texte_rag:string; }
export interface SageArticleListResponse { items:SageArticleListItem[]; page:number; page_size:number; total:number; total_pages:number; }
export interface SageArticleQueryParams { page?:number; page_size?:number; produit?:string; type_document?:string; search?:string; }
