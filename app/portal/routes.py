from flask import redirect, url_for
from flask_login import current_user
from . import portal_bp


@portal_bp.route("")
def portal_entry():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))
