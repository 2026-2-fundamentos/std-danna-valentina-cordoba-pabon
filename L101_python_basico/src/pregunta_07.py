import csv
import gzip


def pregunta_07():
    """
    Para cada valor distinto de la segunda columna (`value`), construya la
    lista de letras de la primera columna (`letter`) que aparecen con ese
    valor. Conserve las letras repetidas y el orden en que aparecen en el
    archivo. Retorne una lista de tuplas `(valor, letras)` ordenada por el
    valor.

    Ejemplo del formato de la respuesta:

        [(0, ["C"]), (1, ["E", "B", "E"]), (2, ["A", "E"]), ...]
    """
    letras_por_valor = {}
    with gzip.open("data/data.csv.gz", mode="rt", encoding="utf-8") as archivo:
        muestra = archivo.read(1024)
        archivo.seek(0)
        dialecto = csv.Sniffer().sniff(muestra)
        lector = csv.reader(archivo, dialecto)

        for fila in lector:
            if len(fila) > 1:
                letra = fila[0].strip()
                valor = int(float(fila[1].strip()))
                letras_por_valor.setdefault(valor, []).append(letra)

    return sorted(letras_por_valor.items())