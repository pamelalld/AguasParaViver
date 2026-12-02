import os
import logging
from uuid import uuid4

from flask import current_app
from PIL import Image, ImageOps

LADO_MAXIMO = 1600


def salvarImagemWebp(imagem):

    log = logging.getLogger(__name__)

    if not imagem or not imagem.filename:
        raise ValueError("Nenhuma imagem foi enviada.")

    nomeImagem = f"{uuid4().hex}.webp"

    diretorio = os.path.join(current_app.static_folder, "uploads", "imagens")
    os.makedirs(diretorio, exist_ok=True)

    caminhoImagem = os.path.join(diretorio, nomeImagem)

    with Image.open(imagem) as img:

        img.draft("RGB", (LADO_MAXIMO, LADO_MAXIMO)) 
        img = ImageOps.exif_transpose(img)             
        img = img.convert("RGB")
        img.thumbnail((LADO_MAXIMO, LADO_MAXIMO))    

        img.save(caminhoImagem, format="WEBP", quality=75, method=4)

    log.info(f"Imagem salva: {caminhoImagem}")

    return nomeImagem