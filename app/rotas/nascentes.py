"""Cadastro de nascentes por usuários logados (URLs sob /nascentes)."""
import logging as log

from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao.nascente.createNascente import inserirNascente
from models.nascente import Nascente
from utils.comprimirImagem import salvarImagemWebp
from rotas.decoradores import login_obrigatorio

bp = Blueprint("nascentes", __name__, url_prefix="/nascentes")


@bp.route("/nova", methods=["GET", "POST"])
@login_obrigatorio
def nova():

    if request.method == "POST":

        endereco = request.form["endereco"]
        latitude = request.form["latitude"]
        longitude = request.form["longitude"]
        imagem = request.files["imagem"]
        descricao = request.form["descricao"]
        status = "PENDENTE"

        nomeImagem = salvarImagemWebp(imagem)

        nascente = Nascente(endereco,latitude,longitude,nomeImagem,descricao,status)

        log.info(f"{inserirNascente(nascente)}")
        flash("Nascente cadastrada com sucesso!", "success")

        return redirect(url_for("publico.inicio"))


    return render_template("cadastrarNascente.html")
