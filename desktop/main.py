"""Ponto de entrada da aplicação desktop."""

import tkinter as tk
from tkinter import messagebox

import mysql.connector

from .database import DatabaseManager
from .gui import AppGUI
from .logger import configurar_logger


def main() -> None:
    logger = configurar_logger()
    try:
        database = DatabaseManager()
        database.ensure_schema()
    except (mysql.connector.Error, ValueError) as error:
        logger.exception("Falha ao inicializar o banco MySQL.")
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Conexão com MySQL",
            f"Não foi possível conectar ou preparar o banco de dados:\n{error}",
        )
        root.destroy()
        return
    AppGUI(database).run()


if __name__ == "__main__":
    main()
