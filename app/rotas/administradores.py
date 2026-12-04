"""Gerenciar administradores: listar, criar e excluir (URLs sob /admin/administradores).

Qualquer administrador chega à tela, mas só avança quem souber a "chave de administração".
A chave NÃO fica no código nem em texto no .env: só o hash dela (CHAVE_ADMIN_HASH, veja config.py).

Fluxo:
  1. GET  /admin/administradores              -> sem desbloqueio, mostra só o campo da chave
  2. POST /admin/administradores/desbloquear  -> chave certa libera por alguns minutos (na sessão)
  3. POST .../novo  e  POST .../<usuario_id>/excluir  -> só funcionam com o desbloqueio ativo
  4. POST /admin/administradores/bloquear     -> encerra o desbloqueio antes do prazo

Proteções: limite de tentativas erradas, código CSRF nos formulários, não excluir a si mesmo
nem o último administrador, e registro (log) de cada tentativa e de cada alteração.
"""
import logging
import sys
import threading
import time

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from dao.usuario.createUsuario import inserirUsuario
from dao.usuario.deleteUsuario import excluirUsuario
from dao.usuario.readUsuario import (
    buscarUsuarioPorEmail,
    buscarUsuarioPorId,
    contarAdministradores,
    listarAdministradores,
)
from models.usuario import Usuario
from rotas.decoradores import admin_obrigatorio
from utils.csrf import csrfValido
from utils.validacao import emailValido

bp = Blueprint("administradores", __name__, url_prefix="/admin/administradores")

SESSAO_DESBLOQUEIO_ATE = "chaveAdminAte"          # até quando (hora, em segundos) a tela está desbloqueada
SESSAO_DESBLOQUEIO_USUARIO = "chaveAdminUsuario"  # id do administrador que digitou a chave


# Registro de auditoria. Tem handler próprio (stderr) para aparecer em "docker compose logs"
# mesmo com o nível padrão do logger raiz (WARNING).
auditoria = logging.getLogger("auditoria.administradores")
auditoria.setLevel(logging.INFO)
auditoria.propagate = False
if not auditoria.handlers:
    _handler = logging.StreamHandler(sys.stderr)
    _handler.setFormatter(logging.Formatter("%(asctime)s [ADMINISTRADORES] %(message)s"))
    auditoria.addHandler(_handler)


def _quem():
    """Texto para o log: quem está fazendo a ação."""
    return f"{g.usuarioAtual.email} (id {g.usuarioAtual.id}), ip {request.remote_addr}"


# ---------- Limite de tentativas erradas da chave ----------
# Fica na memória do processo (o gunicorn do projeto usa 1 worker). Reiniciar o site zera a contagem.

_falhas = {}                 # id do administrador -> horas das últimas tentativas erradas
_trava = threading.Lock()


def _segundosBloqueado(usuarioId):
    """0 se pode tentar; senão, quantos segundos faltam para poder tentar de novo."""
    maximo = current_app.config["ADMIN_CHAVE_TENTATIVAS"]
    janela = current_app.config["ADMIN_CHAVE_JANELA_MIN"] * 60
    agora = time.time()

    with _trava:
        recentes = [momento for momento in _falhas.get(usuarioId, []) if agora - momento < janela]
        _falhas[usuarioId] = recentes

        if len(recentes) < maximo:
            return 0

        return int(recentes[-maximo] + janela - agora) + 1


def _registrarFalha(usuarioId):
    """Anota uma tentativa errada e devolve quantas ainda restam antes do bloqueio."""
    maximo = current_app.config["ADMIN_CHAVE_TENTATIVAS"]

    with _trava:
        _falhas.setdefault(usuarioId, []).append(time.time())
        return max(0, maximo - len(_falhas[usuarioId]))


def _limparFalhas(usuarioId):
    with _trava:
        _falhas.pop(usuarioId, None)


# ---------- Desbloqueio guardado na sessão ----------

def _segundosDesbloqueado():
    """Quantos segundos faltam para o desbloqueio acabar (0 = bloqueado)."""
    ate = session.get(SESSAO_DESBLOQUEIO_ATE)

    if not ate or session.get(SESSAO_DESBLOQUEIO_USUARIO) != g.usuarioAtual.id:
        return 0

    return max(0, int(ate - time.time()))


def _exigirDesbloqueio():
    """Devolve None se está desbloqueado; senão, a resposta (redirect) que deve ser retornada pela rota."""
    if _segundosDesbloqueado() > 0:
        return None

    session.pop(SESSAO_DESBLOQUEIO_ATE, None)
    session.pop(SESSAO_DESBLOQUEIO_USUARIO, None)
    flash("Informe a chave de administração para continuar.", "error")
    return redirect(url_for("administradores.painel"))


@bp.before_request
def conferirCsrf():
    """Todo POST deste grupo de rotas precisa do código CSRF do formulário."""
    if request.method == "POST" and not csrfValido():
        flash("O formulário expirou. Tente novamente.", "error")
        return redirect(url_for("administradores.painel"))


def _renderizarPainel(valoresFormulario=None, status=200):
    segundos = _segundosDesbloqueado()
    desbloqueado = segundos > 0

    return render_template(
        "administradores.html",
        chaveConfigurada=bool(current_app.config["CHAVE_ADMIN_HASH"]),
        desbloqueado=desbloqueado,
        minutosRestantes=(segundos + 59) // 60,
        administradores=listarAdministradores() if desbloqueado else [],
        usuarioAtualId=g.usuarioAtual.id,
        valores=valoresFormulario or {},
    ), status


