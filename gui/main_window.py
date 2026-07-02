"""
gui/main_window.py
Ventana principal de TV LED Catalog Pro: tabla de productos, búsqueda
e importación desde Excel.
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from modules.excel_reader import read_excel_catalog


class MainWindow(tk.Frame):
    def __init__(self, root, db, config, logger):
        super().__init__(root)
        self.root = root
        self.db = db
        self.config = config
        self.logger = logger

        self.root.title(config.get("app_name", "TV LED Catalog Pro"))
        win_cfg = config.get("window", {})
        self.root.geometry(f"{win_cfg.get('width', 1100)}x{win_cfg.get('height', 700)}")
        self.root.minsize(win_cfg.get("min_width", 800), win_cfg.get("min_height", 550))

        self.pack(fill="both", expand=True)
        self._build_toolbar()
        self._build_table()
        self.refresh_table()

    def _build_toolbar(self):
        toolbar = tk.Frame(self, pady=8, padx=8)
        toolbar.pack(fill="x")

        tk.Button(
            toolbar, text="📂 Importar Excel", command=self.import_excel
        ).pack(side="left", padx=4)

        tk.Button(
            toolbar, text="🔄 Actualizar", command=self.refresh_table
        ).pack(side="left", padx=4)

        tk.Label(toolbar, text="Buscar:").pack(side="left", padx=(20, 4))
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(toolbar, textvariable=self.search_var, width=30)
        search_entry.pack(side="left")
        search_entry.bind("<KeyRelease>", lambda e: self.on_search())

        tk.Button(
            toolbar, text="🗑 Eliminar seleccionado", command=self.delete_selected
        ).pack(side="right", padx=4)

    def _build_table(self):
        columns = ("id", "modelo", "descripcion", "precio", "categoria", "imagen_url")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")

        headers = {
            "id": "ID",
            "modelo": "Modelo",
            "descripcion": "Descripción",
            "precio": "Precio",
            "categoria": "Categoría",
            "imagen_url": "Imagen URL",
        }
        widths = {"id": 50, "modelo": 150, "descripcion": 300, "precio": 90, "categoria": 120, "imagen_url": 250}

        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=widths[col], anchor="w")

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        vsb.pack(side="right", fill="y", pady=8)

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for row in self.db.get_all_productos():
            self.tree.insert(
                "",
                "end",
                values=(row["id"], row["modelo"], row["descripcion"], f"{row['precio']:.2f}", row["categoria"], row["imagen_url"]),
            )

        self.logger.info("Tabla actualizada.")

    def on_search(self):
        texto = self.search_var.get().strip()
        for item in self.tree.get_children():
            self.tree.delete(item)

        rows = self.db.search_productos(texto) if texto else self.db.get_all_productos()
        for row in rows:
            self.tree.insert(
                "",
                "end",
                values=(row["id"], row["modelo"], row["descripcion"], f"{row['precio']:.2f}", row["categoria"], row["imagen_url"]),
            )

    def import_excel(self):
        file_path = filedialog.askopenfilename(
            title="Selecciona el archivo Excel del catálogo",
            filetypes=[("Archivos Excel", "*.xlsx")],
        )
        if not file_path:
            return

        try:
            productos = read_excel_catalog(file_path)
        except Exception as e:
            self.logger.error("Error al leer Excel: %s", e)
            messagebox.showerror("Error al importar", str(e))
            return

        for p in productos:
            self.db.insert_producto(
                modelo=p["modelo"],
                descripcion=p["descripcion"],
                precio=p["precio"],
                categoria=p["categoria"],
                imagen_url=p["imagen_url"],
            )

        self.logger.info("Se importaron %d productos desde %s", len(productos), file_path)
        messagebox.showinfo("Importación completa", f"Se importaron {len(productos)} productos.")
        self.refresh_table()

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Nada seleccionado", "Selecciona un producto de la tabla primero.")
            return

        item = self.tree.item(selected[0])
        producto_id = item["values"][0]

        if messagebox.askyesno("Confirmar", f"¿Eliminar el producto ID {producto_id}?"):
            self.db.delete_producto(producto_id)
            self.logger.info("Producto %s eliminado.", producto_id)
            self.refresh_table()
