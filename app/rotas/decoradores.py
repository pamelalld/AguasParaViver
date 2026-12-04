"""Decoradores que protegem as rotas (exigem login ou perfil de administrador)."""
from functools import wraps

from flask import flash, g, redirect, session, url_for

from extensions import db
from models.usuario import Usuario


def login_obrigatorio(rota):
    @wraps(rota)
    def decorada(*args, **kwargs):
        if not session.get("usuario"):
            flash("Faça login para acessar esta página.", "error")
            return redirect(url_for("autenticacao.login"))

        return rota(*args, **kwargs)

    return decorada


def admin_obrigatorio(rota):
    @wraps(rota)
    def decorada(*args, **kwargs):
        if not session.get("usuario"):
            flash("Faça login para acessar esta página.", "error")
            return redirect(url_for("autenticacao.login"))

        if session.get("tipoUsuario") != "ADMINISTRADOR":
            flash("Acesso restrito a administradores.", "error")
            return redirect(url_for("publico.mapa"))

        # A sessão sozinha não basta: confere no banco se a conta ainda existe e ainda é de
        # administrador. Assim, quem foi excluído (ou rebaixado) perde o acesso na hora, e não só
        # quando o navegador fechar. Sessões antigas, sem "usuarioId", pedem um novo login.
        usuarioId = session.get("usuarioId")
        usuario = db.session.get(Usuario, usuarioId) if usuarioId else None

        if usuario is None or usuario.tipoUsuario != "ADMINISTRADOR":
            session.clear()
            flash("Sua sessão expirou. Faça login novamente.", "error")
            return redirect(url_for("autenticacao.login"))

        g.usuarioAtual = usuario   # as rotas de administrador podem usar o usuário já carregado

        return rota(*args, **kwargs)

    return decorada
