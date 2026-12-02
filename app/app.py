import os
import json
import hashlib
import re
from functools import wraps
from flask import Flask, render_template, request, url_for, redirect, flash, session, abort, send_from_directory, current_app
from flask_mail import Message
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from dotenv import load_dotenv

from extensions import db, mail

from sqlalchemy.sql import func

import logging as log

from werkzeug.utils import secure_filename, safe_join
from werkzeug.security import generate_password_hash, check_password_hash

from utils.comprimirPDF import comprimirPDF
from utils.comprimirImagem import salvarImagemWebp

from dao.nascente.createNascente import inserirNascente
from dao.nascente.updateNascente import atualizarNascente
from dao.nascente.readNascente import listarNascentes,listarNascentesValidas, listarNascentesPendentes, buscarNascentePorId

from dao.usuario.createUsuario import inserirUsuario

from dao.visitaNascente.createVisita import criarVisita
from dao.visitaNascente.readVisita import listarVisitasNascente

from dao.documentoNascente.createDocumento import criarDocumento
from dao.documentoNascente.deleteDocumento import excluirDocumento
from dao.documentoNascente.readDocumento import buscarDocumentoPorId, buscarDocumentosNascente

from models.nascente import Nascente
from models.usuario import Usuario
from models.visitaNascente import VisitaNascente
from models.documentoNascente import DocumentoNascente

from seed import criarUsuariosPadrao

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv()

app = Flask(__name__)

app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY"),

    MAIL_SERVER=os.environ.get("MAIL_SERVER", "smtp.gmail.com"),
    MAIL_PORT=int(os.environ.get("MAIL_PORT", "587")),
    MAIL_USE_TLS=os.environ.get("MAIL_USE_TLS", "true").lower() in ("1", "true", "yes", "on"),
    MAIL_USE_SSL=os.environ.get("MAIL_USE_SSL", "false").lower() in ("1", "true", "yes", "on"),
    MAIL_USERNAME=os.environ.get("MAIL_USERNAME"),
    MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD"),
    MAIL_DEFAULT_SENDER=os.environ.get("MAIL_DEFAULT_SENDER") or os.environ.get("MAIL_USERNAME"),

    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",

    PERMANENT_SESSION_LIFETIME=1800
)

app.config['SQLALCHEMY_DATABASE_URI'] = (
    f"mysql+pymysql://{os.environ['MYSQL_USER']}:{os.environ['MYSQL_PASSWORD']}"
    f"@{os.environ.get('MYSQL_HOST', 'db')}:3306/{os.environ['MYSQL_DATABASE']}?charset=utf8mb4"
)
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    "pool_pre_ping": True,
    "pool_recycle": 280,
}
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
mail.init_app(app)

with app.app_context():
    db.create_all()
    criarUsuariosPadrao()

def login_obrigatorio(rota):
    @wraps(rota)
    def decorada(*args, **kwargs):
        if not session.get("usuario"):
            flash("Faça login para acessar esta página.", "error")
            return redirect(url_for("login"))

        return rota(*args, **kwargs)

    return decorada


def admin_obrigatorio(rota):
    @wraps(rota)
    def decorada(*args, **kwargs):
        if not session.get("usuario"):
            flash("Faça login para acessar esta página.", "error")
            return redirect(url_for("login"))

        if session.get("tipoUsuario") != "ADMINISTRADOR":
            flash("Acesso restrito a administradores.", "error")
            return redirect(url_for("mapa"))

        return rota(*args, **kwargs)

    return decorada


@app.context_processor
def injetar_dados_usuario():
    return {
        "usuario_logado": session.get("usuario"),
        "tipo_usuario": session.get("tipoUsuario"),
        "is_admin": session.get("tipoUsuario") == "ADMINISTRADOR",
    }


#Rotas de login, logout e cadastro de usuario

TOKEN_RECUPERACAO_MAX_AGE = 30 * 60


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


@app.route("/recuperar-senha", methods=["GET", "POST"])
def recuperarSenha():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not _email_valido(email):
            flash("Informe um e-mail válido.", "error")
            return render_template("recuperarSenha.html")

        usuario = Usuario.query.filter_by(email=email).first()
        if usuario:
            try:
                token = _gerar_token_recuperacao(usuario)
                link = url_for("redefinirSenha", token=token, _external=True)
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
                mail.send(mensagem)
            except Exception:
                current_app.logger.exception("Falha ao enviar e-mail de recuperação de senha")

        # A resposta é igual para e-mails cadastrados e não cadastrados.
        flash("Se o e-mail estiver cadastrado, você receberá instruções para redefinir sua senha.", "success")
        return redirect(url_for("recuperarSenha"))

    return render_template("recuperarSenha.html")


