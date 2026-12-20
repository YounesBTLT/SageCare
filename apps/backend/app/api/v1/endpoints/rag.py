from typing import Annotated
from fastapi import APIRouter,Depends
from apps.backend.app.api.dependencies import get_current_user
from apps.backend.app.schemas.rag import RagAnswerResponse,RagQueryRequest
from apps.backend.app.services import rag_rate_limiter,rag_service
from database.models import User
router=APIRouter(prefix="/rag",tags=["RAG"]);CurrentUser=Annotated[User,Depends(get_current_user)]
@router.post("/query",response_model=RagAnswerResponse)
def query_rag(payload:RagQueryRequest,user:CurrentUser):
    rag_rate_limiter.check_rate_limit(str(user.public_id))
    return rag_service.answer_question(payload.question,user,payload.conversation_public_id)
