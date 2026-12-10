from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def build_cohort_analysis() -> pd.DataFrame:
    base_dir = Path(__file__).resolve().parents[1]
    data_path = base_dir / "data" / "sales.csv.gz"
    submission_dir = base_dir / "submission"

    df = pd.read_csv(data_path, sep=None, engine="python")
    df["OrderDate"] = pd.to_datetime(df["OrderDate"])

    # Periodo mensual de cada compra
    df["order_period"] = df["OrderDate"].dt.to_period("M")

    # Mes de primera compra por cliente
    df["cohort_period"] = df.groupby("CustomerID")["order_period"].transform("min")
    df["cohort_month"] = df["cohort_period"].astype(str)

    # Meses transcurridos desde cohort_month
    df["period_index"] = (
        (df["order_period"].dt.year - df["cohort_period"].dt.year) * 12
        + (df["order_period"].dt.month - df["cohort_period"].dt.month)
    ).astype(int)

    # Clientes activos por cohorte y período observado
    cohort_retention = (
        df.groupby(["cohort_month", "period_index"], as_index=False)
        .agg(active_customers=("CustomerID", "nunique"))
        .sort_values(["cohort_month", "period_index"], ascending=[True, True])
        .reset_index(drop=True)
    )

    # Tamaño de cada cohorte (active_customers en period_index == 0)
    cohort_sizes = (
        cohort_retention[cohort_retention["period_index"] == 0]
        .set_index("cohort_month")["active_customers"]
    )
    cohort_retention["cohort_size"] = (
        cohort_retention["cohort_month"].map(cohort_sizes).astype(int)
    )
    cohort_retention["retention_rate"] = (
        cohort_retention["active_customers"] / cohort_retention["cohort_size"]
    )

    cohort_retention = cohort_retention[
        [
            "cohort_month",
            "period_index",
            "active_customers",
            "cohort_size",
            "retention_rate",
        ]
    ]

    # Guardar archivos en submission/
    submission_dir.mkdir(parents=True, exist_ok=True)
    cohort_retention.to_csv(
        submission_dir / "cohort_retention.csv", index=False
    )

    # Construir matriz para heatmap (en porcentajes, dejando vacíos los períodos no observados)
    pivot = cohort_retention.pivot(
        index="cohort_month", columns="period_index", values="retention_rate"
    ) * 100.0

    # Asegurar que todas las columnas desde 0 hasta max(period_index) estén presentes
    all_periods = list(range(int(pivot.columns.min()), int(pivot.columns.max()) + 1))
    pivot = pivot.reindex(columns=all_periods)

    masked_data = np.ma.masked_invalid(pivot.to_numpy(dtype=float))
    cmap = plt.get_cmap("Blues").copy()
    cmap.set_bad(color="white")

    n_rows, n_cols = pivot.shape
    fig_width = max(10, n_cols * 0.9)
    fig_height = max(6, n_rows * 0.5)
    fig, ax = plt.subplots(figsize=(fig_width, fig_height))

    im = ax.imshow(masked_data, aspect="auto", cmap=cmap, vmin=0, vmax=100)

    ax.set_xticks(range(n_cols))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels(pivot.index)

    ax.set_xlabel("Period Index (Months since first purchase)")
    ax.set_ylabel("Cohort Month")
    ax.set_title("Customer Cohort Retention (%)")

    for i in range(n_rows):
        for j in range(n_cols):
            val = pivot.iat[i, j]
            if pd.notna(val):
                text_color = "white" if val > 55 else "black"
                ax.text(
                    j,
                    i,
                    f"{val:.1f}%",
                    ha="center",
                    va="center",
                    color=text_color,
                    fontsize=8,
                )

    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("Retention Rate (%)")

    fig.tight_layout()
    fig.savefig(submission_dir / "cohort_retention_heatmap.png", dpi=150)
    plt.close(fig)

    return cohort_retention