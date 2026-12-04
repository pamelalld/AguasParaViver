"""Cadastro de nascentes por usuários logados (URLs sob /nascentes)."""
import logging as log

from flask import Blueprint, flash, redirect, render_template, request, url_for

from dao.nascente.createNascente import inserirNascente
from models.nascente import Nascente
from rotas.decoradores import login_obrigatorio
from utils.arquivos import removerArquivoUpload
from utils.comprimirImagem import ImagemInvalida, salvarImagemWebp
from utils.validacao import lerCoordenadas

bp = Blueprint("nascentes", __name__, url_prefix="/nascentes")

LIMITE_ENDERECO = 255   # tamanho da coluna "endereco" no banco


@bp.route("/nova", methods=["GET", "POST"])
@login_obrigatorio
def nova():

    if request.method == "POST":

        latitude = request.form.get("latitude")
        longitude = request.form.get("longitude")
        endereco = request.form.get("endereco", "").strip()
        descricao = request.form.get("descricao", "").strip()
        imagem = request.files.get("imagem")
        status = "PENDENTE"

        # Sem um ponto válido não há o que cadastrar: o usuário precisa marcá-lo no mapa.
        try:
            latitudeNumero, longitudeNumero = lerCoordenadas(latitude, longitude)
        except ValueError:
            flash("Não foi possível identificar o local. Marque o ponto da nascente no mapa e tente de novo.", "error")
            return redirect(url_for("publico.mapa"))

        # Nos demais erros volta ao formulário mantendo o ponto já marcado.
        voltar = redirect(url_for("nascentes.nova", latitude=latitude, longitude=longitude))

        if not endereco:
            flash("Informe o endereço da nascente.", "error")
            return voltar

        endereco = endereco[:LIMITE_ENDERECO]   # endereços longos do Nominatim estouravam a coluna do banco

        try:
            nomeImagem = salvarImagemWebp(imagem)
        except ImagemInvalida as erro:
            flash(str(erro), "error")
            return voltar

        nascente = Nascente(endereco, latitudeNumero, longitudeNumero, nomeImagem, descricao, status)

        resultado = inserirNascente(nascente)

        if "erro" in resultado:
            log.error(f"Erro ao cadastrar nascente: {resultado['erro']}")

            removerArquivoUpload("imagens", nomeImagem)   # sem o registro no banco a foto ficaria órfã

            flash("Não foi possível cadastrar a nascente. Tente novamente.", "error")
            return voltar

        log.info(f"Nascente {resultado['id']} cadastrada (pendente)")
        flash("Nascente cadastrada com sucesso!", "success")

        return redirect(url_for("publico.inicio"))


    return render_template("cadastrarNascente.html")
