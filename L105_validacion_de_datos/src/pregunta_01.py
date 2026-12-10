import json
import os
import re
import pandas as pd


def main():
    """
    Antes de limpiar o analizar un conjunto de datos, un analista debe
    documentar qué problemas tiene. En este laboratorio usted no va a limpiar
    `data/ventas.csv.gz`: va a construir un reporte de calidad que deje evidencia
    de sus problemas, tal como están en el archivo.

    Lea `data/ventas.csv.gz` sin modificar sus valores. Para trabajar con los
    encabezados, normalícelos: páselos a minúsculas, elimine los espacios al
    inicio y al final (y cualquier marca BOM) y reemplace los espacios
    internos por `_`. Las columnas requeridas son `supplier_id`, `supplier`,
    `country`, `city`, `purchase_date`, `amount`, `discount`, `weight`,
    `units`, `unit_price` y `contact_email`.

    Escriba el reporte en `submission/data_quality_report.json` con estas
    claves:

    - `row_count`: cantidad de filas de datos.
    - `column_count`: cantidad de columnas.
    - `missing_required_columns`: lista ordenada de columnas requeridas que no
      están en el archivo.
    - `unexpected_columns`: lista ordenada de columnas del archivo que no son
      requeridas.
    - `duplicate_row_count`: cantidad de filas idénticas a una fila anterior.
    - `duplicate_supplier_id_row_count`: cantidad de filas cuyo `supplier_id`
      aparece más de una vez (cuente todas esas filas, no solo las
      repetidas).
    - `missing_value_count_by_column`: diccionario con la cantidad de valores
      faltantes de cada columna. Considere faltantes las celdas vacías y las
      que contienen `N/A`.
    - `invalid_email_count`: cantidad de valores de `contact_email` que no
      tienen la forma `usuario@dominio.extension`.
    - `invalid_unit_count`: cantidad de valores numéricos de `units` que no son
      enteros positivos. Los valores faltantes no se cuentan aquí.
    - `country_values`: lista ordenada de los valores distintos de `country`,
      escritos exactamente como aparecen en el archivo.

    La función también debe retornar el reporte como un diccionario.

    Ejemplo del formato del reporte:

        {
          "row_count": 103,
          "column_count": 11,
          "missing_required_columns": [],
          ...
          "country_values": [" Colombia ", "CO", ...]
        }
    """
    df = pd.read_csv(
        "data/ventas.csv.gz",
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )

    df.columns = [
        re.sub(r"\s+", "_", col.lstrip("\ufeff").strip().lower())
        for col in df.columns
    ]

    required_columns = [
        "supplier_id",
        "supplier",
        "country",
        "city",
        "purchase_date",
        "amount",
        "discount",
        "weight",
        "units",
        "unit_price",
        "contact_email",
    ]

    actual_set = set(df.columns)
    required_set = set(required_columns)

    missing_required_columns = sorted(required_set - actual_set)
    unexpected_columns = sorted(actual_set - required_set)

    duplicate_row_count = int(df.duplicated().sum())

    if "supplier_id" in df.columns:
        non_missing_sid = df["supplier_id"][
            ~df["supplier_id"].str.strip().isin(["", "N/A"])
        ]
        duplicate_supplier_id_row_count = int(
            non_missing_sid.duplicated(keep=False).sum()
        )
    else:
        duplicate_supplier_id_row_count = 0

    missing_value_count_by_column = {
        col: int(df[col].str.strip().isin(["", "N/A"]).sum())
        for col in df.columns
    }

    email_pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    if "contact_email" in df.columns:
        emails = df["contact_email"]
        non_missing_emails = emails[~emails.str.strip().isin(["", "N/A"])]
        invalid_email_count = int(
            (~non_missing_emails.str.match(email_pattern)).sum()
        )
    else:
        invalid_email_count = 0

    invalid_unit_count = 0
    if "units" in df.columns:
        for val in df["units"]:
            cleaned = val.strip()
            if cleaned in ("", "N/A"):
                continue
            try:
                num = float(cleaned)
                if not (num > 0 and num.is_integer()):
                    invalid_unit_count += 1
            except ValueError:
                pass

    if "country" in df.columns:
        country_series = df["country"]
        non_missing_countries = country_series[
            ~country_series.str.strip().isin(["", "N/A"])
        ]
        country_values = sorted(non_missing_countries.unique().tolist())
    else:
        country_values = []

    report = {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "missing_required_columns": missing_required_columns,
        "unexpected_columns": unexpected_columns,
        "duplicate_row_count": duplicate_row_count,
        "duplicate_supplier_id_row_count": duplicate_supplier_id_row_count,
        "missing_value_count_by_column": missing_value_count_by_column,
        "invalid_email_count": invalid_email_count,
        "invalid_unit_count": invalid_unit_count,
        "country_values": country_values,
    }

    os.makedirs("submission", exist_ok=True)
    with open(
        os.path.join("submission", "data_quality_report.json"),
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    return report