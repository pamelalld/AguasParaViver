from extensions import db
from models.usuario import Usuario


def buscarUsuarioPorId(usuario_id):
    """Devolve o usuário ou None se não existir."""
    return db.session.get(Usuario, usuario_id)


def buscarUsuarioPorEmail(email):
    """Devolve o usuário com esse e-mail (já em minúsculas) ou None."""
    return Usuario.query.filter_by(email=email).first()


def listarAdministradores():
    """Todos os administradores, em ordem alfabética de nome."""
    return Usuario.query.filter_by(tipoUsuario="ADMINISTRADOR").order_by(Usuario.nomeUsuario).all()


def contarAdministradores():
    return Usuario.query.filter_by(tipoUsuario="ADMINISTRADOR").count()
