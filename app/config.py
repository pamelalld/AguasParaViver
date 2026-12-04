"""Configuração da aplicação.

Tudo vem de variáveis de ambiente (arquivo .env na raiz do projeto); nenhum segredo fica no código.
A tabela completa das variáveis está no README.md.
"""
import os
from urllib.parse import quote

VERDADEIROS = ("1", "true", "yes", "on", "sim")
FALSOS = ("0", "false", "no", "off", "nao", "não")


def _obrigatoria(nome):
    valor = os.environ.get(nome)
    if valor is None or valor.strip() == "":
        raise RuntimeError(f"Variável de ambiente {nome} não definida. Veja o .env.example e o README.md.")
    return valor


def _booleana(nome, padrao):
    valor = os.environ.get(nome)
    if valor is None or valor.strip() == "":
        return padrao
    texto = valor.strip().lower()
    if texto in VERDADEIROS:
        return True
    if texto in FALSOS:
        return False
    raise RuntimeError(f"Valor inválido em {nome}: {valor!r}. Use true ou false.")


def _inteira(nome, padrao):
    valor = os.environ.get(nome)
    if valor is None or valor.strip() == "":
        return padrao
    try:
        return int(valor)
    except ValueError:
        raise RuntimeError(f"Valor inválido em {nome}: {valor!r}. Use um número inteiro.")


def _hashChaveAdmin():
    """CHAVE_ADMIN_HASH do .env (hash gerado por app/gerarHashChave.py) ou None se não foi definida.

    Confere o formato: um hash do Werkzeug é "método$sal$resultado" (2 cifrões). Se o Docker
    Compose "comeu" parte do valor por causa do "$", o site avisa em vez de aceitar uma chave
    que nunca vai funcionar.
    """
    valor = os.environ.get("CHAVE_ADMIN_HASH", "").strip()
    if not valor:
        return None

    if valor.count("$") != 2 or not valor.startswith(("scrypt:", "pbkdf2:")):
        raise RuntimeError(
            "CHAVE_ADMIN_HASH com formato inválido (provavelmente os \"$\" foram interpretados pelo Docker). "
            "Gere de novo com app/gerarHashChave.py e coloque o valor entre aspas simples no .env."
        )

    return valor


def _limiteUpload():
    """MAX_UPLOAD_MB (padrão 25) convertido para bytes."""
    megabytes = _inteira("MAX_UPLOAD_MB", 25)

    if megabytes < 1:
        raise RuntimeError("MAX_UPLOAD_MB deve ser pelo menos 1.")

    return megabytes * 1024 * 1024


def _urlBanco():
    """DATABASE_URL (ex.: sqlite:///dev.db) tem prioridade; sem ela, usa o MySQL das variáveis MYSQL_*."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        return url

    usuario = quote(_obrigatoria("MYSQL_USER"), safe="")
    senha = quote(_obrigatoria("MYSQL_PASSWORD"), safe="")   # quote(): senha com @ : / # não quebra a URL
    banco = _obrigatoria("MYSQL_DATABASE")
    host = os.environ.get("MYSQL_HOST") or "db"
    porta = _inteira("MYSQL_PORT", 3306)
    return f"mysql+pymysql://{usuario}:{senha}@{host}:{porta}/{banco}?charset=utf8mb4"


def carregarConfig():
    """Devolve o dicionário passado para app.config.update(...)."""
    urlBanco = _urlBanco()

    config = dict(
        SECRET_KEY=_obrigatoria("SECRET_KEY"),

        MAIL_SERVER=os.environ.get("MAIL_SERVER", "smtp.gmail.com"),
        MAIL_PORT=_inteira("MAIL_PORT", 587),
        MAIL_USE_TLS=_booleana("MAIL_USE_TLS", True),
        MAIL_USE_SSL=_booleana("MAIL_USE_SSL", False),
        MAIL_USERNAME=os.environ.get("MAIL_USERNAME"),
        MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD"),
        MAIL_DEFAULT_SENDER=os.environ.get("MAIL_DEFAULT_SENDER") or os.environ.get("MAIL_USERNAME"),

        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=_booleana("SESSION_COOKIE_SECURE", True),
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=1800,

        SQLALCHEMY_DATABASE_URI=urlBanco,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,

        # Tamanho máximo de cada envio (foto ou PDF); acima disso o Flask responde 413 (veja rotas/erros.py)
        MAX_CONTENT_LENGTH=_limiteUpload(),

        CRIAR_USUARIOS_PADRAO=_booleana("CRIAR_USUARIOS_PADRAO", True),

        # Chave que libera a tela de administradores (só o hash fica no .env; veja o README)
        CHAVE_ADMIN_HASH=_hashChaveAdmin(),
        ADMIN_CHAVE_MINUTOS=_inteira("ADMIN_CHAVE_MINUTOS", 10),            # quanto tempo a tela fica liberada
        ADMIN_CHAVE_TENTATIVAS=_inteira("ADMIN_CHAVE_TENTATIVAS", 5),       # erros permitidos...
        ADMIN_CHAVE_JANELA_MIN=_inteira("ADMIN_CHAVE_JANELA_MIN", 15),      # ...dentro de quantos minutos
        PROXY_CONFIAVEIS=_inteira("TRUST_PROXY", 0),
    )

    if urlBanco.startswith("mysql"):
        config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "pool_recycle": 280}

    return config
