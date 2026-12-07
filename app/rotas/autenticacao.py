"""Autenticação: login, logout, cadastro de membro e recuperação de senha."""
import hashlib
import re
import threading

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_mail import Message
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from dao.usuario.createUsuario import inserirUsuario
from extensions import db, mail
from models.usuario import Usuario
from utils.limitador import Limitador

bp = Blueprint("autenticacao", __name__)


#Rotas de login, logout e cadastro de usuario

TOKEN_RECUPERACAO_MAX_AGE = 30 * 60

# Limites do pedido de recuperação de senha (por 15 minutos): evita sobrecarregar o e-mail do site
# e evita encher a caixa de entrada de uma pessoa com mensagens.
limitePorIp = Limitador(maximo=5, janelaSegundos=15 * 60)
limitePorEmail = Limitador(maximo=3, janelaSegundos=15 * 60)


def _enviarEmailEmSegundoPlano(app, mensagem):
    """Envia o e-mail fora da requisição: o SMTP pode demorar vários segundos e a página não precisa esperar.
    O motivo de qualquer falha vai para o log."""
    with app.app_context():
        try:
            mail.send(mensagem)
        except Exception:
            app.logger.exception("Falha ao enviar e-mail de recuperação de senha")


def _impressao_senha(usuario):
    """Vincula os tokens à senha atual e os invalida após a primeira redefinição."""
    return hashlib.sha256(usuario.senha.encode("utf-8")).hexdigest()


def _serializer_recuperacao():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="recuperacao-senha-v1")


def _gerar_token_recuperacao(usuario):
    return _serializer_recuperacao().dumps({"id": usuario.id, "senha": _impressao_senha(usuario)})


def _validar_token_recuperacao(token):
    try:
        dados = _serializer_recuperacao().loads(token, max_age=TOKEN_RECUPERACAO_MAX_AGE)
    except (BadSignature, SignatureExpired, TypeError, ValueError):
        return None

    usuario = db.session.get(Usuario, dados.get("id"))
    if usuario is None or dados.get("senha") != _impressao_senha(usuario):
        return None
    return usuario


def _email_valido(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email or ""))


@bp.route("/recuperar-senha", methods=["GET", "POST"])
def recuperarSenha():
    if request.method == "POST":
        if not limitePorIp.registrar(request.remote_addr):
            current_app.logger.warning(f"Recuperação de senha: limite por IP excedido ({request.remote_addr})")
            flash("Muitas solicitações. Aguarde alguns minutos e tente de novo.", "error")
            return render_template("autenticacao/recuperarSenha.html"), 429

        email = request.form.get("email", "").strip().lower()
        if not _email_valido(email):
            flash("Informe um e-mail válido.", "error")
            return render_template("autenticacao/recuperarSenha.html")

        usuario = Usuario.query.filter_by(email=email).first()
        # Acima do limite por e-mail, nada é enviado e a resposta continua igual (não revela nada).
        if usuario and not limitePorEmail.registrar(email):
            current_app.logger.warning(f"Recuperação de senha: limite por e-mail excedido ({email})")
            usuario = None

        if usuario:
            try:
                token = _gerar_token_recuperacao(usuario)
                link = url_for("autenticacao.redefinirSenha", token=token, _external=True)
                mensagem = Message(
                    subject="Redefinição de senha — Águas para Viver",
                    recipients=[usuario.email],
                    body=(
                        "Recebemos uma solicitação para redefinir sua senha. Acesse o link abaixo "
                        "em até 30 minutos. Se você não solicitou a redefinição, ignore esta mensagem.\n\n"
                        f"{link}\n"
                    ),
                    html=(
                        "<p>Recebemos uma solicitação para redefinir sua senha.</p>"
                        "<p>O link é válido por 30 minutos. Se você não solicitou a redefinição, "
                        "ignore esta mensagem.</p>"
                        f'<p><a href="{link}">Redefinir minha senha</a></p>'
                    ),
                )
                threading.Thread(
                    target=_enviarEmailEmSegundoPlano,
                    args=(current_app._get_current_object(), mensagem),
                    daemon=True,
                ).start()
            except Exception:
                current_app.logger.exception("Falha ao preparar e-mail de recuperação de senha")

        # A resposta é igual para e-mails cadastrados e não cadastrados.
        flash("Se o e-mail estiver cadastrado, você receberá instruções para redefinir sua senha.", "success")
        return redirect(url_for("autenticacao.recuperarSenha"))

    return render_template("autenticacao/recuperarSenha.html")


@bp.route("/redefinir-senha/<token>", methods=["GET", "POST"])
def redefinirSenha(token):
    usuario = _validar_token_recuperacao(token)
    if usuario is None:
        return render_template("autenticacao/redefinirSenha.html", token_valido=False), 400

    if request.method == "POST":
        senha = request.form.get("senha", "")
        confirmar_senha = request.form.get("confirmarSenha", "")
        if len(senha) < 8:
            flash("A senha deve ter pelo menos 8 caracteres.", "error")
        elif senha != confirmar_senha:
            flash("As senhas não coincidem.", "error")
        else:
            usuario.senha = generate_password_hash(senha)
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()
                current_app.logger.exception("Falha ao atualizar senha do usuário")
                flash("Não foi possível atualizar a senha. Tente novamente.", "error")
                return render_template("autenticacao/redefinirSenha.html", token_valido=True, token=token)

            flash("Senha redefinida com sucesso. Entre com sua nova senha.", "success")
            return redirect(url_for("autenticacao.login"))

        return render_template("autenticacao/redefinirSenha.html", token_valido=True, token=token)

    return render_template("autenticacao/redefinirSenha.html", token_valido=True, token=token)


@bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        senha = request.form["password"]
        tipoUsuario = request.form["tipoUsuario"]

        usuario = Usuario.query.filter_by(
            email=email,
            tipoUsuario=tipoUsuario
        ).first()

        if usuario and check_password_hash(usuario.senha, senha):

            session.clear()

            session["usuarioId"] = usuario.id
            session["usuario"] = usuario.nomeUsuario
            session["tipoUsuario"] = usuario.tipoUsuario

            return redirect(url_for("publico.inicio"))

        if usuario:
            flash("Senha incorreta.", "error")
        else:
            flash("Usuário não encontrado.", "error")

    return render_template("autenticacao/login.html")


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("publico.inicio"))


@bp.route("/cadastro", methods=["GET", "POST"])
def cadastro():

    if request.method == "POST":

        nomeUsuario = request.form["nomeUsuario"].strip()
        email = request.form["email"].strip().lower()
        senha = request.form["senha"]

        if not nomeUsuario or not email or not senha:
            flash("Preencha todos os campos.", "error")
            return redirect(url_for("autenticacao.cadastro"))

        if len(senha) < 8:
            flash("A senha deve ter pelo menos 8 caracteres.", "error")
            return redirect(url_for("autenticacao.cadastro"))

        usuarioExistente = Usuario.query.filter_by(email=email).first()

        if usuarioExistente:
            flash("E-mail já cadastrado.", "error")
            return redirect(url_for("autenticacao.cadastro"))

        senhaHash = generate_password_hash(senha)

        usuario = Usuario(nomeUsuario=nomeUsuario, senha=senhaHash, email=email, tipoUsuario="MEMBRO")

        resultado = inserirUsuario(usuario)

        if "erro" in resultado:
            flash("Erro ao realizar cadastro.", "error")
            return redirect(url_for("autenticacao.cadastro"))

        flash("Cadastro realizado com sucesso!", "success")
        return redirect(url_for("autenticacao.login"))

    return render_template("autenticacao/cadastro.html")
