"""
database/database.py
Capa de acceso a datos (SQLite) para TV LED Catalog Pro.
"""

import sqlite3
import os


class Database:
    def __init__(self, db_path="database/catalog.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                modelo TEXT NOT NULL,
                descripcion TEXT,
                precio REAL DEFAULT 0,
                categoria TEXT,
                imagen_url TEXT,
                imagen_local TEXT,
                fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.conn.commit()

    def insert_producto(self, modelo, descripcion="", precio=0.0, categoria="", imagen_url=""):
        cursor = self.conn.cursor()
        cursor.execute(
            """
            INSERT INTO productos (modelo, descripcion, precio, categoria, imagen_url)
            VALUES (?, ?, ?, ?, ?)
            """,
            (modelo, descripcion, precio, categoria, imagen_url),
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_all_productos(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM productos ORDER BY id DESC")
        return cursor.fetchall()

    def search_productos(self, texto):
        cursor = self.conn.cursor()
        like = f"%{texto}%"
        cursor.execute(
            """
            SELECT * FROM productos
            WHERE modelo LIKE ? OR descripcion LIKE ? OR categoria LIKE ?
            ORDER BY id DESC
            """,
            (like, like, like),
        )
        return cursor.fetchall()

    def delete_producto(self, producto_id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM productos WHERE id = ?", (producto_id,))
        self.conn.commit()

    def update_imagen_local(self, producto_id, ruta_local):
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE productos SET imagen_local = ? WHERE id = ?",
            (ruta_local, producto_id),
        )
        self.conn.commit()

    def get_productos_sin_imagen_local(self):
        """Productos que tienen imagen_url pero aún no se han descargado."""
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT * FROM productos
            WHERE imagen_url IS NOT NULL AND imagen_url != ''
              AND (imagen_local IS NULL OR imagen_local = '')
            ORDER BY id
            """
        )
        return cursor.fetchall()

    def close(self):
        self.conn.close()
