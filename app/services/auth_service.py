"""Authentication-related service helpers.

Keep business logic (user creation, lookup) here so routes remain thin.
"""

from typing import Optional

from app.extensions import db
from app.models import Client, Role, User


class AuthService:
    @staticmethod
    def find_by_email(email: str) -> Optional[User]:
        if not email:
            return None
        return User.query.filter_by(email=email.lower().strip()).first()

    @staticmethod
    def create_user(
        email: str, password: str, first_name: str = None, last_name: str = None
    ) -> User:
        email_norm = (email or "").lower().strip()
        if AuthService.find_by_email(email_norm):
            raise ValueError("email_exists")

        user = User(email=email_norm, first_name=first_name, last_name=last_name)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def create_user_with_role(
        email: str,
        password: str,
        first_name: str = None,
        last_name: str = None,
        role_name: str = None,
    ) -> User:
        if not role_name:
            raise ValueError("role_not_found")

        email_norm = (email or "").lower().strip()
        if AuthService.find_by_email(email_norm):
            raise ValueError("email_exists")

        role = Role.query.filter_by(name=role_name).first()
        if role is None:
            raise ValueError("role_not_found")

        user = User(email=email_norm, first_name=first_name, last_name=last_name)
        user.set_password(password)
        user.roles.append(role)

        try:
            db.session.add(user)
            db.session.flush()

            if role_name == "Client":
                client_name = user.full_name or email_norm
                client = Client(
                    name=client_name,
                    email=email_norm,
                    user_id=user.id,
                )
                db.session.add(client)

            db.session.commit()
            return user
        except Exception:
            db.session.rollback()
            raise
