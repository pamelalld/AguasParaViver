import logging

from extensions import db

log = logging.getLogger(__name__)


def excluirNascente(nascente):
    """Exclui a nascente e, em cascata, as visitas e os registros de documentos dela.

    Os arquivos (fotos e PDFs) NÃO são apagados aqui: o banco não mexe no disco. Por isso a
    função devolve os nomes que ficaram sem uso, para a rota apagá-los DEPOIS de o banco
    confirmar a exclusão:
        {"mensagem": ..., "imagens": [...], "documentos": [...]}
    """
    try:
        imagens = {nascente.imagem}
        imagens.update(visita.imagem for visita in nascente.visitas)
        documentos = [documento.caminho for documento in nascente.documentos]

        db.session.delete(nascente)
        db.session.commit()

        return {
            "mensagem": "Nascente excluída com sucesso.",
            "imagens": sorted(nome for nome in imagens if nome),
            "documentos": documentos,
        }

    except Exception as e:
        db.session.rollback()
        log.exception("Erro ao excluir nascente")
        return {"erro": str(e)}
