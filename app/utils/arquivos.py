"""Caminhos e remoção dos arquivos enviados (imagens e PDFs em static/uploads)."""
import logging
import os

from flask import current_app
from werkzeug.utils import safe_join

log = logging.getLogger(__name__)


def pastaUploads(subpasta):
    """Pasta dos arquivos enviados: 'imagens' ou 'documentos'."""
    return os.path.join(current_app.static_folder, "uploads", subpasta)


def caminhoUpload(subpasta, nomeArquivo):
    """Caminho completo do arquivo, ou None se o nome tentar sair da pasta."""
    return safe_join(pastaUploads(subpasta), nomeArquivo)


def removerArquivoUpload(subpasta, nomeArquivo):
    """Apaga um arquivo enviado. Nunca levanta erro: se não der, só registra no log.

    Devolve True se apagou, False se o arquivo não existia ou não pôde ser apagado.
    """
    caminho = caminhoUpload(subpasta, nomeArquivo) if nomeArquivo else None

    if caminho is None or not os.path.isfile(caminho):
        log.warning(f"Arquivo não encontrado para apagar: {subpasta}/{nomeArquivo}")
        return False

    try:
        os.remove(caminho)
    except OSError:
        log.exception(f"Não foi possível apagar o arquivo: {subpasta}/{nomeArquivo}")
        return False

    return True
