from models.visitaNascente import VisitaNascente


def listarVisitasNascente(idNascente):
    """Visitas da nascente, da mais recente para a mais antiga (lista vazia se não houver).

    Se o banco falhar o erro sobe (500 com traceback no log), em vez de devolver {"erro": ...}.
    """
    return (
        VisitaNascente.query
        .filter_by(idNascente=idNascente)
        .order_by(VisitaNascente.dataVisita.desc())
        .all()
    )