@app.route("/redefinir-senha/<token>", methods=["GET", "POST"])
def redefinirSenha(token):
    usuario = _validar_token_recuperacao(token)
    if usuario is None:
        return render_template("redefinirSenha.html", token_valido=False), 400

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
                return render_template("redefinirSenha.html", token_valido=True, token=token)

            flash("Senha redefinida com sucesso. Entre com sua nova senha.", "success")
            return redirect(url_for("login"))

        return render_template("redefinirSenha.html", token_valido=True, token=token)

    return render_template("redefinirSenha.html", token_valido=True, token=token)

@app.route("/login", methods=["GET", "POST"])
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

            session["usuario"] = usuario.nomeUsuario
            session["tipoUsuario"] = usuario.tipoUsuario

            return redirect(url_for("inicio"))

        if usuario:
            flash("Senha incorreta.", "error")
        else:
            flash("Usuário não encontrado.", "error")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("inicio"))

@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():

    if request.method == "POST":

        nomeUsuario = request.form["nomeUsuario"].strip()
        email = request.form["email"].strip().lower()
        senha = request.form["senha"]

        if not nomeUsuario or not email or not senha:
            flash("Preencha todos os campos.", "error")
            return redirect(url_for("cadastro"))

        if len(senha) < 8:
            flash("A senha deve ter pelo menos 8 caracteres.", "error")
            return redirect(url_for("cadastro"))

        usuarioExistente = Usuario.query.filter_by(email=email).first()

        if usuarioExistente:
            flash("E-mail já cadastrado.", "error")
            return redirect(url_for("cadastro"))

        senhaHash = generate_password_hash(senha)

        usuario = Usuario(nomeUsuario=nomeUsuario, senha=senhaHash, email=email, tipoUsuario="MEMBRO")

        resultado = inserirUsuario(usuario)

        if "erro" in resultado:
            flash("Erro ao realizar cadastro.", "error")
            return redirect(url_for("cadastro"))

        flash("Cadastro realizado com sucesso!", "success")
        return redirect(url_for("login"))

    return render_template("register.html")



#rotas de Visualização e cadastro de mapas

@app.route("/")
def inicio():
    listaNascentesValidas = []
    listaNascentesValidas = listarNascentes()

    log.info(f"{listaNascentesValidas}")

    return render_template(
        "nascentes.html",
        nascentes=listaNascentesValidas
    )

@app.route("/mapa")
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

    return render_template("mapa.html", nascentesJSON=nascentesJSON)

@app.route("/nascentes/nova", methods=["GET", "POST"])
@login_obrigatorio
def cadastrarNascente():

    if request.method == "POST":

        endereco = request.form["endereco"]
        latitude = request.form["latitude"]
        longitude = request.form["longitude"]
        imagem = request.files["imagem"]
        descricao = request.form["descricao"]
        status = "PENDENTE"

        nomeImagem = salvarImagemWebp(imagem)

        nascente = Nascente(endereco,latitude,longitude,nomeImagem,descricao,status)

        log.info(f"{inserirNascente(nascente)}")
        flash("Nascente cadastrada com sucesso!", "success")

        return redirect(url_for("inicio"))


    return render_template("cadastrarNascente.html")


#Rota de redirecionamento edita ou historico nascente

@app.route("/admin/nascentes/<int:nascente_id>")
@admin_obrigatorio
def detalhesNascente(nascente_id):

    nascente = buscarNascentePorId(nascente_id)

    return render_template("detalhesNascente.html",nascente=nascente)


#Rotas de Visualização e edição de nascentes

@app.route("/admin/nascentes")
@admin_obrigatorio
def painelNascentes():

    nascentesPendentes = listarNascentesPendentes()
    nascentesAprovadas = listarNascentesValidas()

    return render_template("dashboardNascentes.html", nascentesPendentes=nascentesPendentes, nascentesAprovadas=nascentesAprovadas)

@app.route("/admin/nascentes/<int:nascente_id>/editar", methods=["GET", "POST"])
@admin_obrigatorio
def editarNascente(nascente_id):

    nascente = Nascente.query.get(nascente_id)

    if not nascente:
        flash("Nascente não encontrada.", "error")
        return redirect(url_for("painelNascentes"))

    if request.method == "POST":

        descricao = request.form["descricao"]
        acao = request.form["acao"]

        endereco = request.form.get("endereco", nascente.endereco).strip()

        try:
            latitude = float(request.form.get("latitude", nascente.latitude))
            longitude = float(request.form.get("longitude", nascente.longitude))
        except (TypeError, ValueError):
            flash("Latitude e longitude inválidas.", "error")
            return redirect(url_for("editarNascente", nascente_id=nascente_id))

        imagem = request.files.get("imagem")

        nomeImagem = None

        if imagem and imagem.filename:

            nomeImagem = salvarImagemWebp(imagem)


        if acao == "invalidar":
            db.session.delete(nascente)
            db.session.commit()

            flash("Nascente excluída com sucesso!", "success")
            return redirect(url_for("painelNascentes"))

        elif acao == "validar":
            status = "APROVADA"

        else:
            status = nascente.status

        resultado = atualizarNascente(
            nascente_id,
            nomeImagem,
            descricao,
            status,
            endereco,
            latitude,
            longitude
        )


        if "erro" in resultado:
            flash("Erro ao atualizar nascente.", "error")

            return redirect(url_for("editarNascente", nascente_id=nascente_id))


        visita = VisitaNascente(idNascente=nascente_id,imagem=nomeImagem if nomeImagem else nascente.imagem,descricao=descricao)

        log.info(criarVisita(visita))
        flash("Visita registrada com sucesso", "success")

        return redirect(url_for("painelNascentes"))


    return render_template("editarNascente.html", nascente=nascente)

