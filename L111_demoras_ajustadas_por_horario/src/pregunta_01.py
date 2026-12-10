from pathlib import Path
import pandas as pd


def pregunta_01() -> tuple[pd.DataFrame, pd.DataFrame]:
    base_dir = Path(__file__).resolve().parents[1]
    data_path = base_dir / "data" / "flights_by_carrier_day_hour.csv.gz"
    submission_dir = base_dir / "submission"

    df = pd.read_csv(data_path, sep=None, engine="python")

    # 1. Tasas nacionales por hora (0 a 23)
    hourly_delay_rates = (
        df.groupby("scheduled_departure_hour", as_index=False)
        .agg(
            operated_flights=("operated_flights", "sum"),
            delayed_departure_15_flights=("delayed_departure_15_flights", "sum"),
        )
        .sort_values("scheduled_departure_hour", ascending=True)
        .reset_index(drop=True)
    )
    hourly_delay_rates["delay_rate"] = (
        hourly_delay_rates["delayed_departure_15_flights"]
        / hourly_delay_rates["operated_flights"]
    )
    hourly_delay_rates = hourly_delay_rates[
        [
            "scheduled_departure_hour",
            "operated_flights",
            "delayed_departure_15_flights",
            "delay_rate",
        ]
    ]

    # 2. Demoras esperadas por aerolínea y hora
    carrier_hour = (
        df.groupby(["reporting_airline", "scheduled_departure_hour"], as_index=False)
        .agg(
            operated_flights=("operated_flights", "sum"),
            delayed_departure_15_flights=("delayed_departure_15_flights", "sum"),
        )
        .merge(
            hourly_delay_rates[["scheduled_departure_hour", "delay_rate"]],
            on="scheduled_departure_hour",
            how="left",
        )
    )
    carrier_hour["expected_delayed_flights"] = (
        carrier_hour["operated_flights"] * carrier_hour["delay_rate"]
    )

    carrier_adjusted_delays = (
        carrier_hour.groupby("reporting_airline", as_index=False)
        .agg(
            operated_flights=("operated_flights", "sum"),
            delayed_departure_15_flights=("delayed_departure_15_flights", "sum"),
            expected_delayed_flights=("expected_delayed_flights", "sum"),
        )
    )

    # Filtrar aerolíneas con al menos 100 000 vuelos operados
    carrier_adjusted_delays = carrier_adjusted_delays[
        carrier_adjusted_delays["operated_flights"] >= 100_000
    ].copy()

    carrier_adjusted_delays["delay_rate"] = (
        carrier_adjusted_delays["delayed_departure_15_flights"]
        / carrier_adjusted_delays["operated_flights"]
    )
    carrier_adjusted_delays["observed_to_expected_ratio"] = (
        carrier_adjusted_delays["delayed_departure_15_flights"]
        / carrier_adjusted_delays["expected_delayed_flights"]
    )

    # Rankings (1 = peor aerolínea, es decir, mayor tasa / mayor razón)
    carrier_adjusted_delays["crude_rank"] = (
        carrier_adjusted_delays["delay_rate"]
        .rank(ascending=False, method="min")
        .astype(int)
    )
    carrier_adjusted_delays["adjusted_rank"] = (
        carrier_adjusted_delays["observed_to_expected_ratio"]
        .rank(ascending=False, method="min")
        .astype(int)
    )

    carrier_adjusted_delays = (
        carrier_adjusted_delays.sort_values("adjusted_rank", ascending=True)
        .reset_index(drop=True)
    )

    carrier_adjusted_delays = carrier_adjusted_delays[
        [
            "reporting_airline",
            "operated_flights",
            "delayed_departure_15_flights",
            "delay_rate",
            "expected_delayed_flights",
            "observed_to_expected_ratio",
            "crude_rank",
            "adjusted_rank",
        ]
    ]

    # Guardar archivos en submission/
    submission_dir.mkdir(parents=True, exist_ok=True)
    hourly_delay_rates.to_csv(
        submission_dir / "hourly_delay_rates.csv", index=False
    )
    carrier_adjusted_delays.to_csv(
        submission_dir / "carrier_adjusted_delays.csv", index=False
    )

    return hourly_delay_rates, carrier_adjusted_delays