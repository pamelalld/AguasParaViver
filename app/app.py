"""Ponto de entrada da aplicação. O gunicorn carrega `app:app` (ver Dockerfile).

As rotas ficam na pasta `rotas/`, uma por assunto (blueprints)."""
import os

from dotenv import load_dotenv
from flask import Flask, session

from extensions import db, mail
from seed import criarUsuariosPadrao

# Os models precisam ser importados antes do create_all() para as tabelas serem criadas.
import models.nascente  # noqa: F401
import models.usuario  # noqa: F401
import models.visitaNascente  # noqa: F401
import models.documentoNascente  # noqa: F401

from rotas import registrarRotas


def injetar_dados_usuario():
    return {
        "usuario_logado": session.get("usuario"),
        "tipo_usuario": session.get("tipoUsuario"),
        "is_admin": session.get("tipoUsuario") == "ADMINISTRADOR",
    }


def criarApp():
    load_dotenv()

    app = Flask(__name__)

    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),

        MAIL_SERVER=os.environ.get("MAIL_SERVER", "smtp.gmail.com"),
        MAIL_PORT=int(os.environ.get("MAIL_PORT", "587")),
        MAIL_USE_TLS=os.environ.get("MAIL_USE_TLS", "true").lower() in ("1", "true", "yes", "on"),
        MAIL_USE_SSL=os.environ.get("MAIL_USE_SSL", "false").lower() in ("1", "true", "yes", "on"),
        MAIL_USERNAME=os.environ.get("MAIL_USERNAME"),
        MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD"),
        MAIL_DEFAULT_SENDER=os.environ.get("MAIL_DEFAULT_SENDER") or os.environ.get("MAIL_USERNAME"),

        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_SAMESITE="Lax",

        PERMANENT_SESSION_LIFETIME=1800
    )

    app.config['SQLALCHEMY_DATABASE_URI'] = (
        f"mysql+pymysql://{os.environ['MYSQL_USER']}:{os.environ['MYSQL_PASSWORD']}"
        f"@{os.environ.get('MYSQL_HOST', 'db')}:3306/{os.environ['MYSQL_DATABASE']}?charset=utf8mb4"
    )
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    mail.init_app(app)

    app.context_processor(injetar_dados_usuario)
    registrarRotas(app)

    with app.app_context():
        db.create_all()
        criarUsuariosPadrao()

    return app


app = criarApp()
