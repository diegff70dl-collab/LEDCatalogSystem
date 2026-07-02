"""
gui/splash.py
Pantalla de bienvenida (splash screen) mostrada al iniciar la app.
"""

import tkinter as tk


def show_splash(root, app_name="TV LED Catalog Pro", duration_ms=1500, on_close=None):
    """
    Muestra una ventana splash centrada durante `duration_ms` milisegundos
    y luego la cierra, llamando a `on_close` si se proporciona.
    """
    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    splash.configure(bg="#111827")

    width, height = 420, 240
    screen_w = splash.winfo_screenwidth()
    screen_h = splash.winfo_screenheight()
    x = (screen_w // 2) - (width // 2)
    y = (screen_h // 2) - (height // 2)
    splash.geometry(f"{width}x{height}+{x}+{y}")

    tk.Label(
        splash,
        text="📺",
        font=("Segoe UI", 40),
        bg="#111827",
        fg="#38BDF8",
    ).pack(pady=(35, 10))

    tk.Label(
        splash,
        text=app_name,
        font=("Segoe UI", 16, "bold"),
        bg="#111827",
        fg="white",
    ).pack()

    tk.Label(
        splash,
        text="Cargando...",
        font=("Segoe UI", 10),
        bg="#111827",
        fg="#9CA3AF",
    ).pack(pady=(10, 0))

    def close_splash():
        splash.destroy()
        if on_close:
            on_close()

    splash.after(duration_ms, close_splash)
    return splash
