"""Exceptions applicatives et réponses HTTP uniformes."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


LOGGER = logging.getLogger("sagecare.exceptions")


class SageArticleNotFoundError(LookupError):
    """Signale qu'un article public n'existe pas."""

    def __init__(self, article_uid: str) -> None:
        super().__init__(article_uid)
        self.article_uid = article_uid


def install_exception_handlers(app: FastAPI) -> None:
    """Installe les handlers métier sans exposer les détails internes."""

    @app.exception_handler(SageArticleNotFoundError)
    async def sage_article_not_found(
        _request: Request, _error: SageArticleNotFoundError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={
                "detail": {
                    "code": "SAGE_ARTICLE_NOT_FOUND",
                    "message": "Article Sage introuvable",
                }
            },
        )

    from apps.backend.app.services.auth_service import AuthServiceError
    from apps.backend.app.services.ticket_service import TicketServiceError
    from apps.backend.app.services.user_service import UserServiceError

    @app.exception_handler(AuthServiceError)
    async def auth_error(_request: Request, error: AuthServiceError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if error.status_code == 401 else None
        return JSONResponse(
            status_code=error.status_code,
            headers=headers,
            content={"detail": {"code": error.code, "message": error.message}},
        )

    @app.exception_handler(TicketServiceError)
    async def ticket_error(_request: Request, error: TicketServiceError) -> JSONResponse:
        return JSONResponse(
            status_code=error.status_code,
            content={"detail": {"code": error.code, "message": error.message}},
        )

    @app.exception_handler(UserServiceError)
    async def user_error(_request: Request, error: UserServiceError) -> JSONResponse:
        return JSONResponse(status_code=error.status_code, content={"detail": {"code": error.code, "message": error.message}})

    @app.exception_handler(Exception)
    async def unexpected_error(_request: Request, error: Exception) -> JSONResponse:
        LOGGER.exception("Erreur interne non gérée", exc_info=error)
        return JSONResponse(
            status_code=500,
            content={
                "detail": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "Erreur interne du serveur",
                }
            },
        )
