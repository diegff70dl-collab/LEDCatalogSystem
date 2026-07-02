"""
app.py
Punto de entrada de LED Catalog System.

Ejecutar con:
    python app.py
"""

import json
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.database import Database
from gui.splash import show_splash
from gui.main_window import MainWindow
from modules.logger import setup_logger


def load_config(path="config.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_folders(config):
    for key in ("downloads_folder", "exports_folder", "cache_folder", "logs_folder", "temp_folder"):
        folder = config.get(key)
        if folder:
            os.makedirs(folder, exist_ok=True)


def main():
    config = load_config()
    ensure_folders(config)

    logger = setup_logger(logs_folder=config.get("logs_folder", "logs"))
    logger.info("Iniciando %s v%s", config.get("app_name"), config.get("version"))

    db = Database(db_path=config.get("database_path", "database/catalog.db"))

    root = tk.Tk()
    root.withdraw()  # oculto mientras se muestra el splash

    def launch_main_window():
        root.deiconify()
        MainWindow(root, db, config, logger)

    show_splash(root, app_name=config.get("app_name"), on_close=launch_main_window)

    root.mainloop()

    db.close()
    logger.info("Aplicación cerrada.")


if __name__ == "__main__":
    main()
