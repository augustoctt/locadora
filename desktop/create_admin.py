"""Cria uma conta administrativa sem gravar senha em arquivos."""

import getpass

import mysql.connector

from .database import DatabaseManager
from .logger import configurar_logger


def main() -> None:
    logger = configurar_logger()
    database = DatabaseManager()
    try:
        database.ensure_schema()
        username = input("Usuário administrador: ").strip()
        password = getpass.getpass("Senha (mínimo 12 caracteres): ")
        confirmation = getpass.getpass("Confirme a senha: ")
        if password != confirmation:
            raise ValueError("As senhas não coincidem.")
        database.create_admin(username, password)
    except (mysql.connector.Error, ValueError) as error:
        logger.exception("Não foi possível criar o usuário administrador.")
        print(f"Erro: {error}")
        raise SystemExit(1) from error
    print(f"Conta '{username}' criada.")


if __name__ == "__main__":
    main()
