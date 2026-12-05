
import os
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_PATH = os.path.join(BASE_DIR, "data", "original", "Corby_Final_Effluent_Temperature.csv")
START_DATE = "2000-01-07"
END_DATE = "2026-10-27"
FILTER_FIELDS = {
    "samplingPoint.notation": "AN-CORBY",
    "sampleMaterialType": "FINAL SEWAGE EFFLUENT",
    "determinand.prefLabel": "Temperature of Water",
    "unit": "CELSIUS",
}


# Display name, measurement unit, and squared unit for sample variance.
MEASURES = {
    "result": ("Temperature", "°C", "°C²"),
    "interval_days": ("Elapsed time", "days", "days²"),
    "temperature_change": ("Temperature change", "°C", "°C²"),
    "rate_C_per_day": ("Temperature-change rate", "°C/day", "(°C/day)²"),
}
SAMPLE_DDOF = 1


def load_dataset(path=DATASET_PATH):
    try:
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError as error:
        raise ValueError("The source CSV is empty. Restore the Corby download and try again.") from error


def require_columns(df, required):
    absent = sorted(set(required) - set(df.columns))
    if absent:
        raise ValueError("Missing required columns: " + ", ".join(absent))


def prepare_records(raw):
    required = ["id", "phenomenonTime", "result", *FILTER_FIELDS]
    require_columns(raw, required)

    df = raw.copy()
    for field in required:
        df[field] = df[field].astype("string").str.strip().replace("", pd.NA)
    missing = df[required].isna().any(axis=1)
    times = pd.to_datetime(df["phenomenonTime"], format="ISO8601", errors="coerce", utc=True).dt.tz_localize(None)
    temps = pd.to_numeric(df["result"], errors="coerce")
    temps = temps.where(np.isfinite(temps))
    bad_time = df["phenomenonTime"].notna() & times.isna()
    bad_temp = df["result"].notna() & temps.isna()
    invalid = ~missing & (bad_time | bad_temp)
    report = {
        "Input rows": len(df),
        "Timestamps converted": int(times.notna().sum()),
        "Temperatures converted": int(temps.notna().sum()),
        "Timestamp conversion failures": int(bad_time.sum()),
        "Temperature conversion failures": int(bad_temp.sum()),
        "Missing required cells": int(df[required].isna().sum().sum()),
        "Missing required values (rows excluded)": int(missing.sum()),
        "Failed conversions (additional rows excluded)": int(invalid.sum()),
    }
    df["phenomenonTime"] = times
    df["result"] = temps.astype(float)
    df = df.loc[~missing & ~invalid]
    keep = df["phenomenonTime"].dt.normalize().between(START_DATE, END_DATE)
    for field, value in FILTER_FIELDS.items():
        keep &= df[field].eq(value)
    report["Outside study filter (rows excluded)"] = int((~keep).sum())
    df = df.loc[keep]
    duplicates = df.duplicated()
    report["Exact duplicates removed"] = int(duplicates.sum())
    df = df.loc[~duplicates]
    conflicts = df["id"].duplicated(keep=False)
    report["Conflicting record IDs (rows excluded)"] = int(conflicts.sum())
    df = df.loc[~conflicts]
    tied = df["phenomenonTime"].duplicated(keep=False)
    report["Ambiguous sampling times (rows excluded)"] = int(tied.sum())
    df = df.loc[~tied].sort_values("phenomenonTime").reset_index(drop=True)
    report["Total rows excluded"] = len(raw) - len(df)
    report["Retained readings"] = len(df)
    if df.empty:
        raise ValueError("No usable readings remain. Check the AN-CORBY outlet, final effluent, Celsius unit, study dates and cleaning exclusions.")
    if len(df) == 1:
        raise ValueError("Only one usable reading remains. A temperature-change rate needs two readings at distinct sampling times.")
    return df, report


def clean_dataset(df):
    cleaned, _ = prepare_records(df)
    return cleaned