#Rota de visualização do historico de uma anscente

@app.route("/admin/nascentes/<int:nascente_id>/historico")
@admin_obrigatorio
def historicoNascente(nascente_id):

    visitas = listarVisitasNascente(nascente_id)

    nascente = buscarNascentePorId(nascente_id)

    return render_template("historicoVisitas.html",nascente=nascente,visitas=visitas)



#busca os documentos da nascente
@app.route("/admin/nascentes/<int:nascente_id>/documentos", methods=["GET"])
@admin_obrigatorio
def documentosNascente(nascente_id):
    nascente = db.session.get(Nascente, nascente_id)

    if nascente is None:
        abort(404)

    resultado = buscarDocumentosNascente(nascente_id)

    if "erro" in resultado:
        abort(500)

    documentos = resultado["documentos"]

    return render_template("documentosNascente.html",nascente=nascente,documentos=documentos)


#rota que exibe o documento
@app.route("/admin/nascentes/<int:nascente_id>/documentos/<int:documento_id>", methods=["GET"])
@admin_obrigatorio
def abrirDocumento(nascente_id, documento_id):
    resultado = buscarDocumentoPorId(documento_id)

    if "erro" in resultado:
        abort(404)

    documento = resultado["documento"]

    diretorio = os.path.join(current_app.static_folder, "uploads", "documentos")

    caminho = safe_join(diretorio, documento.caminho)

    if caminho is None or not os.path.isfile(caminho):
        abort(404)

    return send_from_directory(diretorio, documento.caminho, mimetype="application/pdf", as_attachment=False)



#Rota para excluir um documento da nascente
@app.route("/admin/nascentes/<int:nascente_id>/documentos/<int:documento_id>/excluir", methods=["POST"])
@admin_obrigatorio
def removerDocumento(nascente_id,documento_id):

    resultado = buscarDocumentoPorId(documento_id)

    if "erro" in resultado:
        abort(404)

    documento = resultado["documento"]

    nascente_id = documento.nascente_id

    diretorio = os.path.join(current_app.static_folder, "uploads", "documentos")

    caminho = safe_join(diretorio, documento.caminho)

    if caminho is None or not os.path.isfile(caminho):
        flash("O arquivo PDF não foi encontrado no sistema.")
        return redirect(url_for("documentosNascente", nascente_id=nascente_id))

    resultado_exclusao = excluirDocumento(documento_id)

    if "erro" in resultado_exclusao:
        flash("Não foi possível excluir o documento.")
        return redirect(url_for("documentosNascente", nascente_id=nascente_id))

    os.remove(caminho)

    flash("Documento excluído com sucesso!")

    return redirect(url_for("documentosNascente", nascente_id=nascente_id))



#adicionar um documento a nascente
@app.route("/admin/nascentes/<int:nascente_id>/documentos/adicionar", methods=["POST"])
@admin_obrigatorio
def adicionarDocumento(nascente_id):
    arquivo = request.files["documentos"]

    nome = secure_filename(arquivo.filename)

    diretorio = os.path.join(current_app.static_folder, "uploads", "documentos")

    os.makedirs(diretorio, exist_ok=True)

    caminhoOriginal = os.path.join(diretorio, nome)

    nomeFinal = f"{os.path.splitext(nome)[0]}_c.pdf"
    caminhoFinal = os.path.join(diretorio, nomeFinal)

    arquivo.save(caminhoOriginal)

    try:
        comprimirPDF(caminhoOriginal, caminhoFinal)
        os.remove(caminhoOriginal)

    except Exception:
        if os.path.isfile(caminhoOriginal):
            os.remove(caminhoOriginal)

        abort(500)

    documento = DocumentoNascente(nome=nomeFinal,caminho=nomeFinal,nascente_id=nascente_id)

    resultado = criarDocumento(documento)

    if "erro" in resultado:
        if os.path.isfile(caminhoFinal):
            os.remove(caminhoFinal)
        abort(500)

    return redirect(url_for("documentosNascente", nascente_id=nascente_id))



if __name__ == "__main__":

    app.run(debug=True)
