"""Ponto de entrada da aplicação. O gunicorn carrega `app:app` (ver Dockerfile).

As rotas ficam na pasta `rotas/`, uma por assunto (blueprints)."""
from dotenv import load_dotenv
from flask import Flask, session
from werkzeug.middleware.proxy_fix import ProxyFix

from config import carregarConfig
from extensions import db, mail
from seed import criarUsuariosPadrao
from utils.csrf import tokenCsrf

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
        "csrf_token": tokenCsrf,   # nos templates: {{ csrf_token() }} (veja utils/csrf.py)
    }


def criarApp():
    load_dotenv()

    app = Flask(__name__)
    app.config.update(carregarConfig())   # lê o .env (veja config.py)

    # Atrás de um proxy/HTTPS (ex.: nginx) é preciso confiar nos cabeçalhos X-Forwarded-* (TRUST_PROXY=1).
    proxies = app.config["PROXY_CONFIAVEIS"]
    if proxies:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxies, x_proto=proxies, x_host=proxies)

    db.init_app(app)
    mail.init_app(app)

    app.context_processor(injetar_dados_usuario)
    registrarRotas(app)

    with app.app_context():
        db.create_all()
        if app.config["CRIAR_USUARIOS_PADRAO"]:
            criarUsuariosPadrao()

    return app


app = criarApp()
