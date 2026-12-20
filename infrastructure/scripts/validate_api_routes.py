"""Valide sans mutation les contrats HTTP utilisés par le frontend SageCare."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Contract:
    module: str
    action: str
    method: str
    path: str


CONTRACTS = (
    Contract("auth", "login", "POST", "/api/v1/auth/login"),
    Contract("auth", "refresh", "POST", "/api/v1/auth/refresh"),
    Contract("auth", "logout", "POST", "/api/v1/auth/logout"),
    Contract("auth", "logout-all", "POST", "/api/v1/auth/logout-all"),
    Contract("auth", "me", "GET", "/api/v1/users/me"),
    Contract("users", "list", "GET", "/api/v1/users"),
    Contract("users", "create", "POST", "/api/v1/users"),
    Contract("users", "detail", "GET", "/api/v1/users/{user_public_id}"),
    Contract("users", "update", "PATCH", "/api/v1/users/{user_public_id}"),
    Contract("users", "activate", "PATCH", "/api/v1/users/{user_public_id}/activate"),
    Contract("users", "deactivate", "PATCH", "/api/v1/users/{user_public_id}/deactivate"),
    Contract("users", "role", "PATCH", "/api/v1/users/{user_public_id}/role"),
    Contract("users", "technicians", "GET", "/api/v1/users/technicians"),
    Contract("admin", "dashboard", "GET", "/api/v1/admin/dashboard"),
    Contract("sage", "list", "GET", "/api/v1/sage-articles"),
    Contract("sage", "detail", "GET", "/api/v1/sage-articles/{article_uid}"),
    Contract("tickets", "list", "GET", "/api/v1/tickets"),
    Contract("tickets", "create", "POST", "/api/v1/tickets"),
    Contract("tickets", "detail", "GET", "/api/v1/tickets/{ticket_public_id}"),
    Contract("tickets", "update", "PATCH", "/api/v1/tickets/{ticket_public_id}"),
    Contract("tickets", "take", "POST", "/api/v1/tickets/{ticket_public_id}/take"),
    Contract("tickets", "assign", "POST", "/api/v1/tickets/{ticket_public_id}/assign"),
    Contract("tickets", "status", "PATCH", "/api/v1/tickets/{ticket_public_id}/status"),
    Contract("tickets", "priority", "PATCH", "/api/v1/tickets/{ticket_public_id}/priority"),
    Contract("tickets", "resolve", "POST", "/api/v1/tickets/{ticket_public_id}/resolve"),
    Contract("tickets", "close", "POST", "/api/v1/tickets/{ticket_public_id}/close"),
    Contract("messages", "list", "GET", "/api/v1/tickets/{ticket_public_id}/messages"),
    Contract("messages", "detail", "GET", "/api/v1/tickets/{ticket_public_id}/messages/{message_public_id}"),
    Contract("messages", "create", "POST", "/api/v1/tickets/{ticket_public_id}/messages"),
    Contract("history", "list", "GET", "/api/v1/tickets/{ticket_public_id}/history"),
    Contract("attachments", "list", "GET", "/api/v1/tickets/{ticket_public_id}/attachments"),
    Contract("attachments", "upload", "POST", "/api/v1/tickets/{ticket_public_id}/attachments"),
    Contract("attachments", "download", "GET", "/api/v1/tickets/{ticket_public_id}/attachments/{attachment_public_id}/download"),
    Contract("attachments", "deactivate", "POST", "/api/v1/tickets/{ticket_public_id}/attachments/{attachment_public_id}/deactivate"),
    Contract("notifications", "list", "GET", "/api/v1/notifications"),
    Contract("notifications", "count", "GET", "/api/v1/notifications/unread-count"),
    Contract("notifications", "detail", "GET", "/api/v1/notifications/{notification_public_id}"),
    Contract("notifications", "read", "PATCH", "/api/v1/notifications/{notification_public_id}/read"),
    Contract("notifications", "read-all", "POST", "/api/v1/notifications/read-all"),
    Contract("notifications", "archive", "POST", "/api/v1/notifications/{notification_public_id}/archive"),
    Contract("notifications", "archive-all-read", "POST", "/api/v1/notifications/archive-all-read"),
    Contract("rag", "query", "POST", "/api/v1/rag/query"),
)


def fetch_json(url: str) -> dict:
    with urlopen(url, timeout=10) as response:
        return json.load(response)


def status(url: str, method: str = "GET") -> int:
    try:
        with urlopen(Request(url, method=method), timeout=10) as response:
            return response.status
    except HTTPError as error:
        return error.code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    try:
        schema = fetch_json(f"{base}/openapi.json")
    except (OSError, URLError, ValueError) as error:
        print(f"ERREUR: OpenAPI indisponible: {type(error).__name__}")
        return 2

    operations = {
        (method.upper(), path)
        for path, methods in schema["paths"].items()
        for method in methods
    }
    missing = [
        contract for contract in CONTRACTS
        if (contract.method, contract.path) not in operations
    ]
    for contract in CONTRACTS:
        state = "OK" if contract not in missing else "ABSENTE"
        print(f"{state:7} {contract.method:6} {contract.path} [{contract.module}.{contract.action}]")

    print(f"\nOpenAPI: {len(operations)} opérations")
    print(f"Frontend: {len(CONTRACTS)} contrats, {len(missing)} absent(s)")
    for path in ("/health", "/api/v1/health", "/api/v1/health/database"):
        print(f"HTTP {status(base + path)} {path}")
    protected = status(f"{base}/api/v1/users")
    print(f"HTTP {protected} /api/v1/users sans jeton (401 attendu)")
    return 1 if missing or protected != 401 else 0


if __name__ == "__main__":
    raise SystemExit(main())
