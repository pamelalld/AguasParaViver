"""Documentos (PDF) de uma nascente, somente administrador (URLs sob /admin/nascentes/<nascente_id>/documentos)."""
import logging as log
import os
from uuid import uuid4

from flask import abort, Blueprint, flash, redirect, render_template, request, send_from_directory, url_for

from dao.documentoNascente.createDocumento import criarDocumento
from dao.documentoNascente.deleteDocumento import excluirDocumento
from dao.documentoNascente.readDocumento import buscarDocumentoPorId, buscarDocumentosNascente
from dao.nascente.readNascente import buscarNascentePorId
from models.documentoNascente import DocumentoNascente
from rotas.auxiliares import nascenteNaoEncontrada
from rotas.decoradores import admin_obrigatorio
from utils.arquivos import caminhoUpload, pastaUploads, removerArquivoUpload
from utils.comprimirPDF import comprimirPDF
from utils.validacao import pareceUmPDF

bp = Blueprint("documentos", __name__, url_prefix="/admin/nascentes/<int:nascente_id>/documentos")


def _buscarDocumentoDaNascente(nascente_id, documento_id):
    """Devolve o documento só se ele existir E pertencer à nascente da URL; senão None."""
    resultado = buscarDocumentoPorId(documento_id)

    if "erro" in resultado:
        return None

    documento = resultado["documento"]

    if documento.nascente_id != nascente_id:
        log.warning(f"Documento {documento_id} não pertence à nascente {nascente_id} da URL")
        return None

    return documento


#busca os documentos da nascente
@bp.route("", methods=["GET"])
@admin_obrigatorio
def listar(nascente_id):
    nascente = buscarNascentePorId(nascente_id)

    if nascente is None:
        return nascenteNaoEncontrada()

    resultado = buscarDocumentosNascente(nascente_id)

    if "erro" in resultado:
        log.error(f"Erro ao listar documentos da nascente {nascente_id}: {resultado['erro']}")
        abort(500)

    documentos = resultado["documentos"]

    return render_template("documentosNascente.html", nascente=nascente, documentos=documentos)


#rota que exibe o documento
@bp.route("/<int:documento_id>", methods=["GET"])
@admin_obrigatorio
def abrir(nascente_id, documento_id):
    documento = _buscarDocumentoDaNascente(nascente_id, documento_id)

    if documento is None:
        abort(404)

    caminho = caminhoUpload("documentos", documento.caminho)

    if caminho is None or not os.path.isfile(caminho):
        log.warning(f"Arquivo do documento {documento_id} não está no disco: {documento.caminho}")
        abort(404)

    return send_from_directory(pastaUploads("documentos"), documento.caminho, mimetype="application/pdf", as_attachment=False)


#Rota para excluir um documento da nascente
@bp.route("/<int:documento_id>/excluir", methods=["POST"])
@admin_obrigatorio
def excluir(nascente_id, documento_id):

    documento = _buscarDocumentoDaNascente(nascente_id, documento_id)

    if documento is None:
        flash("Documento não encontrado.", "error")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    nomeArquivo = documento.caminho   # guardado antes: depois da exclusão o objeto não pode mais ser lido

    resultado = excluirDocumento(documento_id)

    if "erro" in resultado:
        log.error(f"Erro ao excluir o documento {documento_id}: {resultado['erro']}")
        flash("Não foi possível excluir o documento.", "error")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    # se o PDF já não estava no disco, o registro some do mesmo jeito (antes ficava preso para sempre)
    removerArquivoUpload("documentos", nomeArquivo)

    flash("Documento excluído com sucesso!", "success")

    return redirect(url_for("documentos.listar", nascente_id=nascente_id))


#adicionar um documento a nascente
@bp.route("/adicionar", methods=["POST"])
@admin_obrigatorio
def adicionar(nascente_id):

    if buscarNascentePorId(nascente_id) is None:
        return nascenteNaoEncontrada()

    arquivo = request.files.get("documentos")

    if not arquivo or not arquivo.filename:
        flash("Selecione um arquivo PDF.", "error")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    nomeOriginal = os.path.basename(arquivo.filename.replace("\\", "/")).strip()

    if not nomeOriginal.lower().endswith(".pdf") or not pareceUmPDF(arquivo):
        flash("O arquivo precisa ser um PDF válido.", "error")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    # O nome no disco é sempre novo (aleatório): assim dois envios com o mesmo nome, ou um nome
    # igual ao de outro documento, nunca se sobrescrevem. O nome original só serve para exibir.
    identificador = uuid4().hex
    nomeFinal = f"{identificador}.pdf"

    diretorio = pastaUploads("documentos")

    os.makedirs(diretorio, exist_ok=True)

    caminhoEnvio = os.path.join(diretorio, f"{identificador}.envio")
    caminhoFinal = os.path.join(diretorio, nomeFinal)

    arquivo.save(caminhoEnvio)

    try:
        comprimirPDF(caminhoEnvio, caminhoFinal)

    except Exception:
        log.exception(f"Erro ao comprimir o PDF enviado para a nascente {nascente_id}")

        if os.path.isfile(caminhoFinal):
            os.remove(caminhoFinal)

        flash("Não foi possível processar o PDF. Verifique se o arquivo é válido.", "error")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    finally:
        if os.path.isfile(caminhoEnvio):
            os.remove(caminhoEnvio)

    documento = DocumentoNascente(nome=nomeOriginal[:200], caminho=nomeFinal, nascente_id=nascente_id)

    resultado = criarDocumento(documento)

    if "erro" in resultado:
        log.error(f"Erro ao registrar o documento da nascente {nascente_id}: {resultado['erro']}")

        if os.path.isfile(caminhoFinal):
            os.remove(caminhoFinal)

        flash("Não foi possível salvar o documento.", "error")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    flash("Documento adicionado com sucesso!", "success")

    return redirect(url_for("documentos.listar", nascente_id=nascente_id))
