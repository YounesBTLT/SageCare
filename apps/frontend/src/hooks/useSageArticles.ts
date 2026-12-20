import { useCallback, useEffect, useRef, useState } from "react";
import { sageArticleService } from "@/services/sageArticleService";
import type { SageArticleListResponse, SageArticleQueryParams } from "@/types/sageArticle";
export function useSageArticles(params:SageArticleQueryParams) {
  const [data,setData]=useState<SageArticleListResponse|null>(null); const [loading,setLoading]=useState(true); const [error,setError]=useState<unknown>(null); const sequence=useRef(0);
  const load=useCallback(async()=>{const request=++sequence.current;setLoading(true);setError(null);try{const result=await sageArticleService.list(params);if(request===sequence.current)setData(result);}catch(reason){if(request===sequence.current)setError(reason);}finally{if(request===sequence.current)setLoading(false);}},[params.page,params.page_size,params.produit,params.type_document,params.search]);
  useEffect(()=>{void load();return()=>{sequence.current+=1;};},[load]);
  return {data,loading,error,reload:load};
}
