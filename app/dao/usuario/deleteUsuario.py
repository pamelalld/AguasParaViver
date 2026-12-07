import logging

from extensions import db

log = logging.getLogger(__name__)


def excluirUsuario(usuario):
    """Exclui o usuário. Devolve {"mensagem": ...} ou {"erro": ...}."""
    try:
        db.session.delete(usuario)
        db.session.commit()
        return {"mensagem": "Usuário excluído com sucesso."}

    except Exception as e:
        db.session.rollback()
        log.exception("Erro ao excluir usuário")
        return {"erro": str(e)}
