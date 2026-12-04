from extensions import db
from models.nascente import Nascente

# As funções de leitura NÃO capturam exceções: se o banco falhar, o erro sobe, o Flask
# registra o traceback no log e responde 500. Antes elas devolviam {"erro": ...}, e as
# páginas quebravam mais adiante com uma mensagem confusa.


def listarNascentes():
    return Nascente.query.all()


def listarNascentesValidas():
    return Nascente.query.filter_by(status="APROVADA").all()


def listarNascentesPendentes():
    return Nascente.query.filter_by(status="PENDENTE").all()


def buscarNascentePorId(id):
    """Devolve a Nascente ou None se o id não existir (única forma de buscar por id nas rotas)."""
    return db.session.get(Nascente, id)
