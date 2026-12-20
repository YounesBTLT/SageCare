"""Assemblage des endpoints de l'API v1."""

from fastapi import APIRouter

from apps.backend.app.api.v1.endpoints import admin, auth, health, notifications, rag, sage_articles, ticket_attachments, ticket_history, ticket_messages, tickets


api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(health.router)
api_router.include_router(sage_articles.router)
api_router.include_router(tickets.router)
api_router.include_router(ticket_messages.router)
api_router.include_router(ticket_history.router)
api_router.include_router(ticket_attachments.router)
api_router.include_router(notifications.router)
api_router.include_router(rag.router)
