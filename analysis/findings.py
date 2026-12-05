"""Interpret the observations used in one published Corby analysis."""
from calendar import month_name

import pandas as pd


def period_comparison(table, period, measure):
    """Compare the observed extremes, including single-period and tied results."""
    named = [
        (month_name[int(key)] if period == "month" else str(key), value)
        for key, value in table.items()
    ]
    low_label, low = min(named, key=lambda pair: pair[1])
    high_label, high = max(named, key=lambda pair: pair[1])
    if len(named) == 1:
        return f"Only {low_label} is represented. Its {measure} was {low:.2f} °C."
    if low == high:
        return f"All observed {period}s had the same {measure} at the reported precision ({low:.2f} °C)."
    return f"The {measure} ranged from {low:.2f} °C in {low_label} to {high:.2f} °C in {high_label}."


def correlation_finding(r, n):
    if pd.isna(r):
        reason = "Pearson r needs at least two complete pairs." if n < 2 else "At least one quantity is constant across the pairs."
        return f"The correlation between elapsed time and signed rate is undefined (n = {n}). {reason}"
    if r == 0:
        return f"Elapsed time and signed rate showed no linear association at the reported precision (r = 0.000, n = {n})."
    magnitude = abs(r)
    strength = "weak" if magnitude < 0.3 else "moderate" if magnitude < 0.7 else "strong"
    direction = "positive" if r > 0 else "negative"
    return f"Elapsed time and signed rate showed a {strength} {direction} linear association (r = {r:+.3f}, n = {n})."


def build_findings(df, result):
    rates = df.dropna(subset=["rate_C_per_day"])
    n = len(rates)
    summary = result["rate_summary"]
    cool, warm = summary["cooling_intervals"], summary["warming_intervals"]
    difference = abs(cool - warm)
    if cool + warm == 0:
        frequency = "Every interval ended at the same temperature as the preceding visit."
    elif difference == 0:
        frequency = f"Cooling and warming occurred equally often ({cool} intervals each)."
    elif min(cool, warm) > 0 and difference / (cool + warm) <= 0.05:
        frequency = f"Cooling and warming occurred almost equally often ({cool} cooling and {warm} warming intervals)."
    else:
        more_frequent = "Cooling" if cool > warm else "Warming"
        frequency = f"{more_frequent} occurred more often ({cool} cooling and {warm} warming intervals)."

    temp = df["result"]
    temp_q1, temp_q3 = temp.quantile([0.25, 0.75])
    q1, q3 = rates["rate_C_per_day"].quantile([0.25, 0.75])
    skew = result["statistics"]["rate_C_per_day"]["skewness"]
    if pd.isna(skew):
        shape = "Skewness needs at least three rates with variation."
    elif abs(skew) < 0.1:
        shape = f"Skewness was close to zero ({skew:.2f})."
    else:
        tail = "positive" if skew > 0 else "negative"
        shape = f"Skewness was {skew:+.2f}, with a longer tail on the {tail} side."

    short = rates.loc[rates["interval_days"].idxmin()]
    minutes = short["interval_days"] * 1440
    gap = f"{minutes:.3g} minutes" if minutes < 60 else f"{short['interval_days']:.3g} days"
    long = rates.loc[rates["interval_days"].idxmax()]
    long_start = df["phenomenonTime"].shift().loc[long.name]
    medians = df.groupby(df["phenomenonTime"].dt.month)["result"].median()
    flagged = result["outliers"]["rate_C_per_day"]["outlier_count"]
    flagged_temperatures = result["outliers"]["result"]["outlier_count"]
    return {
        "frequency": frequency,
        "temperature_middle": f"The middle half of readings lay between {temp_q1:.2f} and {temp_q3:.2f} °C.",
        "temperature_trend": f"The lowest sampled temperature was {temp.min():.2f} °C on {df.loc[temp.idxmin(), 'phenomenonTime']:%d %b %Y}. The highest was {temp.max():.2f} °C on {df.loc[temp.idxmax(), 'phenomenonTime']:%d %b %Y}.",
        "histogram": f"The middle half of rates lay between {q1:+.3f} and {q3:+.3f} °C/day (IQR {q3 - q1:.3f} °C/day). {shape}",
        "monthly_box": period_comparison(medians, "month", "median temperature"),
        "monthly_mean": period_comparison({k: v["mean"] for k, v in result["monthly"].items()}, "month", "sample mean"),
        "yearly_mean": period_comparison({k: v["mean"] for k, v in result["yearly"].items()}, "year", "sample mean"),
        "temperature_playback": f"The longest gap between visits was {long['interval_days']:.2f} days, from {long_start:%d %b %Y} to {long['phenomenonTime']:%d %b %Y}. The archive contains no retained readings between those visits.",
        "rate_playback": f"For the interval ending {short['phenomenonTime']:%d %b %Y}, a change of {short['temperature_change']:+.2f} °C over {gap} gave {short['rate_C_per_day']:+.3f} °C/day. For a given temperature difference, a shorter gap magnifies the per-day rate.",
        "outliers": f"The IQR rule flagged {flagged_temperatures} of {len(df)} temperatures and {flagged} of {n} interval rates ({100 * flagged / n:.1f}% of rates). Review the paired temperatures and time gap when investigating a flagged rate.",
        "correlation": correlation_finding(result["correlation"]["interval_days"]["rate_C_per_day"], n),
    }
