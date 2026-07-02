"""
modules/logger.py
Configuración centralizada de logs para TV LED Catalog Pro.
"""

import logging
import os
from datetime import datetime


def setup_logger(logs_folder="logs", name="TVLEDCatalogPro"):
    """
    Crea y devuelve un logger que escribe tanto en archivo como en consola.
    """
    os.makedirs(logs_folder, exist_ok=True)

    log_file = os.path.join(logs_folder, "app.log")

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Evita duplicar handlers si setup_logger se llama varias veces
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.info("=== Nueva sesión iniciada: %s ===", datetime.now().isoformat())

    return logger
