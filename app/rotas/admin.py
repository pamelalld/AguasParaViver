"""Área do administrador: painel, detalhes, edição e histórico de nascentes (URLs sob /admin/nascentes)."""
import logging as log

from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao.nascente.readNascente import buscarNascentePorId, listarNascentesPendentes, listarNascentesValidas
from dao.nascente.updateNascente import atualizarNascente
from dao.visitaNascente.createVisita import criarVisita
from dao.visitaNascente.readVisita import listarVisitasNascente
from extensions import db
from models.nascente import Nascente
from models.visitaNascente import VisitaNascente
from utils.comprimirImagem import salvarImagemWebp
from rotas.decoradores import admin_obrigatorio

bp = Blueprint("admin", __name__, url_prefix="/admin/nascentes")


#Rotas de Visualização e edição de nascentes

@bp.route("")
@admin_obrigatorio
def painel():

    nascentesPendentes = listarNascentesPendentes()
    nascentesAprovadas = listarNascentesValidas()

    return render_template("dashboardNascentes.html", nascentesPendentes=nascentesPendentes, nascentesAprovadas=nascentesAprovadas)


#Rota de redirecionamento edita ou historico nascente

@bp.route("/<int:nascente_id>")
@admin_obrigatorio
def detalhes(nascente_id):

    nascente = buscarNascentePorId(nascente_id)

    return render_template("detalhesNascente.html",nascente=nascente)


@bp.route("/<int:nascente_id>/editar", methods=["GET", "POST"])
@admin_obrigatorio
def editar(nascente_id):

    nascente = Nascente.query.get(nascente_id)

    if not nascente:
        flash("Nascente não encontrada.", "error")
        return redirect(url_for("admin.painel"))

    if request.method == "POST":

        descricao = request.form["descricao"]
        acao = request.form["acao"]

        endereco = request.form.get("endereco", nascente.endereco).strip()

        try:
            latitude = float(request.form.get("latitude", nascente.latitude))
            longitude = float(request.form.get("longitude", nascente.longitude))
        except (TypeError, ValueError):
            flash("Latitude e longitude inválidas.", "error")
            return redirect(url_for("admin.editar", nascente_id=nascente_id))

        imagem = request.files.get("imagem")

        nomeImagem = None

        if imagem and imagem.filename:

            nomeImagem = salvarImagemWebp(imagem)


        if acao == "invalidar":
            db.session.delete(nascente)
            db.session.commit()

            flash("Nascente excluída com sucesso!", "success")
            return redirect(url_for("admin.painel"))

        elif acao == "validar":
            status = "APROVADA"

        else:
            status = nascente.status

        resultado = atualizarNascente(
            nascente_id,
            nomeImagem,
            descricao,
            status,
            endereco,
            latitude,
            longitude
        )


        if "erro" in resultado:
            flash("Erro ao atualizar nascente.", "error")

            return redirect(url_for("admin.editar", nascente_id=nascente_id))


        visita = VisitaNascente(idNascente=nascente_id,imagem=nomeImagem if nomeImagem else nascente.imagem,descricao=descricao)

        log.info(criarVisita(visita))
        flash("Visita registrada com sucesso", "success")

        return redirect(url_for("admin.painel"))


    return render_template("editarNascente.html", nascente=nascente)


#Rota de visualização do historico de uma anscente

@bp.route("/<int:nascente_id>/historico")
@admin_obrigatorio
def historico(nascente_id):

    visitas = listarVisitasNascente(nascente_id)

    nascente = buscarNascentePorId(nascente_id)

    return render_template("historicoVisitas.html",nascente=nascente,visitas=visitas)
