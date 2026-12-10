import csv
import gzip


def pregunta_06():
    """
    La quinta columna (`metrics`) contiene pares `clave:valor` separados por
    comas. Para cada clave, encuentre el valor mínimo y el valor máximo que
    aparecen en todo el archivo. Retorne una lista de tuplas
    `(clave, mínimo, máximo)` ordenada alfabéticamente por la clave.

    Observe que el orden es mínimo y luego máximo, al contrario de la
    pregunta 5.

    Ejemplo del formato de la respuesta:

        [("aaa", 1, 9), ("bbb", 1, 9), ...]
    """
    valores_por_clave = {}
    with gzip.open("data/data.csv.gz", mode="rt", encoding="utf-8") as archivo:
        muestra = archivo.read(1024)
        archivo.seek(0)
        dialecto = csv.Sniffer().sniff(muestra)
        lector = csv.reader(archivo, dialecto)

        for fila in lector:
            if len(fila) > 4:
                pares = fila[4].strip().split(",")
                for par in pares:
                    clave, valor = par.split(":")
                    valores_por_clave.setdefault(clave.strip(), []).append(
                        int(float(valor.strip()))
                    )

    return [
        (clave, min(valores), max(valores))
        for clave, valores in sorted(valores_por_clave.items())
    ]