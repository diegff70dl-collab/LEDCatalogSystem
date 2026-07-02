"""
gui/dashboard.py
Ventana de Dashboard: muestra estadísticas generales del inventario
(totales, valor, desglose por categoría, estado de imágenes) con gráficas.
"""

import tkinter as tk
from tkinter import ttk

try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


COLOR_PRIMARY = "#0EA5E9"
COLOR_ACCENT = "#22C55E"
COLOR_WARN = "#F59E0B"
COLOR_MUTED = "#94A3B8"
CATEGORY_PALETTE = ["#0EA5E9", "#22C55E", "#F59E0B", "#A855F7", "#EF4444", "#14B8A6", "#EC4899"]


class DashboardWindow(tk.Toplevel):
    def __init__(self, root, db, config):
        super().__init__(root)
        self.db = db
        self.config = config

        self.title("📊 Dashboard — Estadísticas de inventario")
        self.geometry("950x680")
        self.minsize(720, 520)

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        header = tk.Frame(self, pady=10, padx=12)
        header.pack(fill="x")

        tk.Label(
            header, text="Estadísticas de inventario", font=("Segoe UI", 16, "bold")
        ).pack(side="left")

        tk.Button(header, text="🔄 Actualizar", command=self.refresh).pack(side="right")

        self.cards_frame = tk.Frame(self, padx=12)
        self.cards_frame.pack(fill="x", pady=(0, 10))

        self.charts_frame = tk.Frame(self, padx=12)
        self.charts_frame.pack(fill="both", expand=True, pady=(0, 12))

    def _clear_frame(self, frame):
        for widget in frame.winfo_children():
            widget.destroy()

    def _build_card(self, parent, titulo, valor, color):
        card = tk.Frame(parent, bg="white", highlightbackground="#E5E7EB", highlightthickness=1)
        tk.Label(card, text=titulo, bg="white", fg="#6B7280", font=("Segoe UI", 9)).pack(
            anchor="w", padx=12, pady=(10, 0)
        )
        tk.Label(card, text=valor, bg="white", fg=color, font=("Segoe UI", 18, "bold")).pack(
            anchor="w", padx=12, pady=(0, 10)
        )
        return card

    def refresh(self):
        stats = self.db.get_estadisticas()
        self._render_cards(stats)
        self._render_charts(stats)

    def _render_cards(self, stats):
        self._clear_frame(self.cards_frame)

        total = stats["total_productos"]
        valor_total = stats["valor_total"]
        precio_promedio = stats["precio_promedio"]
        descargadas = stats["imagenes_descargadas"]
        pendientes = stats["imagenes_pendientes"]
        con_url = descargadas + pendientes
        porcentaje_img = (descargadas / con_url * 100) if con_url else 0

        cards_data = [
            ("Total de productos", f"{total}", COLOR_PRIMARY),
            ("Valor total del inventario", f"${valor_total:,.2f}", COLOR_ACCENT),
            ("Precio promedio", f"${precio_promedio:,.2f}", COLOR_WARN),
            ("Imágenes descargadas", f"{descargadas} / {con_url} ({porcentaje_img:.0f}%)", COLOR_MUTED),
        ]

        for i, (titulo, valor, color) in enumerate(cards_data):
            card = self._build_card(self.cards_frame, titulo, valor, color)
            card.grid(row=0, column=i, sticky="nsew", padx=6)
            self.cards_frame.grid_columnconfigure(i, weight=1)

        extra = tk.Frame(self.cards_frame)
        extra.grid(row=1, column=0, columnspan=4, sticky="w", pady=(10, 0))

        mas_caro = stats["producto_mas_caro"]
        mas_barato = stats["producto_mas_barato"]
        texto_extra = []
        if mas_caro:
            texto_extra.append(f"Más caro: {mas_caro['modelo']} (${mas_caro['precio']:,.2f})")
        if mas_barato:
            texto_extra.append(f"Más económico: {mas_barato['modelo']} (${mas_barato['precio']:,.2f})")

        tk.Label(extra, text="   |   ".join(texto_extra), fg="#374151", font=("Segoe UI", 9)).pack(anchor="w")

    def _render_charts(self, stats):
        self._clear_frame(self.charts_frame)

        if not MATPLOTLIB_AVAILABLE:
            tk.Label(
                self.charts_frame,
                text="Para ver las gráficas instala matplotlib:\n\npip install matplotlib",
                font=("Segoe UI", 11), fg="#6B7280", justify="center",
            ).pack(expand=True)
            return

        por_categoria = stats["por_categoria"]
        if not por_categoria:
            tk.Label(
                self.charts_frame, text="Aún no hay productos para mostrar estadísticas.",
                font=("Segoe UI", 11), fg="#6B7280",
            ).pack(expand=True)
            return

        fig = Figure(figsize=(9.2, 4.3), dpi=100)
        fig.subplots_adjust(wspace=0.35, bottom=0.2, top=0.88)

        ax1 = fig.add_subplot(1, 2, 1)
        categorias = [c["categoria"] for c in por_categoria]
        cantidades = [c["cantidad"] for c in por_categoria]
        colores = [CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)] for i in range(len(categorias))]
        ax1.bar(categorias, cantidades, color=colores)
        ax1.set_title("Productos por categoría", fontsize=11)
        ax1.tick_params(axis="x", rotation=30, labelsize=8)
        ax1.tick_params(axis="y", labelsize=8)
        for spine in ("top", "right"):
            ax1.spines[spine].set_visible(False)

        ax2 = fig.add_subplot(1, 2, 2)
        descargadas = stats["imagenes_descargadas"]
        pendientes = stats["imagenes_pendientes"]
        sin_url = stats["imagenes_sin_url"]

        valores = [v for v in (descargadas, pendientes, sin_url) if v > 0]
        etiquetas_todas = ["Descargadas", "Pendientes", "Sin URL"]
        colores_todas = [COLOR_ACCENT, COLOR_WARN, COLOR_MUTED]
        etiquetas = [et for et, v in zip(etiquetas_todas, (descargadas, pendientes, sin_url)) if v > 0]
        colores_pie = [c for c, v in zip(colores_todas, (descargadas, pendientes, sin_url)) if v > 0]

        if valores:
            ax2.pie(
                valores, labels=etiquetas, colors=colores_pie, autopct="%1.0f%%",
                textprops={"fontsize": 8}, startangle=90,
            )
        ax2.set_title("Estado de imágenes", fontsize=11)

        canvas = FigureCanvasTkAgg(fig, master=self.charts_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
