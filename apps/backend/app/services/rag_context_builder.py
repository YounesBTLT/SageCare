"""Construction bornée du contexte envoyé au fournisseur LLM."""
from dataclasses import dataclass
from apps.backend.app.services.vector_search_service import RetrievedChunk
@dataclass(frozen=True)
class RagContext: text:str;chunks:list[RetrievedChunk]
def build_context(chunks:list[RetrievedChunk],max_chars:int)->RagContext:
    parts=[];used=[];seen=set();size=0
    for chunk in sorted(chunks,key=lambda x:x.score,reverse=True):
        key=(chunk.article_uid," ".join(chunk.text.split()).lower());
        if key in seen:continue
        block=f"[S{len(used)+1}]\nTitre : {chunk.title}\nProduit : {chunk.produit}\nContenu : {chunk.text.strip()}"
        if size+len(block)>max_chars:
            remaining=max_chars-size
            if remaining<200:break
            block=block[:remaining]
        seen.add(key);parts.append(block);used.append(chunk);size+=len(block)+2
        if size>=max_chars:break
    return RagContext("\n\n".join(parts),used)
