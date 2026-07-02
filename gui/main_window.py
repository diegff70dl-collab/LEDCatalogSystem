"""
gui/main_window.py
Ventana principal de TV LED Catalog Pro: tabla de productos, búsqueda
e importación desde Excel.
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from modules.excel_reader import read_excel_catalog
from modules.image_downloader import download_all_images

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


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

        self.downloads_folder = config.get("downloads_folder", "downloads")
        self._preview_image_ref = None  # evita que el garbage collector borre la imagen

        self.pack(fill="both", expand=True)
        self._build_toolbar()
        self._build_progress_bar()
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

        self.download_btn = tk.Button(
            toolbar, text="🖼 Descargar imágenes", command=self.download_images
        )
        self.download_btn.pack(side="left", padx=4)

        tk.Label(toolbar, text="Buscar:").pack(side="left", padx=(20, 4))
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(toolbar, textvariable=self.search_var, width=30)
        search_entry.pack(side="left")
        search_entry.bind("<KeyRelease>", lambda e: self.on_search())

        tk.Button(
            toolbar, text="🗑 Eliminar seleccionado", command=self.delete_selected
        ).pack(side="right", padx=4)

    def _build_progress_bar(self):
        self.progress_frame = tk.Frame(self, padx=8)
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            self.progress_frame, variable=self.progress_var, maximum=100
        )
        self.progress_label = tk.Label(self.progress_frame, text="")
        self.progress_bar.pack(side="left", fill="x", expand=True)
        self.progress_label.pack(side="left", padx=(8, 0))
        # Se muestra solo mientras hay una descarga en curso (ver download_images)

    def _build_table(self):
        columns = ("id", "modelo", "descripcion", "precio", "categoria", "imagen_url", "imagen_estado")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")

        headers = {
            "id": "ID",
            "modelo": "Modelo",
            "descripcion": "Descripción",
            "precio": "Precio",
            "categoria": "Categoría",
            "imagen_url": "Imagen URL",
            "imagen_estado": "Imagen",
        }
        widths = {
            "id": 50, "modelo": 150, "descripcion": 260, "precio": 80,
            "categoria": 110, "imagen_url": 220, "imagen_estado": 90,
        }

        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=widths[col], anchor="w")

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        vsb.pack(side="right", fill="y", pady=8)

        self.tree.bind("<Double-1>", self.on_row_double_click)

    def _row_values(self, row):
        imagen_estado = "✅ Descargada" if row["imagen_local"] else ("⏳ Pendiente" if row["imagen_url"] else "—")
        return (
            row["id"], row["modelo"], row["descripcion"], f"{row['precio']:.2f}",
            row["categoria"], row["imagen_url"], imagen_estado,
        )

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for row in self.db.get_all_productos():
            self.tree.insert("", "end", values=self._row_values(row))

        self.logger.info("Tabla actualizada.")

    def on_search(self):
        texto = self.search_var.get().strip()
        for item in self.tree.get_children():
            self.tree.delete(item)

        rows = self.db.search_productos(texto) if texto else self.db.get_all_productos()
        for row in rows:
            self.tree.insert("", "end", values=self._row_values(row))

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

    def download_images(self):
        productos = self.db.get_productos_sin_imagen_local()

        if not productos:
            messagebox.showinfo(
                "Nada que descargar",
                "No hay imágenes pendientes por descargar (o los productos no tienen imagen_url).",
            )
            return

        self.download_btn.config(state="disabled")
        self.progress_frame.pack(fill="x", before=self.tree, pady=(0, 8), padx=8)
        self.progress_var.set(0)
        self.progress_label.config(text=f"0 / {len(productos)}")

        thread = threading.Thread(target=self._download_images_worker, args=(productos,), daemon=True)
        thread.start()

    def _download_images_worker(self, productos):
        def on_progress(current, total, producto):
            # Se ejecuta en el hilo secundario; delega a la interfaz con `after`
            self.root.after(0, self._update_progress, current, total, producto)

        resultados = download_all_images(
            productos, downloads_folder=self.downloads_folder, progress_callback=on_progress
        )

        exitosos = 0
        for producto_id, ruta_local in resultados:
            if ruta_local:
                self.db.update_imagen_local(producto_id, ruta_local)
                exitosos += 1

        self.root.after(0, self._on_download_finished, exitosos, len(resultados))

    def _update_progress(self, current, total, producto):
        porcentaje = (current / total) * 100 if total else 100
        self.progress_var.set(porcentaje)
        self.progress_label.config(text=f"{current} / {total} — {producto['modelo']}")

    def _on_download_finished(self, exitosos, total):
        self.download_btn.config(state="normal")
        self.progress_frame.pack_forget()
        self.logger.info("Descarga de imágenes completa: %d/%d exitosas.", exitosos, total)
        messagebox.showinfo(
            "Descarga completa", f"Se descargaron {exitosos} de {total} imágenes."
        )
        self.refresh_table()

    def on_row_double_click(self, event):
        selected = self.tree.selection()
        if not selected:
            return

        item = self.tree.item(selected[0])
        producto_id = item["values"][0]

        row = None
        for r in self.db.get_all_productos():
            if r["id"] == producto_id:
                row = r
                break

        if row is None or not row["imagen_local"] or not os.path.exists(row["imagen_local"]):
            messagebox.showinfo(
                "Sin imagen local",
                "Este producto todavía no tiene una imagen descargada. Usa '🖼 Descargar imágenes' primero.",
            )
            return

        self._show_image_preview(row["imagen_local"], row["modelo"])

    def _show_image_preview(self, image_path, titulo=""):
        if not PIL_AVAILABLE:
            messagebox.showwarning(
                "Falta una librería",
                "Para ver la vista previa de imágenes instala Pillow:\n\npip install Pillow",
            )
            return

        preview = tk.Toplevel(self.root)
        preview.title(titulo or "Vista previa")

        try:
            img = Image.open(image_path)
            img.thumbnail((500, 500))
            photo = ImageTk.PhotoImage(img)
        except Exception as e:
            messagebox.showerror("Error al abrir la imagen", str(e))
            preview.destroy()
            return

        self._preview_image_ref = photo  # referencia para que no se borre
        tk.Label(preview, image=photo).pack(padx=10, pady=10)
