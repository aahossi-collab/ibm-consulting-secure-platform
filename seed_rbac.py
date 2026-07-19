import os

from app import create_app
from app.extensions import db
from app.models import Permission, Role


PERMISSIONS = [
    "view_case",
    "upload_document",
    "manage_users",
    "manage_cases",
    "manage_documents",
]

ROLE_PERMISSIONS = {
    "Administrator": [
        "view_case",
        "upload_document",
        "manage_users",
        "manage_cases",
        "manage_documents",
    ],
    "Consultant": [
        "view_case",
        "upload_document",
        "manage_cases",
        "manage_documents",
    ],
    "Lawyer": [
        "view_case",
        "upload_document",
    ],
    "Client": [
        "view_case",
        "upload_document",
    ],
}


def get_app():
    env = os.getenv("FLASK_ENV", "development")
    return create_app(env)


def find_or_create_permission(name: str):
    permission = Permission.query.filter_by(name=name).first()
    if permission is None:
        permission = Permission(name=name)
        db.session.add(permission)
    return permission


def find_or_create_role(name: str):
    role = Role.query.filter_by(name=name).first()
    if role is None:
        role = Role(name=name)
        db.session.add(role)
    return role


def seed_permissions():
    created = 0
    permissions = {}

    for name in PERMISSIONS:
        permission = Permission.query.filter_by(name=name).first()
        if permission is None:
            permission = Permission(name=name)
            db.session.add(permission)
            created += 1
        permissions[name] = permission

    return permissions, created


def seed_roles(permissions):
    created = 0
    roles = {}

    for role_name, permission_names in ROLE_PERMISSIONS.items():
        role = Role.query.filter_by(name=role_name).first()
        if role is None:
            role = Role(name=role_name)
            db.session.add(role)
            created += 1

        role.permissions = [permissions[name] for name in permission_names]
        roles[role_name] = role

    return roles, created


def remove_obsolete_permissions(desired_permissions):
    existing_permissions = Permission.query.filter(
        ~Permission.name.in_(desired_permissions)
    ).all()
    removed = 0
    for permission in existing_permissions:
        db.session.delete(permission)
        removed += 1
    return removed


def main():
    app = get_app()
    with app.app_context():
        permissions, permission_created = seed_permissions()
        roles, role_created = seed_roles(permissions)
        obsolete_removed = remove_obsolete_permissions(PERMISSIONS)
        db.session.commit()

        print("RBAC seeding terminé")
        print(f"Permissions créées : {permission_created}")
        print(f"Rôles créés : {role_created}")
        print(f"Permissions obsolètes supprimées : {obsolete_removed}")
        print("Rôles et permissions configurés :")
        for role_name, role in roles.items():
            permission_names = [permission.name for permission in role.permissions]
            print(f"  - {role_name}: {', '.join(permission_names)}")


if __name__ == "__main__":
    main()
