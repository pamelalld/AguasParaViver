"""Gera a linha CHAVE_ADMIN_HASH para o arquivo .env (a chave NUNCA é guardada em texto).

Como usar (na raiz do projeto, com Python instalado):
    python app/gerarHashChave.py

Ou pelo Docker:
    docker compose run --rm aguaspviver python gerarHashChave.py

A chave é digitada sem aparecer na tela. Copie a linha impressa para o .env.
"""
import getpass
import sys

from werkzeug.security import generate_password_hash

TAMANHO_MINIMO = 12


def main():
    chave = getpass.getpass("Digite a chave de administração: ")

    if len(chave) < TAMANHO_MINIMO:
        print(f"A chave deve ter pelo menos {TAMANHO_MINIMO} caracteres.")
        return 1

    if getpass.getpass("Digite a chave de novo para confirmar: ") != chave:
        print("As chaves não coincidem.")
        return 1

    # Aspas simples: o hash tem "$", e o Docker Compose trataria "$algo" como uma variável.
    print("\nCopie esta linha para o seu .env (com as aspas simples):\n")
    print(f"CHAVE_ADMIN_HASH='{generate_password_hash(chave)}'")
    print("\nDepois reinicie o site: docker compose up --build -d")
    return 0


if __name__ == "__main__":
    sys.exit(main())
