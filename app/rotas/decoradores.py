"""Decoradores que protegem as rotas (exigem login ou perfil de administrador)."""
from functools import wraps

from flask import flash, redirect, session, url_for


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

        return rota(*args, **kwargs)

    return decorada
