"""Registra todos os blueprints (grupos de rotas) na aplicação."""
from rotas.publico import bp as publico
from rotas.autenticacao import bp as autenticacao
from rotas.nascentes import bp as nascentes
from rotas.admin import bp as admin
from rotas.documentos import bp as documentos
from rotas.administradores import bp as administradores


def registrarRotas(app):
    for bp in (publico, autenticacao, nascentes, admin, documentos, administradores):
        app.register_blueprint(bp)
