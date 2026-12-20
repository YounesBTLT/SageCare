import { ApiError, apiRequest } from "@/services/api-client";
import type { SageArticleDetail, SageArticleListResponse, SageArticleQueryParams } from "@/types/sageArticle";

function queryString(params:SageArticleQueryParams):string {
  const query=new URLSearchParams();
  const page=Math.max(1,Math.trunc(params.page||1)); const pageSize=Math.min(100,Math.max(1,Math.trunc(params.page_size||12)));
  query.set("page",String(page)); query.set("page_size",String(pageSize));
  if(params.produit?.trim())query.set("produit",params.produit.trim());
  if(params.type_document?.trim())query.set("type_document",params.type_document.trim());
  if(params.search?.trim())query.set("search",params.search.trim());
  return query.toString();
}
export const sageArticleService={
  list:(params:SageArticleQueryParams={})=>apiRequest<SageArticleListResponse>(`/sage-articles?${queryString(params)}`),
  getByUid:(articleUid:string)=>{const uid=articleUid?.trim();if(!uid)throw new ApiError(400,"INVALID_ARTICLE_UID","Identifiant d’article invalide.");return apiRequest<SageArticleDetail>(`/sage-articles/${encodeURIComponent(uid)}`);},
};
export {queryString as buildSageArticleQuery};
