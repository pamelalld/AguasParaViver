"""Documentos (PDF) de uma nascente, somente administrador (URLs sob /admin/nascentes/<nascente_id>/documentos)."""
import os

from flask import abort, Blueprint, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import safe_join, secure_filename

from dao.documentoNascente.createDocumento import criarDocumento
from dao.documentoNascente.deleteDocumento import excluirDocumento
from dao.documentoNascente.readDocumento import buscarDocumentoPorId, buscarDocumentosNascente
from extensions import db
from models.documentoNascente import DocumentoNascente
from models.nascente import Nascente
from utils.comprimirPDF import comprimirPDF
from rotas.decoradores import admin_obrigatorio

bp = Blueprint("documentos", __name__, url_prefix="/admin/nascentes/<int:nascente_id>/documentos")


#busca os documentos da nascente
@bp.route("", methods=["GET"])
@admin_obrigatorio
def listar(nascente_id):
    nascente = db.session.get(Nascente, nascente_id)

    if nascente is None:
        abort(404)

    resultado = buscarDocumentosNascente(nascente_id)

    if "erro" in resultado:
        abort(500)

    documentos = resultado["documentos"]

    return render_template("documentosNascente.html",nascente=nascente,documentos=documentos)


#rota que exibe o documento
@bp.route("/<int:documento_id>", methods=["GET"])
@admin_obrigatorio
def abrir(nascente_id, documento_id):
    resultado = buscarDocumentoPorId(documento_id)

    if "erro" in resultado:
        abort(404)

    documento = resultado["documento"]

    diretorio = os.path.join(current_app.static_folder, "uploads", "documentos")

    caminho = safe_join(diretorio, documento.caminho)

    if caminho is None or not os.path.isfile(caminho):
        abort(404)

    return send_from_directory(diretorio, documento.caminho, mimetype="application/pdf", as_attachment=False)


#Rota para excluir um documento da nascente
@bp.route("/<int:documento_id>/excluir", methods=["POST"])
@admin_obrigatorio
def excluir(nascente_id,documento_id):

    resultado = buscarDocumentoPorId(documento_id)

    if "erro" in resultado:
        abort(404)

    documento = resultado["documento"]

    nascente_id = documento.nascente_id

    diretorio = os.path.join(current_app.static_folder, "uploads", "documentos")

    caminho = safe_join(diretorio, documento.caminho)

    if caminho is None or not os.path.isfile(caminho):
        flash("O arquivo PDF não foi encontrado no sistema.")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    resultado_exclusao = excluirDocumento(documento_id)

    if "erro" in resultado_exclusao:
        flash("Não foi possível excluir o documento.")
        return redirect(url_for("documentos.listar", nascente_id=nascente_id))

    os.remove(caminho)

    flash("Documento excluído com sucesso!")

    return redirect(url_for("documentos.listar", nascente_id=nascente_id))


#adicionar um documento a nascente
@bp.route("/adicionar", methods=["POST"])
@admin_obrigatorio
def adicionar(nascente_id):
    arquivo = request.files["documentos"]

    nome = secure_filename(arquivo.filename)

    diretorio = os.path.join(current_app.static_folder, "uploads", "documentos")

    os.makedirs(diretorio, exist_ok=True)

    caminhoOriginal = os.path.join(diretorio, nome)

    nomeFinal = f"{os.path.splitext(nome)[0]}_c.pdf"
    caminhoFinal = os.path.join(diretorio, nomeFinal)

    arquivo.save(caminhoOriginal)

    try:
        comprimirPDF(caminhoOriginal, caminhoFinal)
        os.remove(caminhoOriginal)

    except Exception:
        if os.path.isfile(caminhoOriginal):
            os.remove(caminhoOriginal)

        abort(500)

    documento = DocumentoNascente(nome=nomeFinal,caminho=nomeFinal,nascente_id=nascente_id)

    resultado = criarDocumento(documento)

    if "erro" in resultado:
        if os.path.isfile(caminhoFinal):
            os.remove(caminhoFinal)
        abort(500)

    return redirect(url_for("documentos.listar", nascente_id=nascente_id))
