"""
modules/excel_reader.py
Lee catálogos de productos desde archivos Excel (.xlsx) usando openpyxl.
"""

from openpyxl import load_workbook

EXPECTED_COLUMNS = ["modelo", "descripcion", "precio", "categoria", "imagen_url"]


def read_excel_catalog(file_path, sheet_name=None):
    """
    Lee un archivo Excel y devuelve una lista de diccionarios,
    uno por fila, con las claves: modelo, descripcion, precio, categoria, imagen_url.

    Lanza ValueError si faltan columnas obligatorias.
    """
    workbook = load_workbook(filename=file_path, data_only=True)
    sheet = workbook[sheet_name] if sheet_name else workbook.active

    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []

    headers = [str(h).strip().lower() if h else "" for h in rows[0]]

    missing = [col for col in EXPECTED_COLUMNS if col not in headers]
    if missing:
        raise ValueError(
            f"Faltan columnas en el Excel: {', '.join(missing)}. "
            f"Columnas encontradas: {', '.join(headers)}"
        )

    col_index = {col: headers.index(col) for col in EXPECTED_COLUMNS}

    productos = []
    for row in rows[1:]:
        if row is None or all(cell is None for cell in row):
            continue

        modelo = row[col_index["modelo"]]
        if not modelo:
            continue

        productos.append(
            {
                "modelo": str(modelo).strip(),
                "descripcion": str(row[col_index["descripcion"]] or "").strip(),
                "precio": _to_float(row[col_index["precio"]]),
                "categoria": str(row[col_index["categoria"]] or "").strip(),
                "imagen_url": str(row[col_index["imagen_url"]] or "").strip(),
            }
        )

    return productos


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
