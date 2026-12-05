
import os
from calendar import month_abbr
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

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


def create_temperature_trend(df, output_dir=OUTPUT_DIR):
    plt.figure(figsize=(12, 5))

    plt.plot(
        df["phenomenonTime"],
        df["result"],
        marker=".",
        markersize=3,
        linewidth=1
    )

    plt.title("Corby Final Effluent Temperature Over Time")
    plt.xlabel("Sampling Date")
    plt.ylabel("Temperature (°C)")
    plt.grid(alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        os.path.join(output_dir, "temperature_trend.png"),
        dpi=300
    )
    plt.close()


def create_rate_distribution(df, output_dir=OUTPUT_DIR):
    rates = df["rate_C_per_day"].dropna()

    plt.figure(figsize=(10, 5))

    plt.hist(
        rates,
        bins=30,
        edgecolor="black"
    )

    plt.axvline(
        0,
        linestyle="--",
        linewidth=1.5,
        label="No temperature change"
    )

    plt.title("Distribution of Effluent Temperature Change Rates")
    plt.xlabel("Temperature Change Rate (°C/day)")
    plt.ylabel("Frequency")
    plt.legend()
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        os.path.join(output_dir, "rate_distribution.png"),
        dpi=300
    )
    plt.close()


def create_monthly_temperature(df, output_dir=OUTPUT_DIR):
    grouped = df.groupby(df["phenomenonTime"].dt.month)["result"]
    months, readings = zip(*grouped)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.boxplot(readings, positions=months, manage_ticks=False, widths=0.62,
               whis=1.5, patch_artist=True, boxprops=dict(facecolor="#bce2eb"),
               medianprops=dict(color="#104866", linewidth=2))
    ax.set_xticks(range(1, 13), month_abbr[1:])
    ax.set(xlim=(0.5, 12.5), title="Corby Final Effluent Temperature by Calendar Month",
           xlabel="Sampling month (all study years)", ylabel="Temperature (°C)")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "monthly_temperature.png"), dpi=300)
    plt.close(fig)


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
