"""Funções de apoio compartilhadas pelas rotas."""
from flask import flash, redirect, request, url_for


def nascenteNaoEncontrada():
    """Resposta padrão quando o id da URL não existe: aviso + volta ao painel do administrador."""
    flash("Nascente não encontrada.", "error")
    return redirect(url_for("admin.painel"))


def paginaAnterior(padrao="publico.inicio"):
    """Endereço da página de onde o usuário veio (só se for deste mesmo site); senão, a página padrão."""
    origem = request.referrer

    if origem and origem.startswith(request.host_url):
        return origem

    return url_for(padrao)
