import { beforeEach, describe, expect, it, vi } from "vitest";
import { buildSageArticleQuery, sageArticleService } from "./sageArticleService";
describe("sageArticleService",()=>{
  beforeEach(()=>vi.stubGlobal("fetch",vi.fn().mockResolvedValue(new Response(JSON.stringify({items:[],page:1,page_size:12,total:0,total_pages:0}),{status:200,headers:{"Content-Type":"application/json"}}))));
  it("construit les paramètres encodés",()=>expect(buildSageArticleQuery({page:2,page_size:20,produit:"Sage 100",search:"erreur index"})).toBe("page=2&page_size=20&produit=Sage+100&search=erreur+index"));
  it("omet les filtres vides",()=>expect(buildSageArticleQuery({produit:" ",search:""})).toBe("page=1&page_size=12"));
  it("borne la pagination",()=>expect(buildSageArticleQuery({page:-2,page_size:999})).toBe("page=1&page_size=100"));
  it("appelle la liste publique",async()=>{await sageArticleService.list({search:"index"});expect(String(vi.mocked(fetch).mock.calls[0][0])).toContain("/api/v1/sage-articles?page=1%26page_size=12%26search=index".replaceAll("%26","&"));});
  it("encode l'UID du détail",async()=>{vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({}),{status:200,headers:{"Content-Type":"application/json"}}));await sageArticleService.getByUid("sage/id 1");expect(String(vi.mocked(fetch).mock.calls[0][0])).toContain("/sage-articles/sage%2Fid%201");});
  it("refuse un identifiant absent sans appeler undefined",()=>{expect(()=>sageArticleService.getByUid(undefined as unknown as string)).toThrow("Identifiant d’article invalide.");expect(fetch).not.toHaveBeenCalled();});
});
