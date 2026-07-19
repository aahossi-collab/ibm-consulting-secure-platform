from app.extensions import db
from .base import BaseModel


class Client(BaseModel):
    __tablename__ = "clients"

    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(60), nullable=True)
    address = db.Column(db.Text, nullable=True)
    user_id = db.Column(
        db.ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    user = db.relationship(
        "User",
        backref=db.backref("client_profile", uselist=False),
    )

    cases = db.relationship(
        "Case",
        back_populates="client",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    contact_messages = db.relationship(
        "ContactMessage",
        back_populates="client",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
