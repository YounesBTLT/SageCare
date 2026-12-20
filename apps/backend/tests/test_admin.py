"""Contrats HTTP et protections de l'administration."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4
import pytest
from apps.backend.app.api.dependencies import get_current_user, require_admin
from apps.backend.app.main import app
from apps.backend.app.services import admin_service, user_service
from apps.backend.app.repositories import admin_repository
from database.models import Ticket, UserRole


def fake_user(role=UserRole.CLIENT):
    now=datetime.now(UTC)
    return SimpleNamespace(id=2,public_id=uuid4(),email="user@example.com",first_name="Test",last_name="User",role=role,is_active=True,is_verified=True,last_login_at=None,created_at=now,updated_at=now,assigned_tickets=[])


def test_non_admin_is_refused(client):
    app.dependency_overrides[get_current_user]=lambda:fake_user(UserRole.CLIENT)
    assert client.get("/api/v1/users").status_code == 403


def test_admin_lists_users_with_server_filters(client,monkeypatch):
    admin=fake_user(UserRole.ADMIN);app.dependency_overrides[require_admin]=lambda:admin
    captured={}
    def listing(_db,**kwargs):captured.update(kwargs);return {"items":[fake_user()],"page":1,"page_size":20,"total":1,"total_pages":1}
    monkeypatch.setattr(user_service,"list_users",listing)
    response=client.get("/api/v1/users?role=client&search=test&is_active=true")
    assert response.status_code==200 and response.json()["total"]==1
    assert captured["role"]==UserRole.CLIENT and captured["search"]=="test" and captured["is_active"] is True


def test_admin_lists_only_active_technicians(client, monkeypatch):
    app.dependency_overrides[require_admin] = lambda: fake_user(UserRole.ADMIN)
    captured = {}
    monkeypatch.setattr(user_service, "list_users", lambda _db, **kwargs: (captured.update(kwargs) or {"items": [], "page": 1, "page_size": 20, "total": 0, "total_pages": 0}))
    response = client.get("/api/v1/users/technicians")
    assert response.status_code == 200
    assert captured["role"] == UserRole.TECHNICIAN
    assert captured["is_active"] is True


def test_admin_dashboard_contract(client,monkeypatch):
    app.dependency_overrides[require_admin]=lambda:fake_user(UserRole.ADMIN)
    monkeypatch.setattr(admin_service,"get_dashboard",lambda *_args,**_kwargs:{"kpis":{"total_users":1,"active_users":1,"total_clients":0,"total_technicians":0,"total_tickets":0,"open_tickets":0,"in_progress_tickets":0,"waiting_client_tickets":0,"resolved_tickets":0,"closed_tickets":0,"critical_tickets":0,"unassigned_tickets":0,"average_resolution_time_hours":None},"status_distribution":[],"priority_distribution":[],"ticket_trend":[],"technician_workload":[],"generated_at":datetime.now(UTC)})
    response=client.get("/api/v1/admin/dashboard?days=7")
    assert response.status_code==200 and response.json()["kpis"]["total_users"]==1


def test_admin_dashboard_uses_mapped_ticket_columns(monkeypatch):
    captured = []
    empty_kpis = {
        "total_users": 0, "active_users": 0, "total_clients": 0,
        "total_technicians": 0, "total_tickets": 0, "open_tickets": 0,
        "in_progress_tickets": 0, "waiting_client_tickets": 0,
        "resolved_tickets": 0, "closed_tickets": 0, "critical_tickets": 0,
        "unassigned_tickets": 0, "average_resolution_time_hours": None,
    }
    monkeypatch.setattr(admin_repository, "dashboard_kpis", lambda _session: empty_kpis)
    monkeypatch.setattr(
        admin_repository,
        "distributions",
        lambda _session, column: captured.append(column) or [],
    )
    monkeypatch.setattr(admin_repository, "ticket_trend", lambda *_args: [])
    monkeypatch.setattr(admin_repository, "technician_workload", lambda _session: [])

    result = admin_service.get_dashboard(object(), days=30)

    assert captured == [Ticket.status, Ticket.priority]
    assert result.kpis.total_tickets == 0
    assert result.kpis.total_technicians == 0
    assert result.status_distribution == []
    assert result.priority_distribution == []
    assert result.ticket_trend == []
    assert result.technician_workload == []


def test_last_active_admin_cannot_be_deactivated(monkeypatch):
    admin=fake_user(UserRole.ADMIN);admin.id=1
    monkeypatch.setattr(user_service.repository,"get_by_public_id",lambda *_:admin)
    monkeypatch.setattr(user_service.repository,"count_active_admins",lambda *_:1)
    with pytest.raises(user_service.UserProtectionError):user_service.set_active(SimpleNamespace(),admin.public_id,False,actor=fake_user(UserRole.ADMIN))


@pytest.mark.parametrize("current_role", [UserRole.TECHNICIAN, UserRole.ADMIN])
def test_existing_user_cannot_be_changed_to_client(monkeypatch, current_role):
    target = fake_user(current_role)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)
    with pytest.raises(user_service.ClientRoleAssignmentForbiddenError) as error:
        user_service.change_role(SimpleNamespace(), target.public_id, UserRole.CLIENT, actor=fake_user(UserRole.ADMIN))
    assert error.value.status_code == 409
    assert error.value.code == "CLIENT_ROLE_ASSIGNMENT_FORBIDDEN"


def test_role_endpoint_returns_409_when_destination_is_client(client, monkeypatch):
    app.dependency_overrides[require_admin] = lambda: fake_user(UserRole.ADMIN)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: fake_user(UserRole.TECHNICIAN))
    response = client.patch(f"/api/v1/users/{uuid4()}/role", json={"role": "client"})
    assert response.status_code == 409
    assert response.json()["detail"] == {
        "code": "CLIENT_ROLE_ASSIGNMENT_FORBIDDEN",
        "message": "Un utilisateur existant ne peut pas être modifié vers le rôle Client.",
    }


@pytest.mark.parametrize("requested_role", [UserRole.TECHNICIAN, UserRole.ADMIN])
def test_client_role_is_immutable(monkeypatch, requested_role):
    target = fake_user(UserRole.CLIENT)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)

    with pytest.raises(user_service.ClientRoleImmutableError) as error:
        user_service.change_role(SimpleNamespace(), target.public_id, requested_role, actor=fake_user(UserRole.ADMIN))

    assert error.value.status_code == 400
    assert error.value.code == "CLIENT_ROLE_IMMUTABLE"
    assert target.role == UserRole.CLIENT


def test_client_to_client_is_an_accepted_no_op(monkeypatch):
    target = fake_user(UserRole.CLIENT)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)
    monkeypatch.setattr(
        user_service.repository,
        "update_user",
        lambda *_args, **_kwargs: pytest.fail("Une transition identique ne doit pas écrire en base."),
    )

    assert user_service.change_role(SimpleNamespace(), target.public_id, UserRole.CLIENT) is target


def test_client_other_fields_remain_editable(monkeypatch):
    target = fake_user(UserRole.CLIENT)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)
    monkeypatch.setattr(
        user_service.repository,
        "update_user",
        lambda _session, user, **changes: SimpleNamespace(**{**user.__dict__, **changes}),
    )

    updated = user_service.update_user(
        SimpleNamespace(), target.public_id, user_service.UserUpdate(first_name="Nouveau prénom")
    )
    assert updated.first_name == "Nouveau prénom"
    assert updated.role == UserRole.CLIENT


@pytest.mark.parametrize("requested_role", ["technician", "admin"])
def test_role_endpoint_rejects_direct_client_transition(client, monkeypatch, requested_role):
    target = fake_user(UserRole.CLIENT)
    app.dependency_overrides[require_admin] = lambda: fake_user(UserRole.ADMIN)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)

    response = client.patch(f"/api/v1/users/{target.public_id}/role", json={"role": requested_role})

    assert response.status_code == 400
    assert response.json()["detail"] == {
        "code": "CLIENT_ROLE_IMMUTABLE",
        "message": "Le rôle d'un client ne peut pas être modifié.",
    }


def test_multi_field_update_is_rejected_before_any_client_change(client, monkeypatch):
    target = fake_user(UserRole.CLIENT)
    original_first_name = target.first_name
    app.dependency_overrides[require_admin] = lambda: fake_user(UserRole.ADMIN)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)
    monkeypatch.setattr(
        user_service.repository,
        "update_user",
        lambda *_args, **_kwargs: pytest.fail("Aucune modification ne doit être appliquée."),
    )

    response = client.patch(
        f"/api/v1/users/{target.public_id}",
        json={"first_name": "Nouveau prénom", "role": "technician"},
    )

    assert response.status_code == 400
    assert target.first_name == original_first_name


def test_admin_can_still_create_a_client(client, dummy_db, monkeypatch):
    created = fake_user(UserRole.CLIENT)
    app.dependency_overrides[require_admin] = lambda: fake_user(UserRole.ADMIN)
    dummy_db.commit = lambda: None
    monkeypatch.setattr(user_service, "create_user", lambda *_args, **_kwargs: created)

    response = client.post(
        "/api/v1/users",
        json={
            "email": "new.client@example.com",
            "password": "StrongPass123",
            "first_name": "Nouveau",
            "last_name": "Client",
            "role": "client",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "client"


@pytest.mark.parametrize("role", [UserRole.CLIENT, UserRole.TECHNICIAN])
def test_non_admin_cannot_change_a_role(client, role):
    app.dependency_overrides[get_current_user] = lambda: fake_user(role)
    response = client.patch(f"/api/v1/users/{uuid4()}/role", json={"role": "admin"})
    assert response.status_code == 403


def test_technician_can_be_promoted_to_admin(monkeypatch):
    target = fake_user(UserRole.TECHNICIAN); actor = fake_user(UserRole.ADMIN); actor.id = 99
    session = SimpleNamespace(commit=lambda: None)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)
    monkeypatch.setattr(user_service.repository, "update_user", lambda _session, user, **changes: SimpleNamespace(**{**user.__dict__, **changes}))
    assert user_service.change_role(session, target.public_id, UserRole.ADMIN, actor=actor).role == UserRole.ADMIN


def test_admin_can_be_changed_to_technician_when_another_admin_remains(monkeypatch):
    target = fake_user(UserRole.ADMIN); actor = fake_user(UserRole.ADMIN); actor.id = 99
    session = SimpleNamespace(commit=lambda: None)
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)
    monkeypatch.setattr(user_service.repository, "count_active_admins", lambda *_: 2)
    monkeypatch.setattr(user_service.repository, "update_user", lambda _session, user, **changes: SimpleNamespace(**{**user.__dict__, **changes}))
    assert user_service.change_role(session, target.public_id, UserRole.TECHNICIAN, actor=actor).role == UserRole.TECHNICIAN


def test_last_active_admin_role_remains_protected(monkeypatch):
    target = fake_user(UserRole.ADMIN); actor = fake_user(UserRole.ADMIN); actor.id = 99
    monkeypatch.setattr(user_service.repository, "get_by_public_id", lambda *_: target)
    monkeypatch.setattr(user_service.repository, "count_active_admins", lambda *_: 1)
    with pytest.raises(user_service.UserProtectionError):
        user_service.change_role(SimpleNamespace(), target.public_id, UserRole.TECHNICIAN, actor=actor)
