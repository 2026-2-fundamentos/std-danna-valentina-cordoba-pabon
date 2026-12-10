from pathlib import Path
import numpy as np
import pandas as pd


def _load_channel(path: Path, channel_name: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=None, engine="python")
    df = df.drop_duplicates().copy()
    df["channel"] = channel_name
    return df


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    base_dir = Path(__file__).resolve().parents[1]
    data_dir = base_dir / "data"
    submission_dir = base_dir / "submission"

    letter_df = _load_channel(
        data_dir / "historical_requests_letter.csv.gz", "letter"
    )
    web_df = _load_channel(
        data_dir / "historical_requests_web.csv.gz", "web"
    )

    df = pd.concat([letter_df, web_df], ignore_index=True)

    df["in_dt"] = pd.to_datetime(df["in_date"])
    df["out_dt"] = pd.to_datetime(df["out_date"], errors="coerce")

    df["is_answered"] = df["out_dt"].notna()
    df["is_pending"] = ~df["is_answered"]

    # Cálculo vectorizado de días calendario y días hábiles para solicitudes respondidas
    df["calendar_days"] = np.nan
    df["business_days"] = np.nan

    answered_mask = df["is_answered"]
    in_ans = df.loc[answered_mask, "in_dt"]
    out_ans = df.loc[answered_mask, "out_dt"]

    df.loc[answered_mask, "calendar_days"] = (out_ans - in_ans).dt.days

    # Días de lunes a viernes posteriores a in_date hasta out_date incluida:
    # np.busday_count(A, B) cuenta días hábiles en [A, B), por lo que
    # [in_date + 1 día, out_date + 1 día) equivale a (in_date, out_date].
    start_dates = (in_ans + pd.Timedelta(days=1)).values.astype("datetime64[D]")
    end_dates = (out_ans + pd.Timedelta(days=1)).values.astype("datetime64[D]")
    df.loc[answered_mask, "business_days"] = np.busday_count(start_dates, end_dates)

    df["is_on_time"] = df["is_answered"] & (df["business_days"] <= 15)
    df["year"] = df["in_dt"].dt.year.astype(int)

    # 1. channel_summary.csv
    channel_summary = (
        df.groupby("channel", as_index=False)
        .agg(
            requests=("channel", "count"),
            answered=("is_answered", "sum"),
            pending=("is_pending", "sum"),
            median_business_days=("business_days", "median"),
            on_time_count=("is_on_time", "sum"),
        )
        .sort_values("channel", ascending=True)
        .reset_index(drop=True)
    )
    channel_summary["on_time_rate"] = (
        channel_summary["on_time_count"] / channel_summary["requests"]
    )
    channel_summary = channel_summary[
        [
            "channel",
            "requests",
            "answered",
            "pending",
            "median_business_days",
            "on_time_rate",
        ]
    ]

    # 2. yearly_summary.csv
    yearly_summary = (
        df.groupby(["year", "channel"], as_index=False)
        .agg(
            requests=("channel", "count"),
            pending=("is_pending", "sum"),
            on_time_count=("is_on_time", "sum"),
        )
        .sort_values(["year", "channel"], ascending=[True, True])
        .reset_index(drop=True)
    )
    yearly_summary["on_time_rate"] = (
        yearly_summary["on_time_count"] / yearly_summary["requests"]
    )
    yearly_summary = yearly_summary[
        [
            "year",
            "channel",
            "requests",
            "pending",
            "on_time_rate",
        ]
    ]

    # 3. entry_day_summary.csv (lunes a domingo)
    day_order_map = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
        "lunes": 0,
        "martes": 1,
        "miércoles": 2,
        "miercoles": 2,
        "jueves": 3,
        "viernes": 4,
        "sábado": 5,
        "sabado": 5,
        "domingo": 6,
    }

    entry_day_summary = (
        df.groupby("day_name", as_index=False)
        .agg(
            requests=("day_name", "count"),
            median_calendar_days=("calendar_days", "median"),
            median_business_days=("business_days", "median"),
        )
    )
    entry_day_summary["_day_order"] = (
        entry_day_summary["day_name"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(day_order_map)
    )
    entry_day_summary = (
        entry_day_summary.sort_values("_day_order", ascending=True)
        .drop(columns=["_day_order"])
        .reset_index(drop=True)
    )
    entry_day_summary = entry_day_summary[
        [
            "day_name",
            "requests",
            "median_calendar_days",
            "median_business_days",
        ]
    ]

    # Guardar archivos en submission/
    submission_dir.mkdir(parents=True, exist_ok=True)
    channel_summary.to_csv(submission_dir / "channel_summary.csv", index=False)
    yearly_summary.to_csv(submission_dir / "yearly_summary.csv", index=False)
    entry_day_summary.to_csv(submission_dir / "entry_day_summary.csv", index=False)

    return channel_summary, yearly_summary, entry_day_summary