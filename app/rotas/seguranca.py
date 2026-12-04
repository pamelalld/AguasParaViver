"""Proteção CSRF para o site inteiro: todo envio (POST) precisa trazer o código do formulário.

O código é gerado por utils/csrf.py e entra nos templates por {% include "_csrf.html" %}.
"""
from flask import flash, redirect, request

from rotas.auxiliares import paginaAnterior
from utils.csrf import csrfValido

METODOS_QUE_ALTERAM = ("POST", "PUT", "PATCH", "DELETE")


def registrarSeguranca(app):

    @app.before_request
    def conferirCsrf():
        if request.method in METODOS_QUE_ALTERAM and not csrfValido():
            app.logger.warning(f"POST recusado por CSRF: {request.path} ({request.remote_addr})")
            flash("A página expirou. Tente novamente.", "error")
            return redirect(paginaAnterior())
