import csv
import gzip


def pregunta_12():
    """
    Para cada letra de la primera columna (`letter`), sume todos los valores
    numéricos de los pares `clave:valor` de la quinta columna (`metrics`).
    Retorne un diccionario `{letra: suma}` con las letras en orden alfabético.

    Ejemplo del formato de la respuesta:

        {"A": 177, "B": 187, "C": 114, ...}
    """
    sumas = {}
    with gzip.open("data/data.csv.gz", mode="rt", encoding="utf-8") as archivo:
        muestra = archivo.read(1024)
        archivo.seek(0)
        dialecto = csv.Sniffer().sniff(muestra)
        lector = csv.reader(archivo, dialecto)

        for fila in lector:
            if len(fila) > 4:
                letra = fila[0].strip()
                pares = fila[4].strip().split(",")
                total_fila = 0
                for par in pares:
                    if ":" in par:
                        valor = int(float(par.split(":")[1].strip()))
                        total_fila += valor
                sumas[letra] = sumas.get(letra, 0) + total_fila

    return dict(sorted(sumas.items()))
