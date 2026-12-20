"""Règles métier des utilisateurs, sans exposition HTTP publique."""

from __future__ import annotations

from math import ceil
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from apps.backend.app.core.config import settings
from apps.backend.app.core.security import WeakPasswordError, hash_password, validate_password, verify_password
from apps.backend.app.repositories import user_repository as repository
from apps.backend.app.schemas.user import CurrentUserPasswordUpdate, CurrentUserProfileUpdate, UserCreate, UserListResponse, UserUpdate
from apps.backend.app.services import audit_service
from database.models import User, UserRole


MIN_PAGE_SIZE = 1
MAX_PAGE_SIZE = 100


class UserServiceError(ValueError):
    code = "USER_ERROR"
    status_code = 400

    @property
    def message(self):
        return str(self)


class UserNotFoundError(UserServiceError):
    code = "USER_NOT_FOUND"
    status_code = 404


class EmailAlreadyExistsError(UserServiceError):
    code = "EMAIL_ALREADY_EXISTS"


class IncorrectCurrentPasswordError(UserServiceError):
    code = "INCORRECT_CURRENT_PASSWORD"


class InvalidNewPasswordError(UserServiceError):
    code = "WEAK_PASSWORD"


class InvalidUserRoleError(UserServiceError):
    code = "INVALID_USER_ROLE"


class ClientRoleAssignmentForbiddenError(UserServiceError):
    code = "CLIENT_ROLE_ASSIGNMENT_FORBIDDEN"
    status_code = 409


class ClientRoleImmutableError(UserServiceError):
    code = "CLIENT_ROLE_IMMUTABLE"
    status_code = 400


def normalize_email(email: str) -> str:
    return email.strip().lower()


def create_user(
    session: Session,
    data: UserCreate,
    *,
    force_verified: bool = False,
) -> User:
    email = normalize_email(str(data.email))
    validate_password(data.password, settings.password_min_length)
    if repository.email_exists(session, email):
        raise EmailAlreadyExistsError("Cette adresse email existe déjà.")
    try:
        return repository.create_user(
            session,
            email=email,
            password_hash=hash_password(data.password),
            first_name=data.first_name.strip(),
            last_name=data.last_name.strip(),
            role=data.role,
            is_active=True,
            is_verified=force_verified,
        )
    except IntegrityError as error:
        raise EmailAlreadyExistsError("Cette adresse email existe déjà.") from error


def get_user(session: Session, public_id: UUID) -> User:
    user = repository.get_by_public_id(session, public_id)
    if user is None:
        raise UserNotFoundError("Utilisateur introuvable.")
    return user


def list_users(session: Session, *, page: int, page_size: int, role=None, is_active=None, search=None, sort_by="created_at", sort_order="desc") -> UserListResponse:
    if page < 1 or not MIN_PAGE_SIZE <= page_size <= MAX_PAGE_SIZE:
        raise ValueError("Pagination invalide.")
    filters = {key: value for key, value in {"role": role, "is_active": is_active, "search": search}.items() if value is not None}
    total = repository.count_users(session, **filters)
    items = repository.list_users(
        session, offset=(page - 1) * page_size, limit=page_size,
        sort_by=sort_by, sort_order=sort_order, **filters
    )
    return UserListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=ceil(total / page_size) if total else 0,
    )


def update_user(session: Session, public_id: UUID, data: UserUpdate) -> User:
    user = get_user(session, public_id)
    changes = data.model_dump(exclude_unset=True)
    return repository.update_user(session, user, **changes)


def update_current_user_profile(session: Session, user: User, data: CurrentUserProfileUpdate) -> User:
    email = normalize_email(str(data.email))
    existing = repository.get_by_email(session, email)
    if existing is not None and existing.id != user.id:
        raise EmailAlreadyExistsError("Cette adresse email est déjà utilisée.")
    old_email = user.email
    changed_fields = [field for field, old, new in (
        ("first_name", user.first_name, data.first_name),
        ("last_name", user.last_name, data.last_name),
        ("email", old_email, email),
    ) if old != new]
    if not changed_fields:
        return user
    try:
        result = repository.update_user(
            session, user, first_name=data.first_name, last_name=data.last_name, email=email
        )
        audit_service.log_event(
            session, action="PROFILE_UPDATED", resource_type="user",
            resource_id=user.public_id, description="Profil utilisateur mis à jour.",
            actor=user, metadata={"changed_fields": changed_fields},
        )
        if old_email != email:
            audit_service.log_event(
                session, action="EMAIL_CHANGED", resource_type="user",
                resource_id=user.public_id, description="Adresse email du profil mise à jour.",
                actor=user,
            )
        session.commit()
        session.refresh(result)
        return result
    except IntegrityError as error:
        session.rollback()
        raise EmailAlreadyExistsError("Cette adresse email est déjà utilisée.") from error


