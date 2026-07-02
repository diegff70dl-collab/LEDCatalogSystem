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
from modules.pdf_generator import generar_ficha_pdf, generar_catalogo_pdf
from gui.dashboard import DashboardWindow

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
        self.exports_folder = config.get("exports_folder", "exports")
        self._preview_image_ref = None  # evita que el garbage collector borre la imagen
        self._order_by = "id"
        self._order_dir = "DESC"
        self._current_rows = []  # filas actualmente visibles (tras filtros)

        self.pack(fill="both", expand=True)
        self._build_toolbar()
        self._build_filters_bar()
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

        tk.Button(
            toolbar, text="📄 Ficha PDF", command=self.generate_selected_pdf
        ).pack(side="left", padx=4)

        tk.Button(
            toolbar, text="📚 Catálogo PDF", command=self.generate_catalog_pdf
        ).pack(side="left", padx=4)

        tk.Button(
            toolbar, text="📊 Dashboard", command=self.open_dashboard
        ).pack(side="left", padx=4)

        tk.Button(
            toolbar, text="🗑 Eliminar seleccionado", command=self.delete_selected
        ).pack(side="right", padx=4)

    def _build_filters_bar(self):
        filters = tk.Frame(self, pady=6, padx=8)
        filters.pack(fill="x")

        tk.Label(filters, text="Buscar:").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(filters, textvariable=self.search_var, width=26)
        search_entry.pack(side="left", padx=(4, 16))
        search_entry.bind("<KeyRelease>", lambda e: self.apply_filters())

        tk.Label(filters, text="Categoría:").pack(side="left")
        self.categoria_var = tk.StringVar(value="Todas")
        self.categoria_combo = ttk.Combobox(
            filters, textvariable=self.categoria_var, state="readonly", width=16, values=["Todas"]
        )
        self.categoria_combo.pack(side="left", padx=(4, 16))
        self.categoria_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        tk.Label(filters, text="Precio min:").pack(side="left")
        self.precio_min_var = tk.StringVar()
        tk.Entry(filters, textvariable=self.precio_min_var, width=8).pack(side="left", padx=(4, 10))

        tk.Label(filters, text="Precio max:").pack(side="left")
        self.precio_max_var = tk.StringVar()
        precio_max_entry = tk.Entry(filters, textvariable=self.precio_max_var, width=8)
        precio_max_entry.pack(side="left", padx=(4, 16))

        for entry in (self.precio_min_var, self.precio_max_var):
            entry.trace_add("write", lambda *args: self.apply_filters())

        tk.Label(filters, text="Imagen:").pack(side="left")
        self.imagen_estado_var = tk.StringVar(value="Todas")
        imagen_combo = ttk.Combobox(
            filters, textvariable=self.imagen_estado_var, state="readonly", width=12,
            values=["Todas", "Descargada", "Pendiente"],
        )
        imagen_combo.pack(side="left", padx=(4, 16))
        imagen_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_filters())

        tk.Button(filters, text="✖ Limpiar filtros", command=self.clear_filters).pack(side="left")

    def _refresh_categorias(self):
        categorias = ["Todas"] + self.db.get_categorias()
        self.categoria_combo.config(values=categorias)
        if self.categoria_var.get() not in categorias:
            self.categoria_var.set("Todas")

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
            self.tree.heading(col, text=headers[col], command=lambda c=col: self.sort_by_column(c))
            self.tree.column(col, width=widths[col], anchor="w")

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        vsb.pack(side="right", fill="y", pady=8)

        self.tree.bind("<Double-1>", self.on_row_double_click)

    SORTABLE_COLUMNS = {"id", "modelo", "descripcion", "precio", "categoria"}

    def _row_values(self, row):
        imagen_estado = "✅ Descargada" if row["imagen_local"] else ("⏳ Pendiente" if row["imagen_url"] else "—")
        return (
            row["id"], row["modelo"], row["descripcion"], f"{row['precio']:.2f}",
            row["categoria"], row["imagen_url"], imagen_estado,
        )

    def refresh_table(self):
        self._refresh_categorias()
        self.apply_filters()

    def _parse_precio(self, texto):
        texto = texto.strip()
        if not texto:
            return None
        try:
            return float(texto)
        except ValueError:
            return None

    def apply_filters(self):
        texto = self.search_var.get().strip()
        categoria = self.categoria_var.get()
        categoria = "" if categoria in ("", "Todas") else categoria

        precio_min = self._parse_precio(self.precio_min_var.get())
        precio_max = self._parse_precio(self.precio_max_var.get())

        estado_map = {"Todas": "", "Descargada": "descargada", "Pendiente": "pendiente"}
        estado_imagen = estado_map.get(self.imagen_estado_var.get(), "")

        rows = self.db.filter_productos(
            texto=texto,
            categoria=categoria,
            precio_min=precio_min,
            precio_max=precio_max,
            estado_imagen=estado_imagen,
            order_by=self._order_by,
            order_dir=self._order_dir,
        )

        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            self.tree.insert("", "end", values=self._row_values(row))

        self._current_rows = rows
        self.logger.info("Filtros aplicados: %d resultados.", len(rows))

    def clear_filters(self):
        self.search_var.set("")
        self.categoria_var.set("Todas")
        self.precio_min_var.set("")
        self.precio_max_var.set("")
        self.imagen_estado_var.set("Todas")
        self.apply_filters()

    def sort_by_column(self, column):
        if column not in self.SORTABLE_COLUMNS:
            return  # imagen_url / imagen_estado no son ordenables directamente

        if self._order_by == column:
            self._order_dir = "ASC" if self._order_dir == "DESC" else "DESC"
        else:
            self._order_by = column
            self._order_dir = "ASC"

        self.apply_filters()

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

    def _get_selected_row(self):
        selected = self.tree.selection()
        if not selected:
            return None

        item = self.tree.item(selected[0])
        producto_id = item["values"][0]

        for r in self.db.get_all_productos():
            if r["id"] == producto_id:
                return r
        return None

    def generate_selected_pdf(self):
        row = self._get_selected_row()
        if row is None:
            messagebox.showwarning(
                "Nada seleccionado", "Selecciona un producto de la tabla primero."
            )
            return

        os.makedirs(self.exports_folder, exist_ok=True)
        default_name = f"ficha_{row['modelo']}.pdf".replace(" ", "_")
        output_path = filedialog.asksaveasfilename(
            title="Guardar ficha técnica",
            initialdir=self.exports_folder,
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("Archivo PDF", "*.pdf")],
        )
        if not output_path:
            return

        try:
            generar_ficha_pdf(row, output_path, empresa=self.config.get("app_name", ""))
        except Exception as e:
            self.logger.error("Error al generar ficha PDF: %s", e)
            messagebox.showerror("Error al generar PDF", str(e))
            return

        self.logger.info("Ficha PDF generada: %s", output_path)
        messagebox.showinfo("Ficha generada", f"Se guardó la ficha técnica en:\n{output_path}")
        self._open_file(output_path)

    def generate_catalog_pdf(self):
        productos = self._current_rows or self.db.get_all_productos()

        if not productos:
            messagebox.showinfo(
                "Sin productos", "No hay productos que coincidan con los filtros actuales."
            )
            return

        os.makedirs(self.exports_folder, exist_ok=True)
        output_path = filedialog.asksaveasfilename(
            title="Guardar catálogo en PDF",
            initialdir=self.exports_folder,
            initialfile="catalogo_LED.pdf",
            defaultextension=".pdf",
            filetypes=[("Archivo PDF", "*.pdf")],
        )
        if not output_path:
            return

        try:
            generar_catalogo_pdf(productos, output_path, empresa=self.config.get("app_name", ""))
        except Exception as e:
            self.logger.error("Error al generar catálogo PDF: %s", e)
            messagebox.showerror("Error al generar PDF", str(e))
            return

        self.logger.info("Catálogo PDF generado con %d productos: %s", len(productos), output_path)
        messagebox.showinfo(
            "Catálogo generado",
            f"Se generó el catálogo con {len(productos)} producto(s) en:\n{output_path}",
        )
        self._open_file(output_path)

    def _open_file(self, path):
        """Abre el PDF generado con el visor predeterminado del sistema."""
        try:
            if os.name == "nt":
                os.startfile(path)
            elif os.uname().sysname == "Darwin":
                os.system(f'open "{path}"')
            else:
                os.system(f'xdg-open "{path}"')
        except Exception as e:
            self.logger.warning("No se pudo abrir el PDF automáticamente: %s", e)

    def open_dashboard(self):
        DashboardWindow(self.root, self.db, self.config)
