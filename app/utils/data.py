from datetime import datetime
from zoneinfo import ZoneInfo

FUSO_BRASIL = ZoneInfo("America/Sao_Paulo")

def dataAtual():
    return datetime.now(FUSO_BRASIL)