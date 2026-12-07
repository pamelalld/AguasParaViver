"""Respostas amigáveis para erros comuns (ex.: arquivo grande demais)."""
from flask import flash, redirect

from rotas.auxiliares import paginaAnterior


def registrarErros(app):

    @app.errorhandler(413)
    def envioGrandeDemais(erro):
        limite = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        flash(f"O envio é grande demais. O limite é de {limite} MB.", "error")
        return redirect(paginaAnterior())