def calculate_cooling_rates(df):
    require_columns(df, ["phenomenonTime", "result", *FILTER_FIELDS])
    for field, expected in FILTER_FIELDS.items():
        if not df[field].eq(expected).fillna(False).all():
            raise ValueError(f"Cannot pair these observations. Every {field} must be {expected}.")
    if len(df) < 2:
        raise ValueError("At least two cleaned readings are required to calculate an interval.")
    df = df.copy()

    df["interval_days"] = (
        df["phenomenonTime"].diff().dt.total_seconds()
        / 86400
    )

    elapsed = df["interval_days"].iloc[1:]
    if df["phenomenonTime"].isna().any() or not elapsed.gt(0).all():
        raise ValueError("Elapsed time must be positive. Check for missing, repeated or out-of-order sampling times.")
    df["temperature_change"] = df["result"].diff()

    df["rate_C_per_day"] = (
        df["temperature_change"] / df["interval_days"]
    )

    df["change_type"] = np.select(
        [
            df["rate_C_per_day"] < 0,
            df["rate_C_per_day"] > 0
        ],
        ["Cooling", "Warming"],
        default="No Change"
    )

    df.loc[df["rate_C_per_day"].isna(), "change_type"] = pd.NA
    return df


def calculate_statistics(df):
    statistics = {}
    for column in MEASURES:
        series = df[column].dropna()
        values = series.to_numpy(dtype=float)
        n = values.size
        statistics[column] = {
            "count": n,
            "mean": float(np.mean(values)) if n else None,
            "median": float(np.median(values)) if n else None,
            "standard_deviation": float(np.std(values, ddof=SAMPLE_DDOF)) if n > SAMPLE_DDOF else None,
            "variance": float(np.var(values, ddof=SAMPLE_DDOF)) if n > SAMPLE_DDOF else None,
            "minimum": float(np.min(values)) if n else None,
            "maximum": float(np.max(values)) if n else None,
            "range": float(np.ptp(values)) if n else None,
            "skewness": float(series.skew()) if n >= 3 and series.nunique() > 1 else None,
        }
    return statistics


def compare_temperature_changes(df):
    intervals = df.dropna(subset=["rate_C_per_day"])
    comparison = intervals.groupby("change_type").agg(
        observations=("rate_C_per_day", "count"),
        average_rate=("rate_C_per_day", np.mean),
        average_temperature=("result", np.mean)
    )

    return comparison.round(3)


def detect_outliers(df):
    results = {}

    for column in ["result", "rate_C_per_day"]:
        values = df[column].dropna()

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        results[column] = {
            "lower_limit": float(lower),
            "upper_limit": float(upper),
            "outlier_count": int(
                ((values < lower) | (values > upper)).sum()
            )
        }

    return results


def analyze_monthly_temperature(df):
    data = df.copy()
    data["month"] = data["phenomenonTime"].dt.month

    return data.groupby("month")["result"].agg(
        ["count", np.mean, "min", "max"]
    ).round(2)


def analyze_yearly_temperature(df):
    data = df.copy()
    data["year"] = data["phenomenonTime"].dt.year

    return data.groupby("year")["result"].agg(
        ["count", np.mean, "min", "max"]
    ).round(2)


def get_rate_summary(df):
    rates = df["rate_C_per_day"].dropna()

    return {
        "cooling_intervals": int((rates < 0).sum()),
        "warming_intervals": int((rates > 0).sum()),
        "unchanged_intervals": int((rates == 0).sum()),
        "average_cooling_rate": float(np.mean(rates[rates < 0].to_numpy()))
        if (rates < 0).any() else None,
        "average_warming_rate": float(np.mean(rates[rates > 0].to_numpy()))
        if (rates > 0).any() else None
    }

def calculate_correlation(df):
    return df[list(MEASURES)].corr(method="pearson", min_periods=2).round(3)


def correlation_sample_sizes(df):
    present = df[list(MEASURES)].notna().astype(int)
    return present.T.dot(present)
