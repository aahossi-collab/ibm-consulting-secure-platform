import os

from flask.cli import FlaskGroup

from app import create_app
from app.extensions import db, migrate


def create_app_wrapper():
    return create_app(os.getenv("FLASK_ENV", "development"))

cli = FlaskGroup(create_app=create_app_wrapper)

if __name__ == "__main__":
    cli()
