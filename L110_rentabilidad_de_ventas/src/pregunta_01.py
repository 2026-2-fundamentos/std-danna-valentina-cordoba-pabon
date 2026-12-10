from pathlib import Path
import pandas as pd


def _to_numeric_clean(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return series.astype(float)
    cleaned = (
        series.astype(str)
        .str.strip()
        .str.replace("$", "", regex=False)
        .str.replace(" ", "", regex=False)
    )
    # Si usa coma decimal sin punto, o punto de miles + coma decimal
    has_comma = cleaned.str.contains(",", regex=False)
    has_dot = cleaned.str.contains(".", regex=False)
    cleaned = cleaned.where(~(has_comma & has_dot), cleaned.str.replace(".", "", regex=False))
    cleaned = cleaned.str.replace(",", ".", regex=False)
    return pd.to_numeric(cleaned, errors="raise")


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    base_dir = Path(__file__).resolve().parents[1]
    data_path = base_dir / "data" / "superstore_orders.csv.gz"
    submission_dir = base_dir / "submission"

    df = pd.read_csv(data_path, sep=None, engine="python")

    for col in ("Sales", "Profit", "Discount"):
        df[col] = _to_numeric_clean(df[col])

    df["is_loss"] = df["Profit"] < 0
    df["loss_amount"] = (-df["Profit"]).where(df["is_loss"], 0.0)

    # 1. profitability_summary.csv
    lines = int(len(df))
    orders = int(df["Order ID"].nunique())
    sales = float(df["Sales"].sum())
    profit = float(df["Profit"].sum())
    profit_margin = profit / sales if sales != 0 else 0.0
    loss_lines = int(df["is_loss"].sum())
    loss_line_rate = loss_lines / lines if lines != 0 else 0.0
    lost_profit = float(df["loss_amount"].sum())

    profitability_summary = pd.DataFrame(
        [
            {
                "lines": lines,
                "orders": orders,
                "sales": sales,
                "profit": profit,
                "profit_margin": profit_margin,
                "loss_lines": loss_lines,
                "loss_line_rate": loss_line_rate,
                "lost_profit": lost_profit,
            }
        ]
    )

    # 2. discount_summary.csv
    band_order = ["0%", "1%-5%", "6%-10%", "más de 10%"]

    def classify_discount(discount: float) -> str:
        if discount == 0:
            return "0%"
        if discount <= 0.05:
            return "1%-5%"
        if discount <= 0.10:
            return "6%-10%"
        return "más de 10%"

    df["discount_band"] = pd.Categorical(
        df["Discount"].apply(classify_discount),
        categories=band_order,
        ordered=True,
    )

    discount_summary = (
        df.groupby("discount_band", observed=False)
        .agg(
            lines=("Order ID", "count"),
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            loss_lines=("is_loss", "sum"),
            lost_profit=("loss_amount", "sum"),
        )
        .reset_index()
    )
    discount_summary["profit_margin"] = (
        discount_summary["profit"] / discount_summary["sales"]
    )
    discount_summary["loss_line_rate"] = (
        discount_summary["loss_lines"] / discount_summary["lines"]
    )
    discount_summary["discount_band"] = discount_summary["discount_band"].astype(str)
    discount_summary = discount_summary[
        [
            "discount_band",
            "lines",
            "sales",
            "profit",
            "profit_margin",
            "loss_line_rate",
            "lost_profit",
        ]
    ]

    # 3. priority_segments.csv
    priority_segments = (
        df.groupby(["Customer Segment", "Product Category"], as_index=False)
        .agg(
            lines=("Order ID", "count"),
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            lost_profit=("loss_amount", "sum"),
        )
    )
    priority_segments = priority_segments[priority_segments["lines"] >= 100].copy()
    priority_segments["profit_margin"] = (
        priority_segments["profit"] / priority_segments["sales"]
    )
    priority_segments = (
        priority_segments.sort_values(by="lost_profit", ascending=False)
        .head(5)
        .reset_index(drop=True)
    )
    priority_segments = priority_segments[
        [
            "Customer Segment",
            "Product Category",
            "lines",
            "sales",
            "profit",
            "profit_margin",
            "lost_profit",
        ]
    ]

    # Guardar archivos en submission/
    submission_dir.mkdir(parents=True, exist_ok=True)

    profitability_summary.to_csv(
        submission_dir / "profitability_summary.csv", index=False
    )
    discount_summary.to_csv(
        submission_dir / "discount_summary.csv", index=False
    )
    priority_segments.to_csv(
        submission_dir / "priority_segments.csv", index=False
    )

    return profitability_summary, discount_summary, priority_segments