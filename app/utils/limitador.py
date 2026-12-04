"""Limitador simples de tentativas, na memória do processo (o gunicorn do projeto usa 1 worker).

Reiniciar o site zera a contagem. Serve para frear abuso (ex.: pedir 100 e-mails de recuperação),
não é uma barreira definitiva.
"""
import threading
import time


class Limitador:
    def __init__(self, maximo, janelaSegundos):
        self.maximo = maximo
        self.janela = janelaSegundos
        self._registros = {}   # chave -> horas das últimas ocorrências
        self._trava = threading.Lock()

    def registrar(self, chave):
        """Conta mais uma ocorrência para a chave. Devolve True se ainda estava dentro do limite,
        False se já tinha passado dele (nesse caso a ocorrência não é contada)."""
        agora = time.time()

        with self._trava:
            self._limpar(agora)
            recentes = self._registros.setdefault(chave, [])

            if len(recentes) >= self.maximo:
                return False

            recentes.append(agora)
            return True

    def _limpar(self, agora):
        """Descarta ocorrências vencidas; chaves vazias somem para a memória não crescer."""
        for chave in list(self._registros):
            vivas = [momento for momento in self._registros[chave] if agora - momento < self.janela]

            if vivas:
                self._registros[chave] = vivas
            else:
                del self._registros[chave]
