import os
from PIL import Image
from uuid import uuid4
from flask import current_app
import logging


def salvarImagemWebp(imagem):

    log = logging.getLogger(__name__)

    if not imagem or not imagem.filename:
        raise ValueError("Nenhuma imagem foi enviada.")

    nomeImagem = f"{uuid4().hex}.webp"

    diretorio = os.path.join(
        current_app.static_folder,
        "uploads",
        "imagens"
    )

    os.makedirs(diretorio, exist_ok=True)

    caminhoImagem = os.path.join(diretorio, nomeImagem)

    log.info(f"Diretório: {diretorio}")
    log.info(f"Caminho da imagem: {caminhoImagem}")

    with Image.open(imagem) as img:

        img = img.convert("RGB")

        img.save(
            caminhoImagem,
            format="WEBP",
            quality=75,
            method=6
        )

    log.info(f"Imagem salva: {os.path.isfile(caminhoImagem)}")

    return nomeImagem