"""Configuração centralizada do log de erros da aplicação."""

import logging
from pathlib import Path


def configurar_logger() -> logging.Logger:
    logger = logging.getLogger("locadora")
    if not logger.handlers:
        handler = logging.FileHandler(
            Path(__file__).with_name("error.log"),
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.ERROR)
    return logger
