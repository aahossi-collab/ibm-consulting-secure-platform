from flask import render_template, request, flash, redirect, url_for
from . import public_bp


@public_bp.route("/")
def index():
    return render_template("public/index.html")


@public_bp.route("/about")
def about():
    return render_template("public/about.html")


@public_bp.route("/services")
def services():
    return render_template("public/services.html")


@public_bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        # Basic handling: flash a success message and redirect back
        name = request.form.get("name")
        email = request.form.get("email")
        # In a real app we'd send/store the message; keep simple here
        flash("Votre message a été envoyé.", "success")
        return redirect(url_for("public.contact"))

    return render_template("public/contact.html")
