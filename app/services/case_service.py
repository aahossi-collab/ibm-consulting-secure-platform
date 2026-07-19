from datetime import datetime
from app.extensions import db
from app.models import Case, Client


class CaseService:
    # Mapping des types de dossiers vers les préfixes
    # À étendre lorsque les types de dossiers seront implémentés
    CASE_TYPE_PREFIXES = {
        "JUR": "JUR",  # Juridique
        "FISC": "FISC",  # Fiscal
        "SOC": "SOC",  # Social
        "COM": "COM",  # Commercial
        "default": "IBM",
    }

    @staticmethod
    def _generate_case_reference(case_type=None):
        """
        Génère une référence unique pour un dossier.
        Format: PRÉFIXE-ANNÉE-NUMÉRO
        Exemple: IBM-2026-0001
        """
        prefix = CaseService.CASE_TYPE_PREFIXES.get(case_type, "IBM")
        year = datetime.utcnow().year

        # Compter les dossiers existants de cette année avec ce préfixe
        count = (
            Case.query.filter(Case.reference.like(f"{prefix}-{year}-%"))
            .count()
        )
        
        # Incrémenter le compteur pour obtenir le numéro suivant
        counter = count + 1
        reference = f"{prefix}-{year}-{counter:04d}"
        
        return reference

    @staticmethod
    def list_cases():
        return Case.query.order_by(Case.created_at.desc()).all()

    @staticmethod
    def list_cases_for_user(user):
        if user is None:
            return []
        if not user.has_role("Client"):
            return Case.query.order_by(Case.created_at.desc()).all()

        return (
            Case.query.join(Case.client)
            .filter(Client.user_id == user.id)
            .order_by(Case.created_at.desc())
            .all()
        )

    @staticmethod
    def search_cases(query, user=None):
        search_term = f"%{query}%"
        query_base = Case.query.filter(
            db.or_(
                Case.title.ilike(search_term),
                Case.description.ilike(search_term),
                Case.reference.ilike(search_term),
            )
        )

        if user is not None and user.has_role("Client"):
            query_base = query_base.join(Case.client).filter(Client.user_id == user.id)

        return query_base.order_by(Case.created_at.desc()).all()

    @staticmethod
    def is_case_owner(case_id, user):
        if user is None or not user.has_role("Client"):
            return True

        case_id = str(case_id)
        return (
            Case.query.join(Case.client)
            .filter(Case.id == case_id, Client.user_id == user.id)
            .first()
            is not None
        )

    @staticmethod
    def create_case(title, description, client_id, case_type=None):
        reference = CaseService._generate_case_reference(case_type)
        case = Case(
            reference=reference,
            title=title,
            description=description,
            client_id=client_id,
            status="open",
        )
        db.session.add(case)
        db.session.commit()
        return case

    @staticmethod
    def update_case(case_id, title=None, description=None, status=None):
        case = Case.query.get_or_404(str(case_id))
        if title is not None:
            case.title = title
        if description is not None:
            case.description = description
        if status is not None:
            case.status = status
        db.session.commit()
        return case

    @staticmethod
    def close_case(case_id):
        case = Case.query.get_or_404(str(case_id))
        case.status = "closed"
        db.session.commit()
        return case
