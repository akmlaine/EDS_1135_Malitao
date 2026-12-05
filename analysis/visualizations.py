
import os
from calendar import month_abbr
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.dates import AutoDateLocator, ConciseDateFormatter
from matplotlib.ticker import MaxNLocator
import numpy as np

from analysis.pipeline import (
    load_dataset,
    clean_dataset,
    calculate_cooling_rates
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OUTPUT_DIR = os.path.join(
    BASE_DIR, "outputs", "static"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)


def prepare_data():
    df = load_dataset()
    df = clean_dataset(df)
    df = calculate_cooling_rates(df)
    return df


NAVY = "#183650"
TEAL = "#197b7b"
VIOLET = "#76619c"
SLATE = "#62768a"


def chart_canvas(title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(9, 4.1), layout="constrained")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dce6ea", linewidth=0.8)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(colors="#415569", length=0, pad=6, labelsize=10)
    ax.set_title(title, loc="left", fontsize=16, fontweight="bold", color=NAVY, pad=14)
    ax.set_xlabel(xlabel, color=NAVY, labelpad=8)
    ax.set_ylabel(ylabel, color=NAVY, labelpad=8)
    return fig, ax


def save_chart(fig, output_dir, filename):
    try:
        fig.savefig(os.path.join(output_dir, filename), dpi=220, facecolor="white")
    finally:
        plt.close(fig)


def create_temperature_trend(df, output_dir=OUTPUT_DIR):
    dates, temperatures = df["phenomenonTime"], df["result"]
    fig, ax = chart_canvas("Corby outlet temperature", "Sampling date", "Temperature (°C)")
    ax.plot(dates, temperatures, color=TEAL, linewidth=0.85, marker=".", markersize=2.8)
    for index, marker, label in [(temperatures.idxmin(), "v", "Lowest"),
                                 (temperatures.idxmax(), "^", "Highest")]:
        ax.scatter(dates.loc[index], temperatures.loc[index], marker=marker, s=52, color=NAVY,
                   edgecolor="white", linewidth=0.8, zorder=3, label=f"{label}  {temperatures.loc[index]:.2f} °C")
    locator = AutoDateLocator(minticks=3, maxticks=8)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(ConciseDateFormatter(locator))
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.015), ncols=2, frameon=True,
              edgecolor="none", fontsize=9, labelcolor=NAVY)
    ax.margins(x=.015, y=.2)
    save_chart(fig, output_dir, "temperature_trend.png")


def create_rate_distribution(df, output_dir=OUTPUT_DIR):
    rates = df["rate_C_per_day"].dropna()
    fig, ax = chart_canvas("Change between consecutive visits", "Temperature change rate (°C/day)", "Intervals (count)")
    # All groups use the same edges so a bin crossing zero retains each direction.
    edges = np.histogram_bin_edges(rates, bins=30)
    ax.hist([rates[rates < 0], rates[rates == 0], rates[rates > 0]], bins=edges,
            stacked=True, color=[TEAL, SLATE, VIOLET], label=["Cooling", "Unchanged", "Warming"])
    ax.axvline(0, color=NAVY, linestyle=":", linewidth=1.2)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    ax.legend(loc="upper right", ncols=3, frameon=False, fontsize=9, labelcolor=NAVY)
    central = rates[rates.between(-1, 1)]
    if len(central) and (len(central) < len(rates)):
        panels = fig.add_gridspec(1, 2, width_ratios=[2.2, 1])
        ax.set_subplotspec(panels[0])
        detail = fig.add_subplot(panels[1])
        detail.set_facecolor("#f3f8f7")
        detail.hist([central[central < 0], central[central == 0], central[central > 0]],
                    bins=np.linspace(-1, 1, 21), stacked=True, color=[TEAL, SLATE, VIOLET])
        detail.set_title(f"Within ±1 °C/day  ·  {len(central)} intervals", loc="left",
                         color=NAVY, fontsize=9, fontweight="bold", pad=5)
        detail.set_xlim(-1, 1)
        detail.set_xlabel("Rate (°C/day)", color=NAVY)
        detail.set_xticks([-1, 0, 1])
        detail.yaxis.set_major_locator(MaxNLocator(nbins=3, integer=True))
        detail.tick_params(length=0, colors=SLATE, labelsize=8, pad=3)
        for spine in detail.spines.values():
            spine.set_color("#cbdedc")
    save_chart(fig, output_dir, "rate_distribution.png")


def create_monthly_temperature(df, output_dir=OUTPUT_DIR):
    months, readings = zip(*df.groupby(df["phenomenonTime"].dt.month)["result"])
    fig, ax = chart_canvas("Seasonal spread at the outlet", "Sampling month (all study years)", "Temperature (°C)")
    ax.boxplot(readings, positions=months, manage_ticks=False, widths=.65, whis=1.5, patch_artist=True,
               boxprops=dict(facecolor="#c4e6e0", edgecolor=TEAL), medianprops=dict(color=NAVY, linewidth=2.2),
               whiskerprops=dict(color=TEAL), capprops=dict(color=TEAL),
               flierprops=dict(marker="o", markersize=4, markeredgecolor=VIOLET, markerfacecolor="white"))
    ax.set_xticks(range(1, 13), month_abbr[1:])
    ax.set_xlim(.45, 12.55)
    save_chart(fig, output_dir, "monthly_temperature.png")


def generate_all_graphs():
    df = prepare_data()

    create_temperature_trend(df)
    create_rate_distribution(df)
    create_monthly_temperature(df)

    print("Three static graphs generated successfully!")

    print("\nSaved files:")
    print(os.path.join(OUTPUT_DIR, "temperature_trend.png"))
    print(os.path.join(OUTPUT_DIR, "rate_distribution.png"))
    print(os.path.join(OUTPUT_DIR, "monthly_temperature.png"))


if __name__ == "__main__":
    generate_all_graphs()