def change_current_user_password(session: Session, user: User, data: CurrentUserPasswordUpdate) -> None:
    if not verify_password(data.current_password, user.password_hash):
        raise IncorrectCurrentPasswordError("Le mot de passe actuel est incorrect.")
    try:
        validate_password(data.new_password, settings.password_min_length)
    except WeakPasswordError as error:
        raise InvalidNewPasswordError(str(error)) from error
    user.password_hash = hash_password(data.new_password)
    session.flush()
    audit_service.log_event(
        session, action="PASSWORD_CHANGED", resource_type="user",
        resource_id=user.public_id, description="Mot de passe du profil mis à jour.", actor=user,
    )
    session.commit()


def set_active(session: Session, public_id: UUID, is_active: bool, *, actor: User | None = None) -> User:
    user = get_user(session, public_id)
    if not is_active and actor is not None and user.id == actor.id:
        raise UserProtectionError("Vous ne pouvez pas désactiver votre propre compte.")
    if not is_active and user.role == UserRole.ADMIN and user.is_active and repository.count_active_admins(session) <= 1:
        raise UserProtectionError("Vous ne pouvez pas désactiver le dernier administrateur actif.")
    result = repository.update_user(session, user, is_active=is_active)
    session.commit()
    return result


def validate_role_change(session: Session, public_id: UUID, role: UserRole, *, actor: User | None = None) -> User:
    if not isinstance(role, UserRole):
        raise InvalidUserRoleError("Rôle utilisateur invalide.")
    user = get_user(session, public_id)
    if user.role == UserRole.CLIENT and role != UserRole.CLIENT:
        raise ClientRoleImmutableError("Le rôle d'un client ne peut pas être modifié.")
    if user.role != UserRole.CLIENT and role == UserRole.CLIENT:
        raise ClientRoleAssignmentForbiddenError(
            "Un utilisateur existant ne peut pas être modifié vers le rôle Client."
        )
    if actor is not None and user.id == actor.id and role != user.role:
        raise UserProtectionError("Vous ne pouvez pas modifier votre propre rôle.")
    if user.role == UserRole.ADMIN and role != UserRole.ADMIN and user.is_active and repository.count_active_admins(session) <= 1:
        raise UserProtectionError("Vous ne pouvez pas retirer le rôle du dernier administrateur actif.")
    if user.role == UserRole.TECHNICIAN and role != UserRole.TECHNICIAN and any(t.status.value not in {"resolved", "closed", "cancelled"} for t in user.assigned_tickets):
        raise UserProtectionError("Ce technicien possède encore des tickets actifs.")
    return user


def change_role(session: Session, public_id: UUID, role: UserRole, *, actor: User | None = None) -> User:
    user = validate_role_change(session, public_id, role, actor=actor)
    if role == user.role:
        return user
    result = repository.update_user(session, user, role=role)
    session.commit()
    return result


class UserProtectionError(UserServiceError):
    code = "USER_PROTECTION_CONFLICT"
    status_code = 409


__all__ = [
    "EmailAlreadyExistsError",
    "IncorrectCurrentPasswordError",
    "InvalidNewPasswordError",
    "ClientRoleAssignmentForbiddenError",
    "ClientRoleImmutableError",
    "InvalidUserRoleError",
    "UserNotFoundError",
    "WeakPasswordError",
    "change_role",
    "change_current_user_password",
    "create_user",
    "get_user",
    "list_users",
    "normalize_email",
    "set_active",
    "update_user",
    "update_current_user_profile",
    "validate_role_change",
]
