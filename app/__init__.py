import os
from flask import Flask, redirect, url_for

from config import config_by_name
from .extensions import csrf, db, login_manager, migrate, limiter
from app.security.rbac import RbacManager
from .auth import auth_bp
from .public import public_bp
from .client import client_bp
from .admin import admin_bp
from .consultant import consultant_bp
from .dashboard import dashboard_bp
from .portal import portal_bp
from . import models  # noqa: F401


def create_app(config_name=None):
    config_name = config_name or os.getenv("FLASK_ENV", "development")
    config_class = config_by_name.get(config_name, config_by_name["development"])

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    register_extensions(app)
    register_blueprints(app)

    return app


def register_extensions(app):
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    RbacManager.init_app(app)
    login_manager.login_view = app.config.get("LOGIN_VIEW")
    login_manager.session_protection = "strong"

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, user_id)


def register_blueprints(app):
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp, url_prefix="/portal")
    app.register_blueprint(client_bp, url_prefix="/portal/client")
    app.register_blueprint(consultant_bp, url_prefix="/portal/consultant")
    app.register_blueprint(dashboard_bp, url_prefix="/portal")
    app.register_blueprint(admin_bp, url_prefix="/portal/admin")
    app.register_blueprint(portal_bp, url_prefix="/portal")

    if "auth.login" in app.view_functions:
        app.add_url_rule(
            "/login",
            endpoint="legacy.login",
            view_func=lambda: redirect(url_for("auth.login")),
            methods=["GET", "POST"],
        )
        app.add_url_rule(
            "/auth/login",
            endpoint="legacy.auth_login",
            view_func=lambda: redirect(url_for("auth.login")),
            methods=["GET", "POST"],
        )
    if "auth.register" in app.view_functions:
        app.add_url_rule(
            "/auth/register",
            endpoint="legacy.auth_register",
            view_func=lambda: redirect(url_for("auth.register")),
            methods=["GET", "POST"],
        )
    if "auth.logout" in app.view_functions:
        app.add_url_rule(
            "/logout",
            endpoint="legacy.logout",
            view_func=lambda: redirect(url_for("auth.logout")),
            methods=["GET"],
        )
        app.add_url_rule(
            "/auth/logout",
            endpoint="legacy.auth_logout",
            view_func=lambda: redirect(url_for("auth.logout")),
            methods=["GET"],
        )
    if "auth.reset_password_request" in app.view_functions:
        app.add_url_rule(
            "/auth/reset-password",
            endpoint="legacy.auth_reset_password_request",
            view_func=lambda: redirect(url_for("auth.reset_password_request")),
            methods=["GET", "POST"],
        )
    if "auth.reset_password" in app.view_functions:
        app.add_url_rule(
            "/auth/reset-password/<token>",
            endpoint="legacy.auth_reset_password",
            view_func=lambda token: redirect(url_for("auth.reset_password", token=token)),
            methods=["GET", "POST"],
        )
    if "dashboard.index" in app.view_functions:
        app.add_url_rule(
            "/dashboard",
            endpoint="legacy.dashboard",
            view_func=lambda: redirect(url_for("dashboard.index")),
            methods=["GET"],
        )

    login_manager.login_view = "auth.login"
