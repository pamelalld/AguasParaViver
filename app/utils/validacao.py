"""Validações simples de dados enviados pelos formulários."""
import math
import re


def lerCoordenadas(latitude, longitude):
    """Converte latitude e longitude (texto) em números.

    Levanta ValueError se faltar, não for número ou estiver fora do intervalo possível
    (latitude de -90 a 90, longitude de -180 a 180).
    """
    try:
        lat = float(latitude)
        lng = float(longitude)
    except (TypeError, ValueError):
        raise ValueError("Coordenadas inválidas.")

    if not (math.isfinite(lat) and math.isfinite(lng)) or not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
        raise ValueError("Coordenadas fora do intervalo.")

    return lat, lng


def emailValido(email):
    """Confere o formato básico de um e-mail (algo@dominio.ext, sem espaços)."""
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email or ""))


def pareceUmPDF(arquivo):
    """Confere se o arquivo enviado começa como um PDF (assinatura '%PDF-'). Não lê o resto."""
    inicio = arquivo.stream.read(5)
    arquivo.stream.seek(0)
    return inicio == b"%PDF-"