# ---------- Rotas ----------

@bp.route("")
@admin_obrigatorio
def painel():
    return _renderizarPainel()


@bp.route("/desbloquear", methods=["POST"])
@admin_obrigatorio
def desbloquear():
    hashChave = current_app.config["CHAVE_ADMIN_HASH"]

    if not hashChave:
        flash("Este recurso está desativado: a chave de administração não foi configurada.", "error")
        return redirect(url_for("administradores.painel"))

    espera = _segundosBloqueado(g.usuarioAtual.id)

    if espera:
        auditoria.warning(f"Tentativa de chave BLOQUEADA por excesso de erros: {_quem()}")
        flash(f"Muitas tentativas erradas. Tente de novo em {(espera + 59) // 60} minuto(s).", "error")
        return redirect(url_for("administradores.painel"))

    chave = request.form.get("chave", "")

    if chave and check_password_hash(hashChave, chave):
        _limparFalhas(g.usuarioAtual.id)
        minutos = current_app.config["ADMIN_CHAVE_MINUTOS"]
        session[SESSAO_DESBLOQUEIO_ATE] = time.time() + minutos * 60
        session[SESSAO_DESBLOQUEIO_USUARIO] = g.usuarioAtual.id
        auditoria.info(f"Chave correta, tela desbloqueada por {minutos} min: {_quem()}")
        flash(f"Chave correta. A tela fica liberada por {minutos} minutos.", "success")
        return redirect(url_for("administradores.painel"))

    restantes = _registrarFalha(g.usuarioAtual.id)
    auditoria.warning(f"Chave INCORRETA ({restantes} tentativa(s) restante(s)): {_quem()}")

    if restantes:
        flash(f"Chave incorreta. Restam {restantes} tentativa(s).", "error")
    else:
        flash("Chave incorreta. Você atingiu o limite de tentativas; aguarde para tentar de novo.", "error")

    return redirect(url_for("administradores.painel"))


@bp.route("/bloquear", methods=["POST"])
@admin_obrigatorio
def bloquear():
    session.pop(SESSAO_DESBLOQUEIO_ATE, None)
    session.pop(SESSAO_DESBLOQUEIO_USUARIO, None)
    flash("Tela bloqueada.", "success")
    return redirect(url_for("administradores.painel"))


@bp.route("/novo", methods=["POST"])
@admin_obrigatorio
def novo():
    bloqueio = _exigirDesbloqueio()
    if bloqueio:
        return bloqueio

    nome = request.form.get("nomeUsuario", "").strip()
    email = request.form.get("email", "").strip().lower()
    senha = request.form.get("senha", "")
    confirmar = request.form.get("confirmarSenha", "")
    valores = {"nomeUsuario": nome, "email": email}   # a senha nunca volta para a página

    erro = None
    if not nome or not email or not senha:
        erro = "Preencha todos os campos."
    elif len(nome) > 100 or len(email) > 150:
        erro = "Nome (até 100) ou e-mail (até 150 caracteres) grande demais."
    elif not emailValido(email):
        erro = "Informe um e-mail válido."
    elif len(senha) < 8:
        erro = "A senha deve ter pelo menos 8 caracteres."
    elif senha != confirmar:
        erro = "As senhas não coincidem."
    elif buscarUsuarioPorEmail(email):
        erro = "Já existe um usuário com este e-mail."

    if erro:
        flash(erro, "error")
        return _renderizarPainel(valores, status=400)

    administrador = Usuario(nome, generate_password_hash(senha), email, "ADMINISTRADOR")
    resultado = inserirUsuario(administrador)

    if "erro" in resultado:
        current_app.logger.error(f"Erro ao criar administrador {email}: {resultado['erro']}")
        flash("Não foi possível criar o administrador.", "error")
        return _renderizarPainel(valores, status=500)

    auditoria.info(f"Administrador CRIADO: {email} (id {resultado['id']}) por {_quem()}")
    flash(f"Administrador {nome} criado com sucesso!", "success")
    return redirect(url_for("administradores.painel"))


@bp.route("/<int:usuario_id>/excluir", methods=["POST"])
@admin_obrigatorio
def excluir(usuario_id):
    bloqueio = _exigirDesbloqueio()
    if bloqueio:
        return bloqueio

    alvo = buscarUsuarioPorId(usuario_id)

    # só administradores podem ser excluídos por esta tela (membros ficam de fora)
    if alvo is None or alvo.tipoUsuario != "ADMINISTRADOR":
        flash("Administrador não encontrado.", "error")
        return redirect(url_for("administradores.painel"))

    if alvo.id == g.usuarioAtual.id:
        flash("Você não pode excluir a sua própria conta.", "error")
        return redirect(url_for("administradores.painel"))

    if contarAdministradores() <= 1:
        flash("Não é possível excluir o último administrador.", "error")
        return redirect(url_for("administradores.painel"))

    email, nome = alvo.email, alvo.nomeUsuario
    resultado = excluirUsuario(alvo)

    if "erro" in resultado:
        current_app.logger.error(f"Erro ao excluir administrador {email}: {resultado['erro']}")
        flash("Não foi possível excluir o administrador.", "error")
        return redirect(url_for("administradores.painel"))

    auditoria.info(f"Administrador EXCLUÍDO: {email} (id {usuario_id}) por {_quem()}")
    flash(f"Administrador {nome} excluído.", "success")
    return redirect(url_for("administradores.painel"))
