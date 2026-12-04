"""Proteção CSRF simples (sem biblioteca extra), para os formulários de ações sensíveis.

CSRF é quando outro site faz o navegador de um administrador logado enviar um POST para este
site sem que ele perceba. A defesa: cada formulário leva um código secreto (guardado na sessão)
e o servidor só aceita o POST se o código vier junto.

Uso:
  - no template, dentro do <form method="POST">:  {% include "_csrf.html" %}  (que contém o campo csrf_token)
  - a conferência é feita para o site inteiro em rotas/seguranca.py, usando csrfValido()
"""
import hmac
import secrets

from flask import request, session

CHAVE_SESSAO = "csrfToken"
CAMPO_FORMULARIO = "csrf_token"


def tokenCsrf():
    """Devolve o código da sessão atual, criando um na primeira vez."""
    token = session.get(CHAVE_SESSAO)

    if not token:
        token = secrets.token_urlsafe(32)
        session[CHAVE_SESSAO] = token

    return token


def csrfValido():
    """True se o código enviado no formulário é o mesmo da sessão."""
    esperado = session.get(CHAVE_SESSAO)
    enviado = request.form.get(CAMPO_FORMULARIO, "")

    if not esperado or not enviado:
        return False

    return hmac.compare_digest(esperado, enviado)
