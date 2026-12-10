import csv
import gzip


def pregunta_10():
    """
    Para cada registro del archivo, en el mismo orden en que aparecen,
    retorne una tupla con la letra de la primera columna (`letter`), la
    cantidad de elementos de la cuarta columna (`codes`) y la cantidad de
    pares de la quinta columna (`metrics`). El resultado es una lista con una
    tupla por registro.

    Ejemplo del formato de la respuesta:

        [("E", 3, 5), ("A", 3, 4), ("B", 4, 4), ...]
    """
    resultado = []
    with gzip.open("data/data.csv.gz", mode="rt", encoding="utf-8") as archivo:
        muestra = archivo.read(1024)
        archivo.seek(0)
        dialecto = csv.Sniffer().sniff(muestra)
        lector = csv.reader(archivo, dialecto)

        for fila in lector:
            if len(fila) > 4:
                letra = fila[0].strip()
                codes = [c for c in fila[3].strip().split(",") if c]
                metrics = [m for m in fila[4].strip().split(",") if m]
                resultado.append((letra, len(codes), len(metrics)))

    return resultado