from flask import abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required

from app.auth.decorators import role_required
from app.models import Case, Client, Document
from app.security.audit import AuditLogger
from app.security.rbac import (
    PERMISSION_MANAGE_CASES,
    PERMISSION_UPLOAD_DOCUMENT,
    PERMISSION_VIEW_CASE,
    require_permission,
)
from app.services.case_service import CaseService
from app.services.document_service import DocumentService
from . import client_bp
from .forms import (
    CaseCreateForm,
    CaseUpdateForm,
    DocumentUploadForm,
)


@client_bp.route("/")
@login_required
@role_required("Client")
def index():
    cases = CaseService.list_cases_for_user(current_user)
    document_count = (
        Document.query.join(Document.case)
        .join(Case.client)
        .filter(Client.user_id == current_user.id)
        .count()
    )
    latest_documents = (
        Document.query.join(Document.case)
        .join(Case.client)
        .filter(Client.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .limit(5)
        .all()
    )

    dossiers_en_cours = sum(1 for case in cases if case.status != "closed")
    last_activity = None
    if cases or latest_documents:
        activity_dates = [case.updated_at for case in cases]
        activity_dates += [document.created_at for document in latest_documents]
        last_activity = max(activity_dates)

    return render_template(
        "client/dashboard.html",
        cases=cases,
        document_count=document_count,
        dossiers_en_cours=dossiers_en_cours,
        latest_documents=latest_documents,
        last_activity=last_activity,
    )


@client_bp.route("/cases")
@login_required
@require_permission(PERMISSION_VIEW_CASE)
def list_cases():
    query = request.args.get("q", "")
    if query:
        cases = CaseService.search_cases(query, user=current_user)
    else:
        cases = CaseService.list_cases_for_user(current_user)
    return render_template("client/cases/list.html", cases=cases, query=query)


@client_bp.route("/cases/create", methods=["GET", "POST"])
@login_required
@require_permission(PERMISSION_MANAGE_CASES)
def create_case():
    form = CaseCreateForm()
    form.client_id.choices = [
        (str(client.id), client.name) for client in Client.query.order_by(Client.name).all()
    ]
    if form.validate_on_submit():
        CaseService.create_case(
            title=form.title.data,
            description=form.description.data,
            client_id=form.client_id.data,
        )
        flash("Case created successfully.", "success")
        return redirect(url_for("client.list_cases"))
    return render_template("client/cases/create.html", form=form)


@client_bp.route("/cases/<uuid:case_id>/edit", methods=["GET", "POST"])
@login_required
@require_permission(PERMISSION_MANAGE_CASES)
def update_case(case_id):
    if not CaseService.is_case_owner(case_id, current_user):
        abort(403)

    case = Case.query.get_or_404(str(case_id))
    form = CaseUpdateForm(obj=case)
    if form.validate_on_submit():
        CaseService.update_case(
            case_id=case.id,
            title=form.title.data,
            description=form.description.data,
            status=form.status.data,
        )
        flash("Case updated successfully.", "success")
        return redirect(url_for("client.list_cases"))
    return render_template("client/cases/edit.html", form=form, case=case)


@client_bp.route("/cases/<uuid:case_id>/close", methods=["POST"])
@login_required
@require_permission(PERMISSION_MANAGE_CASES)
def close_case(case_id):
    if not CaseService.is_case_owner(case_id, current_user):
        abort(403)

    CaseService.close_case(case_id)
    flash("Case closed successfully.", "success")
    return redirect(url_for("client.list_cases"))


@client_bp.route("/cases/<uuid:case_id>/documents")
@login_required
@require_permission(PERMISSION_VIEW_CASE)
def list_documents(case_id):
    if not CaseService.is_case_owner(case_id, current_user):
        abort(403)

    case = Case.query.get_or_404(str(case_id))
    documents = case.documents.order_by(Document.version.desc()).all()
    return render_template(
        "client/documents/list.html",
        case=case,
        documents=documents,
    )


@client_bp.route("/cases/<uuid:case_id>/documents/upload", methods=["GET", "POST"])
@login_required
@require_permission(PERMISSION_UPLOAD_DOCUMENT)
def upload_document(case_id):
    if not CaseService.is_case_owner(case_id, current_user):
        abort(403)

    form = DocumentUploadForm()
    if form.validate_on_submit():
        file_storage = request.files.get("file")
        document = DocumentService.upload_document(
            file_storage,
            title=form.title.data,
            case_id=case_id,
            confidential=form.confidential.data,
            uploader_id=current_user.id,
        )
        AuditLogger.log_document_uploaded(current_user, document.id)
        flash("Document uploaded successfully.", "success")
        return redirect(url_for("client.list_documents", case_id=case_id))

    return render_template("client/documents/upload.html", form=form)


@client_bp.route("/documents/<uuid:document_id>/download")
@login_required
@require_permission(PERMISSION_VIEW_CASE)
def download_document(document_id):
    if not DocumentService.is_document_owner(document_id, current_user):
        abort(403)

    document = DocumentService.download_document(document_id)
    AuditLogger.log_document_downloaded(current_user, document.id)
    try:
        return send_file(
            document.storage_path,
            as_attachment=True,
            download_name=document.original_filename,
            mimetype=document.mime_type,
        )
    except FileNotFoundError:
        abort(404)


@client_bp.route("/documents/<uuid:document_id>/delete", methods=["POST"])
@login_required
@require_permission(PERMISSION_UPLOAD_DOCUMENT)
def delete_document(document_id):
    if current_user.has_role("Client"):
        if not DocumentService.is_document_uploader(document_id, current_user):
            abort(403)

    document = DocumentService.delete_document(document_id)
    AuditLogger.log_document_deleted(current_user, document.id)
    flash("Document deleted successfully.", "success")
    return redirect(url_for("client.list_documents", case_id=document.case_id))
