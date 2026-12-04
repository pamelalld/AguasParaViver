"""Páginas públicas: início e mapa de nascentes."""
import json
import logging as log

from flask import Blueprint, render_template

from dao.nascente.readNascente import listarNascentes

bp = Blueprint("publico", __name__)


#rotas de Visualização e cadastro de mapas

@bp.route("/")
def inicio():
    listaNascentesValidas = []
    listaNascentesValidas = listarNascentes()

    log.info(f"{listaNascentesValidas}")

    return render_template(
        "publico/inicio.html",
        nascentes=listaNascentesValidas
    )


@bp.route("/mapa")
def mapa():

    nascentes = listarNascentes()

    nascentesMapa = [
        {
            "id": nascente.id,
            "endereco": nascente.endereco,
            "latitude": nascente.latitude,
            "longitude": nascente.longitude,
            "descricao": nascente.descricao,
            "imagem": nascente.imagem,
            "status": nascente.status,
        }
        for nascente in nascentes
    ]

    nascentesJSON = json.dumps(nascentesMapa).replace("<", "\\u003c")

    return render_template("publico/mapa.html", nascentesJSON=nascentesJSON)
