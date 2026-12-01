from extensions import db
from utils.data import dataAtual

class Nascente(db.Model):
    __tablename__ = "nascente"

    id = db.Column(db.Integer, primary_key=True)
    endereco = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    dataRegistro = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=dataAtual
    )

    imagem = db.Column(db.String(255), nullable=False)
    # dataAlteracao = db.Column(db.DateTime, nullable=True, onupdate=db.func.now())
    descricao = db.Column(db.Text, nullable=True)
    status = db.Column(db.Text, nullable=False)

    visitas = db.relationship("VisitaNascente", back_populates="nascente", cascade="all, delete-orphan", order_by="desc(VisitaNascente.dataVisita)")

    documentos = db.relationship("DocumentoNascente",back_populates="nascente",cascade="all, delete-orphan")

    def __init__(self, endereco, latitude, longitude, imagem, descricao, status):
        self.endereco = endereco
        self.latitude = latitude
        self.longitude = longitude
        self.imagem = imagem
        self.descricao = descricao
        self.status = status