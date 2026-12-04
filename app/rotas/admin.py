"""Área do administrador: painel, detalhes, edição, validação, exclusão e histórico de nascentes (URLs sob /admin/nascentes)."""
import logging as log

from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao.nascente.deleteNascente import excluirNascente
from dao.nascente.readNascente import buscarNascentePorId, listarNascentesPendentes, listarNascentesValidas
from dao.nascente.updateNascente import atualizarNascente
from dao.visitaNascente.createVisita import criarVisita
from dao.visitaNascente.readVisita import listarVisitasNascente
from models.visitaNascente import VisitaNascente
from rotas.auxiliares import nascenteNaoEncontrada
from rotas.decoradores import admin_obrigatorio
from utils.arquivos import removerArquivoUpload
from utils.comprimirImagem import ImagemInvalida, salvarImagemWebp
from utils.validacao import lerCoordenadas

bp = Blueprint("admin", __name__, url_prefix="/admin/nascentes")


# Consulta

@bp.route("")
@admin_obrigatorio
def painel():

    nascentesPendentes = listarNascentesPendentes()
    nascentesAprovadas = listarNascentesValidas()

    return render_template("dashboardNascentes.html", nascentesPendentes=nascentesPendentes, nascentesAprovadas=nascentesAprovadas)


@bp.route("/<int:nascente_id>")
@admin_obrigatorio
def detalhes(nascente_id):

    nascente = buscarNascentePorId(nascente_id)

    if nascente is None:
        return nascenteNaoEncontrada()

    return render_template("detalhesNascente.html", nascente=nascente)


@bp.route("/<int:nascente_id>/historico")
@admin_obrigatorio
def historico(nascente_id):

    nascente = buscarNascentePorId(nascente_id)

    if nascente is None:
        return nascenteNaoEncontrada()

    visitas = listarVisitasNascente(nascente_id)

    return render_template("historicoVisitas.html", nascente=nascente, visitas=visitas)


# Alteração: cada ação tem a sua rota (antes uma só rota decidia por um campo escondido "acao")

def _salvarAlteracoes(nascente, status):
    """Aplica o que veio do formulário (descrição, endereço, coordenadas, imagem) com o status dado
    e registra a visita no histórico.

    Devolve True se a nascente foi salva. Em caso de falha devolve False e já deixou o aviso de erro.
    """
    descricao = request.form.get("descricao", nascente.descricao)
    endereco = request.form.get("endereco", nascente.endereco).strip()

    try:
        latitude, longitude = lerCoordenadas(
            request.form.get("latitude", nascente.latitude),
            request.form.get("longitude", nascente.longitude)
        )
    except ValueError:
        flash("Latitude e longitude inválidas.", "error")
        return False

    nomeImagem = None
    imagem = request.files.get("imagem")

    if imagem and imagem.filename:
        try:
            nomeImagem = salvarImagemWebp(imagem)
        except ImagemInvalida as erro:
            flash(str(erro), "error")
            return False

    resultado = atualizarNascente(
        nascente.id,
        nomeImagem,
        descricao,
        status,
        endereco,
        latitude,
        longitude
    )

    if "erro" in resultado:
        log.error(f"Erro ao atualizar a nascente {nascente.id}: {resultado['erro']}")

        # a foto nova já tinha sido gravada no disco; sem o registro no banco ela ficaria órfã
        if nomeImagem:
            removerArquivoUpload("imagens", nomeImagem)

        flash("Erro ao atualizar nascente.", "error")
        return False

    visita = VisitaNascente(idNascente=nascente.id, imagem=nomeImagem or nascente.imagem, descricao=descricao)
    resultadoVisita = criarVisita(visita)

    if "erro" in resultadoVisita:
        log.error(f"Nascente {nascente.id} salva, mas a visita não foi registrada: {resultadoVisita['erro']}")
        flash("Nascente salva, mas não foi possível registrar a visita no histórico.", "error")

    return True


@bp.route("/<int:nascente_id>/editar", methods=["GET", "POST"])
@admin_obrigatorio
def editar(nascente_id):

    nascente = buscarNascentePorId(nascente_id)

    if nascente is None:
        return nascenteNaoEncontrada()

    if request.method == "POST":

        if not _salvarAlteracoes(nascente, nascente.status):
            return redirect(url_for("admin.editar", nascente_id=nascente_id))

        flash("Alterações salvas e visita registrada no histórico.", "success")
        return redirect(url_for("admin.detalhes", nascente_id=nascente_id))

    return render_template("editarNascente.html", nascente=nascente)


@bp.route("/<int:nascente_id>/validar", methods=["POST"])
@admin_obrigatorio
def validar(nascente_id):

    nascente = buscarNascentePorId(nascente_id)

    if nascente is None:
        return nascenteNaoEncontrada()

    if not _salvarAlteracoes(nascente, "APROVADA"):
        return redirect(url_for("admin.editar", nascente_id=nascente_id))

    flash("Nascente validada com sucesso!", "success")
    return redirect(url_for("admin.painel"))


@bp.route("/<int:nascente_id>/excluir", methods=["POST"])
@admin_obrigatorio
def excluir(nascente_id):

    nascente = buscarNascentePorId(nascente_id)

    if nascente is None:
        return nascenteNaoEncontrada()

    resultado = excluirNascente(nascente)

    if "erro" in resultado:
        flash("Não foi possível excluir a nascente.", "error")
        return redirect(url_for("admin.editar", nascente_id=nascente_id))

    # o banco já confirmou: agora limpa do disco as fotos e os PDFs que ficaram sem dono
    for nomeImagem in resultado["imagens"]:
        removerArquivoUpload("imagens", nomeImagem)

    for nomeDocumento in resultado["documentos"]:
        removerArquivoUpload("documentos", nomeDocumento)

    log.info(f"Nascente {nascente_id} excluída ({len(resultado['imagens'])} imagem(ns) e {len(resultado['documentos'])} documento(s) apagados do disco)")
    flash("Nascente excluída com sucesso!", "success")
    return redirect(url_for("admin.painel"))
