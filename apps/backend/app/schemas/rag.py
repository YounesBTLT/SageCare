from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel,Field,field_validator
class RagQueryRequest(BaseModel):
    question:str=Field(min_length=3,max_length=2000)
    conversation_public_id:UUID|None=None
    @field_validator("question")
    @classmethod
    def not_blank(cls,value):
        value=value.strip()
        if len(value)<3:raise ValueError("Question trop courte")
        return value
class RagSource(BaseModel):
    source_id:str;article_uid:str;title:str;produit:str|None=None;source_url:str|None=None;excerpt:str|None=None
class RagAnswerResponse(BaseModel):
    answer:str;sources:list[RagSource];conversation_public_id:UUID|None;query_id:str;answer_status:Literal["answered","insufficient_context","llm_unavailable","rag_disabled"];created_at:datetime
