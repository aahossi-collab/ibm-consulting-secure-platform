from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import login_required

from app.auth.decorators import role_required
from app.models import Role, User
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from .forms import UserCreateForm
from . import admin_bp


@admin_bp.route("/")
@login_required
@role_required("Administrator")
def index():
    stats = AdminService.statistics()
    users = AdminService.list_users()
    roles = AdminService.list_roles()
    permissions = AdminService.list_permissions()
    audit_logs = AdminService.list_audit_logs(limit=50)
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        users=users,
        roles=roles,
        permissions=permissions,
        audit_logs=audit_logs,
    )


@admin_bp.route("/users")
@login_required
@role_required("Administrator")
def list_users():
    users = AdminService.list_users()
    return render_template("admin/users/list.html", users=users)


@admin_bp.route("/users/create", methods=["GET", "POST"])
@login_required
@role_required("Administrator")
def create_user():
    form = UserCreateForm()
    form.role.choices = [(role.name, role.name) for role in Role.query.order_by(Role.name).all()]

    if form.validate_on_submit():
        try:
            AuthService.create_user_with_role(
                email=form.email.data,
                password=form.password.data,
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                role_name=form.role.data,
            )
            flash("User created successfully.", "success")
            return redirect(url_for("admin.list_users"))
        except ValueError as exc:
            if str(exc) == "email_exists":
                form.email.errors.append("An account with this email already exists.")
            elif str(exc) == "role_not_found":
                form.role.errors.append("Selected role was not found.")
            else:
                flash("An unexpected error occurred while creating the user.", "danger")
        except Exception:
            flash("An unexpected error occurred while creating the user.", "danger")

    return render_template("admin/users/create.html", form=form)


@admin_bp.route("/users/<uuid:user_id>/deactivate", methods=["POST"])
@login_required
@role_required("Administrator")
def deactivate_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = False
    _commit_user_status(user)
    flash("User deactivated successfully.", "success")
    return redirect(url_for("admin.list_users"))


@admin_bp.route("/users/<uuid:user_id>/activate", methods=["POST"])
@login_required
@role_required("Administrator")
def activate_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = True
    _commit_user_status(user)
    flash("User activated successfully.", "success")
    return redirect(url_for("admin.list_users"))


def _commit_user_status(user: User) -> None:
    try:
        from app.extensions import db

        db.session.add(user)
        db.session.commit()
    except Exception:
        from app.extensions import db

        db.session.rollback()
        abort(500)
