"""Routes d'administration protégées par le rôle admin."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from apps.backend.app.api.dependencies import get_db, require_admin
from apps.backend.app.schemas.admin import AdminDashboardResponse, UserRoleUpdate
from apps.backend.app.schemas.audit_log import AuditLogListResponse, AuditLogRead
from apps.backend.app.schemas.ai_settings import AISettingsStatus, AISettingsTestRequest, AISettingsTestResponse, AISettingsUpdate, AISettingsUpdateResponse
from apps.backend.app.schemas.user import UserCreate, UserListResponse, UserRead, UserUpdate
from apps.backend.app.services import admin_service, ai_settings_service, audit_service, user_service
from database.models import User, UserRole

router = APIRouter(tags=["Administration"])
Db = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(require_admin)]


@router.get("/users", response_model=UserListResponse)
def list_users(db: Db, _admin: Admin, page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20, role: UserRole | None = None, is_active: bool | None = None, search: str | None = None, sort_by: Literal["created_at", "updated_at", "email", "last_name"] = "created_at", sort_order: Literal["asc", "desc"] = "desc"):
    return user_service.list_users(db, page=page, page_size=page_size, role=role, is_active=is_active, search=search, sort_by=sort_by, sort_order=sort_order)


@router.get("/users/technicians", response_model=UserListResponse)
def list_technicians(db: Db, _admin: Admin, page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 20, search: str | None = None):
    return user_service.list_users(db, page=page, page_size=page_size, role=UserRole.TECHNICIAN, is_active=True, search=search)


@router.get("/users/{user_public_id}", response_model=UserRead)
def get_user(user_public_id: UUID, db: Db, _admin: Admin):
    return user_service.get_user(db, user_public_id)


@router.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: Db, _admin: Admin):
    user = user_service.create_user(db, payload, force_verified=True)
    audit_service.log_event(db, actor=_admin, action="USER_CREATED", resource_type="user", resource_id=user.public_id, description=f"Compte {user.email} créé.")
    db.commit()
    return user


@router.patch("/users/{user_public_id}", response_model=UserRead)
def update_user(user_public_id: UUID, payload: UserUpdate, db: Db, admin: Admin):
    changes = payload.model_dump(exclude_unset=True)
    if "role" in changes:
        user_service.validate_role_change(db, user_public_id, changes["role"], actor=admin)
    if "role" in changes:
        user_service.change_role(db, user_public_id, changes.pop("role"), actor=admin)
    if "is_active" in changes:
        user_service.set_active(db, user_public_id, changes.pop("is_active"), actor=admin)
    user = user_service.update_user(db, user_public_id, UserUpdate(**changes)) if changes else user_service.get_user(db, user_public_id)
    audit_service.log_event(db, actor=admin, action="USER_UPDATED", resource_type="user", resource_id=user.public_id, description=f"Compte {user.email} modifié.", metadata={"fields": list(payload.model_fields_set)})
    db.commit()
    return user


@router.patch("/users/{user_public_id}/activate", response_model=UserRead)
def activate_user(user_public_id: UUID, db: Db, admin: Admin):
    user = user_service.set_active(db, user_public_id, True, actor=admin)
    audit_service.log_event(db, actor=admin, action="USER_ENABLED", resource_type="user", resource_id=user.public_id, description=f"Compte {user.email} activé."); db.commit(); return user


@router.patch("/users/{user_public_id}/deactivate", response_model=UserRead)
def deactivate_user(user_public_id: UUID, db: Db, admin: Admin):
    user = user_service.set_active(db, user_public_id, False, actor=admin)
    audit_service.log_event(db, actor=admin, action="USER_DISABLED", resource_type="user", resource_id=user.public_id, description=f"Compte {user.email} désactivé."); db.commit(); return user


@router.patch("/users/{user_public_id}/role", response_model=UserRead)
def update_role(user_public_id: UUID, payload: UserRoleUpdate, db: Db, admin: Admin):
    user = user_service.get_user(db, user_public_id); old_role = user.role.value
    user = user_service.change_role(db, user_public_id, payload.role, actor=admin)
    audit_service.log_event(db, actor=admin, action="USER_ROLE_CHANGED", resource_type="user", resource_id=user.public_id, description=f"Rôle de {user.email} modifié.", metadata={"old_role": old_role, "new_role": user.role.value}); db.commit(); return user


@router.get("/admin/dashboard", response_model=AdminDashboardResponse)
def dashboard(db: Db, _admin: Admin, days: Annotated[int, Query(ge=1, le=366)] = 30):
    return admin_service.get_dashboard(db, days=days)


@router.get("/admin/settings/ai", response_model=AISettingsStatus)
def get_ai_settings(db: Db, _admin: Admin):
    return ai_settings_service.get_status(db)


@router.put("/admin/settings/ai", response_model=AISettingsUpdateResponse)
def update_ai_settings(payload: AISettingsUpdate, db: Db, admin: Admin):
    return ai_settings_service.update_configuration(db, payload.provider, payload.api_key, admin)


@router.post("/admin/settings/ai/test", response_model=AISettingsTestResponse)
def test_ai_settings(payload: AISettingsTestRequest, db: Db, admin: Admin):
    try:
        result = ai_settings_service.test_connection(payload.provider, payload.api_key)
    except Exception:
        audit_service.log_event(db, actor=admin, action="AI_API_KEY_TEST_FAILED", resource_type="assistant_ai", resource_id=payload.provider, description=f"Test du fournisseur {payload.provider} échoué.", status="FAILURE", severity="WARNING", metadata={"provider": payload.provider}); db.commit(); raise
    audit_service.log_event(db, actor=admin, action="AI_API_KEY_TEST_SUCCESS", resource_type="assistant_ai", resource_id=payload.provider, description=f"Test du fournisseur {payload.provider} réussi.", metadata={"provider": payload.provider}); db.commit(); return result


@router.get("/admin/audit-logs", response_model=AuditLogListResponse)
def list_audit_logs(db: Db, _admin: Admin, page: Annotated[int, Query(ge=1)] = 1, page_size: Annotated[int, Query(ge=1, le=100)] = 25, actor_user_id: int | None = None, action: str | None = None, resource_type: str | None = None, severity: Literal["INFO", "WARNING", "ERROR", "CRITICAL"] | None = None, status_filter: Annotated[Literal["SUCCESS", "FAILURE"] | None, Query(alias="status")] = None, search: Annotated[str | None, Query(max_length=200)] = None, date_from: datetime | None = None, date_to: datetime | None = None, sort_order: Literal["asc", "desc"] = "desc"):
    return audit_service.list_logs(db, page=page, page_size=page_size, actor_user_id=actor_user_id, action=action, resource_type=resource_type, severity=severity, status=status_filter, search=search, date_from=date_from, date_to=date_to, sort_order=sort_order)


@router.get("/admin/audit-logs/{audit_public_id}", response_model=AuditLogRead)
def get_audit_log(audit_public_id: UUID, db: Db, _admin: Admin):
    return audit_service.get_log(db, audit_public_id)
