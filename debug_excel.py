from openpyxl import load_workbook

# Cambia aquí el nombre de tu archivo
archivo = "plantilla_poliza.xlsx"

wb = load_workbook(archivo)
ws = wb.active

print("\nCOORDENADAS ENCONTRADAS:\n")

for fila in ws.iter_rows():
    for celda in fila:
        if celda.value is not None:
            print(f"Celda: {celda.coordinate}  |  Valor: {celda.value}")