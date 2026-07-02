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

    def get_categorias(self):
        """Devuelve la lista de categorías distintas ya usadas (sin vacías)."""
        cursor = self.conn.cursor()
        cursor.execute(
            """
            SELECT DISTINCT categoria FROM productos
            WHERE categoria IS NOT NULL AND categoria != ''
            ORDER BY categoria COLLATE NOCASE
            """
        )
        return [row["categoria"] for row in cursor.fetchall()]

    def filter_productos(self, texto="", categoria="", precio_min=None, precio_max=None,
                          estado_imagen="", order_by="id", order_dir="DESC"):
        """
        Búsqueda combinada con filtros:
        - texto: coincide con modelo, descripcion o categoria
        - categoria: filtra exacto por categoría (vacío = todas)
        - precio_min / precio_max: rango de precio (None = sin límite)
        - estado_imagen: "descargada" | "pendiente" | "" (todas)
        - order_by: columna por la que ordenar (validada contra una lista blanca)
        - order_dir: "ASC" o "DESC"
        """
        allowed_columns = {"id", "modelo", "descripcion", "precio", "categoria"}
        if order_by not in allowed_columns:
            order_by = "id"
        order_dir = "ASC" if order_dir.upper() == "ASC" else "DESC"

        clauses = []
        params = []

        if texto:
            clauses.append("(modelo LIKE ? OR descripcion LIKE ? OR categoria LIKE ?)")
            like = f"%{texto}%"
            params.extend([like, like, like])

        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)

        if precio_min is not None:
            clauses.append("precio >= ?")
            params.append(precio_min)

        if precio_max is not None:
            clauses.append("precio <= ?")
            params.append(precio_max)

        if estado_imagen == "descargada":
            clauses.append("(imagen_local IS NOT NULL AND imagen_local != '')")
        elif estado_imagen == "pendiente":
            clauses.append("(imagen_url IS NOT NULL AND imagen_url != '' AND (imagen_local IS NULL OR imagen_local = ''))")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        query = f"SELECT * FROM productos {where_sql} ORDER BY {order_by} COLLATE NOCASE {order_dir}"

        cursor = self.conn.cursor()
        cursor.execute(query, params)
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
