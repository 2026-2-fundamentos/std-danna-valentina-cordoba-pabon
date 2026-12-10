import json
import os
import pandas as pd


def _age_group(age: int) -> str:
    if age <= 29:
        return "18-29"
    if age <= 39:
        return "30-39"
    if age <= 49:
        return "40-49"
    return "50-64"


def _bmi_group(bmi: float) -> str:
    if bmi < 18.5:
        return "bajo peso"
    if bmi < 25:
        return "normal"
    if bmi < 30:
        return "sobrepeso"
    return "obesidad"


def _children_group(children: int) -> str:
    if children == 0:
        return "0"
    if children <= 2:
        return "1-2"
    return "3+"


def _evaluate_scheme(df: pd.DataFrame, quasi_identifiers: list[str], k: int = 5):
    group_sizes = df.groupby(quasi_identifiers, sort=False)["smoker"].transform("size")
    class_counts = df.groupby(quasi_identifiers, sort=False).size()

    published_mask = group_sizes >= k
    published_df = df.loc[published_mask].copy()

    pub_smoker_nunique = published_df.groupby(quasi_identifiers, sort=False)["smoker"].nunique()
    non_diverse_keys = pub_smoker_nunique[pub_smoker_nunique == 1].index

    if len(non_diverse_keys) > 0:
        pub_index = pd.MultiIndex.from_frame(published_df[quasi_identifiers])
        non_diverse_records = int(pub_index.isin(non_diverse_keys).sum())
    else:
        non_diverse_records = 0

    metrics = {
        "quasi_identifiers": quasi_identifiers,
        "equivalence_classes": int(len(class_counts)),
        "k_before_suppression": int(class_counts.min()),
        "suppressed_records": int((~published_mask).sum()),
        "published_records": int(published_mask.sum()),
        "published_classes": int((class_counts >= k).sum()),
        "classes_without_smoker_diversity": int(len(non_diverse_keys)),
        "records_without_smoker_diversity": non_diverse_records,
    }
    return metrics, published_df


def pregunta_01():
    """
    Una aseguradora quiere publicar datos de sus afiliados para que un grupo
    de investigación estudie el costo de los seguros, sin que nadie pueda
    reconocer a una persona. El archivo `data/insurance.csv.gz` tiene una fila
    por afiliado con su edad (`age`), sexo (`sex`), índice de masa corporal
    (`bmi`), número de hijos (`children`), si fuma (`smoker`), región
    (`region`) y el costo de su seguro (`charges`).

    El archivo no tiene nombres ni documentos, pero eso no basta: la edad, el
    sexo, el índice de masa corporal, el número de hijos y la región son
    cuasi-identificadores, porque combinados pueden señalar a una persona.
    `smoker` es el atributo sensible que se quiere proteger.

    En este laboratorio usted va a medir el riesgo de reidentificación y a
    decidir qué publicar. Use estas definiciones:

    - Una clase de equivalencia es un grupo de registros con los mismos
      valores en todos los cuasi-identificadores. Un conjunto de datos cumple
      k-anonimato si toda clase tiene al menos k registros. Use k = 5.
    - `age_group`: `18-29`, `30-39`, `40-49` o `50-64`.
    - `bmi_group`: `bajo peso` (menos de 18.5), `normal` (desde 18.5 y menos
      de 25), `sobrepeso` (desde 25 y menos de 30) u `obesidad` (30 o más).
    - `children_group`: `0`, `1-2` o `3+`.

    Evalúe dos esquemas de generalización:

    - `with_children`: `age_group`, `sex`, `bmi_group`, `children_group` y
      `region`.
    - `without_children`: `age_group`, `sex`, `bmi_group` y `region`; el
      número de hijos no se publica.

    En cada esquema, suprima (no publique) los registros de las clases con
    menos de 5 registros. Luego, entre las clases publicadas, identifique las
    que no tienen diversidad en el atributo sensible, es decir, aquellas en
    las que todos los afiliados fuman o ninguno fuma: en esas clases, saber
    que alguien pertenece a ellas revela si fuma.

    Escriba `submission/privacy_report.json` con estas claves:

    - `original_k`: el menor tamaño de clase usando los cuasi-identificadores
      originales, sin generalizar.
    - `original_unique_records`: cuántos registros son los únicos de su clase
      con los cuasi-identificadores originales.
    - `schemes`: un diccionario con una entrada por esquema (`with_children` y
      `without_children`), cada una con las claves `quasi_identifiers` (la
      lista de columnas del esquema), `equivalence_classes` (clases antes de
      suprimir), `k_before_suppression`, `suppressed_records`,
      `published_records`, `published_classes`,
      `classes_without_smoker_diversity` y
      `records_without_smoker_diversity`.
    - `selected_scheme`: el esquema que suprime menos registros.
    - `mean_charges_original` y `mean_charges_published`: el costo promedio
      de todos los afiliados y el de los registros publicados con el esquema
      seleccionado.
    - `smoker_rate_original` y `smoker_rate_published`: la proporción de
      fumadores en ambos casos.

    Escriba también `submission/insurance_published.csv`, sin el índice de
    Pandas, con los registros publicados del esquema seleccionado, en el
    mismo orden del archivo original, y las columnas del esquema seguidas de
    `smoker` y `charges`.

    La función también debe retornar el reporte como un diccionario.
    """
    df = pd.read_csv("data/insurance.csv.gz")

    original_qis = ["age", "sex", "bmi", "children", "region"]
    orig_class_counts = df.groupby(original_qis, sort=False).size()
    original_k = int(orig_class_counts.min())
    original_unique_records = int((orig_class_counts == 1).sum())

    df["age_group"] = df["age"].apply(_age_group)
    df["bmi_group"] = df["bmi"].apply(_bmi_group)
    df["children_group"] = df["children"].apply(_children_group)

    scheme_defs = {
        "with_children": ["age_group", "sex", "bmi_group", "children_group", "region"],
        "without_children": ["age_group", "sex", "bmi_group", "region"],
    }

    schemes_report = {}
    published_dfs = {}
    for name, qis in scheme_defs.items():
        metrics, pub_df = _evaluate_scheme(df, qis, k=5)
        schemes_report[name] = metrics
        published_dfs[name] = pub_df

    selected_scheme = min(
        scheme_defs.keys(),
        key=lambda name: schemes_report[name]["suppressed_records"],
    )
    selected_qis = scheme_defs[selected_scheme]
    selected_pub_df = published_dfs[selected_scheme][selected_qis + ["smoker", "charges"]]

    report = {
        "original_k": original_k,
        "original_unique_records": original_unique_records,
        "schemes": schemes_report,
        "selected_scheme": selected_scheme,
        "mean_charges_original": float(df["charges"].mean()),
        "mean_charges_published": float(selected_pub_df["charges"].mean()),
        "smoker_rate_original": float((df["smoker"] == "yes").mean()),
        "smoker_rate_published": float((selected_pub_df["smoker"] == "yes").mean()),
    }

    os.makedirs("submission", exist_ok=True)
    with open(
        os.path.join("submission", "privacy_report.json"),
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    selected_pub_df.to_csv(
        os.path.join("submission", "insurance_published.csv"),
        index=False,
    )

    return report