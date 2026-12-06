from app.core.security.password import hash_password
from app.models.organization import Organization
from app.models.permission import Permission
from app.models.role import Role
from app.models.role_permission import role_permissions
from app.models.user import User
from app.models.user_role import user_roles


PASSWORD = "SecurePassword123!"


def make_user(db, organization_id, email):
    user = User(
        organization_id=organization_id,
        email=email,
        password_hash=hash_password(PASSWORD),
        full_name=email.split("@")[0],
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def grant_permissions(db, organization_id, user, names):
    role = Role(
        organization_id=organization_id,
        name=f"Roadmap Admin {user.id}",
        is_active=True,
    )
    db.add(role)
    permissions = []
    for name in names:
        permission = Permission(name=name, description=name)
        db.add(permission)
        permissions.append(permission)
    db.flush()
    db.execute(role_permissions.insert(), [
        {"role_id": role.id, "permission_id": permission.id}
        for permission in permissions
    ])
    db.execute(user_roles.insert().values(user_id=user.id, role_id=role.id))


def login(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_meeting_ai_and_search_are_tenant_scoped(client, db_session, organization):
    host = make_user(db_session, organization.id, "roadmap.host@example.com")
    member = make_user(db_session, organization.id, "roadmap.member@example.com")
    grant_permissions(db_session, organization.id, host, [
        "MEETING_CREATE",
        "MEETING_START",
        "MEETING_END",
        "MEETING_REMOVE_PARTICIPANT",
        "AI_ASSISTANT_USE",
    ])

    other = Organization(name="Other Roadmap Org", slug="other-roadmap-org")
    db_session.add(other)
    db_session.flush()
    outsider = make_user(db_session, other.id, "roadmap.outside@example.com")
    db_session.commit()

    host_headers = login(client, host.email)
    member_headers = login(client, member.email)
    outsider_headers = login(client, outsider.email)

    meeting = client.post(
        "/api/v1/meetings",
        headers=host_headers,
        json={
            "title": "Tenant-safe planning",
            "starts_at": "2027-01-01T10:00:00Z",
            "participant_user_ids": [member.id],
        },
    )
    assert meeting.status_code == 201, meeting.text
    meeting_id = meeting.json()["id"]

    started = client.post(f"/api/v1/meetings/{meeting_id}/start", headers=host_headers)
    assert started.status_code == 200
    removed = client.post(
        f"/api/v1/meetings/{meeting_id}/participants/{member.id}/remove",
        headers=host_headers,
        json={"blocked_rejoin": True},
    )
    assert removed.status_code == 204

    denied = client.get(f"/api/v1/meetings/{meeting_id}/participants", headers=outsider_headers)
    assert denied.status_code in {404, 403}

    conversation = client.post(
        "/api/v1/ai/conversations",
        headers=host_headers,
        json={"title": "Policy help"},
    )
    assert conversation.status_code == 201

    messages = client.post(
        f"/api/v1/ai/conversations/{conversation.json()['id']}/messages",
        headers=host_headers,
        json={"content": "leave policy"},
    )
    assert messages.status_code == 200
    assert len(messages.json()) == 2

    denied_member = client.get(
        f"/api/v1/ai/conversations/{conversation.json()['id']}/messages",
        headers=member_headers,
    )
    assert denied_member.status_code == 404

    search = client.get("/api/v1/search?q=roadmap", headers=host_headers)
    assert search.status_code == 200
