"""Limiteur mémoire adapté au développement mono-processus."""
import time
from collections import defaultdict,deque
from threading import Lock
from apps.backend.app.core.config import settings
from apps.backend.app.services.rag_service import RagServiceError
_events=defaultdict(deque);_lock=Lock()
def check_rate_limit(user_public_id:str):
    now=time.monotonic()
    with _lock:
        queue=_events[str(user_public_id)]
        while queue and now-queue[0]>=60:queue.popleft()
        if len(queue)>=settings.rag_requests_per_minute:raise RagServiceError("RAG_RATE_LIMITED","Trop de requêtes RAG",429)
        queue.append(now)
