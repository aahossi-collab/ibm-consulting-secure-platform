import os
import tempfile

import pytest

from app import create_app
from app.extensions import db as _db
from app.models import Case, Client, Document, Permission, Role, User


def get_csrf(html: str):
    import re

    m = re.search(
        r'name=["\']csrf_token["\'] type=["\']hidden["\'] value=["\']([^"\']+)["\']',
        html,
    )
    if m:
        return m.group(1)
    m = re.search(r'name=["\']csrf_token["\'] value=["\']([^"\']+)["\']', html)
    return m.group(1) if m else None


@pytest.fixture
def app():
    app = create_app("testing")
    app.config.update({
        "WTF_CSRF_ENABLED": True,
        "TESTING": True,
    })

    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password):
    r = client.get("/auth/login")
    csrf = get_csrf(r.data.decode())
    data = {"email": email, "password": password, "csrf_token": csrf}
    return client.post("/auth/login", data=data, follow_redirects=False)


def create_permission(name):
    permission = Permission.query.filter_by(name=name).first()
    if permission is None:
        permission = Permission(name=name)
        _db.session.add(permission)
    return permission


def create_role(name, permission_names=None):
    role = Role.query.filter_by(name=name).first()
    if role is None:
        role = Role(name=name)
        _db.session.add(role)
    if permission_names is not None:
        role.permissions = [create_permission(name) for name in permission_names]
    return role


def create_user_with_role(email, password, role_name, role_permissions=None):
    user = User(email=email)
    user.set_password(password)
    role = create_role(role_name, role_permissions)
    user.roles.append(role)
    _db.session.add(user)
    _db.session.commit()
    return user


def create_test_document(case, filename, content=b"test-content"):
    fd, path = tempfile.mkstemp(prefix="doc_", suffix=".txt")
    os.close(fd)
    with open(path, "wb") as file_obj:
        file_obj.write(content)

    document = Document(
        title="test",
        original_filename=filename,
        storage_path=path,
        mime_type="text/plain",
        file_size=os.path.getsize(path),
        version=1,
        confidential=False,
        case_id=case.id,
    )
    _db.session.add(document)
    _db.session.commit()
    return document


def test_client_cannot_download_other_client_document(client, app):
    with app.app_context():
        create_role("Client", ["read_case"])
        user_a = create_user_with_role("a@example.com", "Password123!", "Client", ["read_case"])
        user_b = create_user_with_role("b@example.com", "Password123!", "Client", ["read_case"])

        client_a = Client(name="Client A", email="a@example.com", user_id=user_a.id)
        client_b = Client(name="Client B", email="b@example.com", user_id=user_b.id)
        _db.session.add_all([client_a, client_b])
        _db.session.commit()

        case_b = Case(title="Case B", description="Case B", client_id=client_b.id, status="open")
        _db.session.add(case_b)
        _db.session.commit()

        document_b = create_test_document(case_b, "other.txt")

    login_response = login(client, "a@example.com", "Password123!")
    assert login_response.status_code == 302

    response = client.get(f"/client/documents/{document_b.id}/download")
    assert response.status_code == 403


def test_client_can_download_their_own_document(client, app):
    with app.app_context():
        create_role("Client", ["read_case"])
        user_a = create_user_with_role("a2@example.com", "Password123!", "Client", ["read_case"])
        client_a = Client(name="Client A2", email="a2@example.com", user_id=user_a.id)
        _db.session.add(client_a)
        _db.session.commit()

        case_a = Case(title="Case A2", description="Case A2", client_id=client_a.id, status="open")
        _db.session.add(case_a)
        _db.session.commit()

        document_a = create_test_document(case_a, "self.txt")

    login_response = login(client, "a2@example.com", "Password123!")
    assert login_response.status_code == 302

    response = client.get(f"/client/documents/{document_a.id}/download")
    assert response.status_code == 200
    assert response.data == b"test-content"


def test_administrator_can_download_any_document(client, app):
    with app.app_context():
        create_role("Administrator", ["view_case"])
        create_role("Client", ["read_case"])
        user_admin = create_user_with_role("admin@example.com", "Password123!", "Administrator", ["view_case"])
        user_b = create_user_with_role("b2@example.com", "Password123!", "Client", ["read_case"])

        client_b2 = Client(name="Client B2", email="b2@example.com", user_id=user_b.id)
        _db.session.add(client_b2)
        _db.session.commit()

        case_b2 = Case(title="Case B2", description="Case B2", client_id=client_b2.id, status="open")
        _db.session.add(case_b2)
        _db.session.commit()

        document_b2 = create_test_document(case_b2, "admin.txt")

    login_response = login(client, "admin@example.com", "Password123!")
    assert login_response.status_code == 302

    response = client.get(f"/client/documents/{document_b2.id}/download")
    assert response.status_code == 200
    assert response.data == b"test-content"
