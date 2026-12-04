import os
import logging
from uuid import uuid4

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

LADO_MAXIMO = 1600
FORMATOS_ACEITOS = {"JPEG", "MPO", "PNG", "WEBP"}   # MPO: variação de JPEG gerada por alguns celulares


class ImagemInvalida(ValueError):
    """O arquivo enviado não é uma imagem aceita. A mensagem já serve para mostrar ao usuário."""


def salvarImagemWebp(imagem):

    log = logging.getLogger(__name__)

    if not imagem or not imagem.filename:
        raise ImagemInvalida("Selecione uma imagem.")

    # 1) Ler e preparar a imagem. Qualquer problema aqui é culpa do arquivo enviado.
    try:
        with Image.open(imagem) as original:

            if original.format not in FORMATOS_ACEITOS:
                raise ImagemInvalida("Formato de imagem não aceito. Envie um arquivo JPG, PNG ou WebP.")

            original.draft("RGB", (LADO_MAXIMO, LADO_MAXIMO))
            pronta = ImageOps.exif_transpose(original)
            pronta = pronta.convert("RGB")
            pronta.thumbnail((LADO_MAXIMO, LADO_MAXIMO))

    except ImagemInvalida:
        raise

    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError, SyntaxError):
        log.warning(f"Imagem recusada: {imagem.filename!r}", exc_info=True)

        if imagem.filename.lower().endswith((".heic", ".heif")):
            raise ImagemInvalida(
                "Fotos em formato HEIC não são aceitas. Envie em JPG ou PNG "
                "(no iPhone: Ajustes > Câmera > Formatos > Mais Compatível)."
            )

        raise ImagemInvalida("Não foi possível ler a imagem. Envie um arquivo JPG, PNG ou WebP válido.")

    # 2) Gravar. Um erro aqui (disco cheio, permissão) NÃO é culpa do usuário: sobe como erro 500 e vai para o log.
    nomeImagem = f"{uuid4().hex}.webp"

    diretorio = os.path.join(current_app.static_folder, "uploads", "imagens")
    os.makedirs(diretorio, exist_ok=True)

    caminhoImagem = os.path.join(diretorio, nomeImagem)

    pronta.save(caminhoImagem, format="WEBP", quality=75, method=4)

    log.info(f"Imagem salva: {caminhoImagem}")

    return nomeImagem
