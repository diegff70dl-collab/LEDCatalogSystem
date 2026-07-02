# LED Catalog System — v0.1

Sistema de catálogo para tiras LED / TVs con base de datos local, lector de Excel
e interfaz de escritorio en Python (Tkinter).

## Estructura del proyecto

```
LEDCatalogSystem/
│
├── app.py                 # Punto de entrada de la aplicación
├── config.json             # Configuración general
├── requirements.txt        # Dependencias de Python
├── README.md
│
├── database/
│   └── database.py         # Conexión y modelo SQLite
│
├── gui/
│   ├── main_window.py      # Ventana principal (Tkinter)
│   └── splash.py           # Pantalla de bienvenida
│
├── modules/
│   ├── excel_reader.py     # Importador de catálogos desde Excel
│   └── logger.py           # Configuración de logs
│
├── downloads/              # Imágenes descargadas
├── exports/                # Fichas técnicas / reportes generados
├── cache/                  # Archivos temporales de caché
├── logs/                   # Archivos .log
└── temp/                   # Temporales de procesamiento
```

## Requisitos

- Python 3.10 o superior
- pip

## Instalación

```bash
# 1. Clona o descarga el repositorio
cd LEDCatalogSystem

# 2. (Opcional pero recomendado) crea un entorno virtual
python -m venv venv
venv\Scripts\activate      # Windows
source venv/bin/activate   # macOS / Linux

# 3. Instala las dependencias
pip install -r requirements.txt

# 4. Ejecuta la aplicación
python app.py
```

## Qué hace esta versión (v0.5)

- ✅ Splash screen al iniciar
- ✅ Ventana principal con tabla de productos
- ✅ Base de datos SQLite creada automáticamente en `database/catalog.db`
- ✅ Importador de Excel (`.xlsx`) que carga productos a la base de datos
- ✅ Sistema de logs en `logs/app.log`
- ✅ Configuración centralizada en `config.json`
- ✅ Descarga automática de imágenes desde `imagen_url`, con barra de progreso
- ✅ Columna "Imagen" con estado y vista previa con doble clic
- ✅ Filtros combinables (categoría, precio, estado de imagen) + ordenamiento por columnas
- ✅ Generador de fichas técnicas y catálogo completo en PDF
- 🆕 **Botón "📊 Dashboard"** — abre una ventana con estadísticas del inventario:
  - Total de productos, valor total del inventario y precio promedio
  - Porcentaje de imágenes descargadas
  - Producto más caro y más económico
  - Gráfica de barras: productos por categoría
  - Gráfica de pastel: estado de descarga de imágenes (Descargadas / Pendientes / Sin URL)
  - Botón "🔄 Actualizar" para recalcular en tiempo real

## Formato esperado del Excel a importar

La hoja debe tener estas columnas (en cualquier orden, mismos encabezados):

| modelo | descripcion | precio | categoria | imagen_url |
|--------|-------------|--------|-----------|------------|

## Cómo subir esta versión a GitHub

1. Descomprime el ZIP.
2. Arrastra la carpeta completa `LEDCatalogSystem` a tu repositorio en GitHub
   (o usa `git add . && git commit -m "v0.1" && git push` si trabajas con Git localmente).
3. Escribe como mensaje de commit: `Versión 0.1`.
4. Confirma los cambios (Commit changes).

## Cómo usar la descarga de imágenes

1. Importa tu catálogo desde Excel (botón "📂 Importar Excel")
2. Clic en **"🖼 Descargar imágenes"**
3. Verás una barra de progreso mientras se descargan una por una
4. Al terminar, la columna "Imagen" mostrará ✅ Descargada en cada producto exitoso
5. Doble clic sobre cualquier fila con imagen descargada para verla en grande

## Cómo generar fichas técnicas en PDF

- **Una sola ficha:** selecciona un producto en la tabla (clic sobre la fila) y presiona **"📄 Ficha PDF"**. Se abrirá un diálogo para elegir dónde guardarla.
- **Catálogo completo:** aplica los filtros que quieras (por ejemplo, solo categoría "TVs") y presiona **"📚 Catálogo PDF"**. Se generará un PDF con una ficha por página, solo de los productos visibles en ese momento.
- Ambos PDF se abren automáticamente al terminar, usando el visor predeterminado de tu computadora.

## Próximas versiones (roadmap)

- ~~v0.2 — Descarga automática de imágenes desde `imagen_url`~~ ✅ Completado
- ~~v0.3 — Buscador y filtros en la interfaz~~ ✅ Completado
- ~~v0.4 — Generador de fichas técnicas en PDF~~ ✅ Completado
- ~~v0.5 — Dashboard con estadísticas de inventario~~ ✅ Completado
- v1.0 — Sincronización con MySQL y publicación web
