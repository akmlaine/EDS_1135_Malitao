
import os
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.animation as animation

from analysis.pipeline import (
    load_dataset,
    clean_dataset,
    calculate_cooling_rates
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OUTPUT_DIR = os.path.join(
    BASE_DIR, "outputs", "animations"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)


def prepare_data():
    df = load_dataset()
    df = clean_dataset(df)
    df = calculate_cooling_rates(df)

    # Keep chronological order and reduce frames
    df = df.reset_index(drop=True)

    return df


def create_temperature_animation(df):
    fig, ax = plt.subplots(figsize=(10, 5))

    line, = ax.plot([], [], linewidth=2, marker="o", markersize=3)

    ax.set_xlim(
        df["phenomenonTime"].min(),
        df["phenomenonTime"].max()
    )

    ax.set_ylim(
        df["result"].min() - 2,
        df["result"].max() + 2
    )

    ax.set_title("Animated Effluent Temperature Progression")
    ax.set_xlabel("Sampling Date")
    ax.set_ylabel("Temperature (°C)")
    ax.grid(alpha=0.3)

    def update(frame):
        current = df.iloc[:frame + 1]

        line.set_data(
            current["phenomenonTime"],
            current["result"]
        )

        return line,

    ani = animation.FuncAnimation(
        fig,
        update,
        frames=range(0, len(df), 5),
        interval=100,
        blit=False
    )

    ani.save(
        os.path.join(
            OUTPUT_DIR,
            "temperature_progression.gif"
        ),
        writer="pillow",
        fps=5
    )

    plt.close(fig)


def create_rate_animation(df):
    fig, ax = plt.subplots(figsize=(10, 5))

    colors = {
        "Cooling": "blue",
        "Warming": "red",
        "No Change": "gray"
    }

    ax.set_xlim(
        df["phenomenonTime"].min(),
        df["phenomenonTime"].max()
    )

    rates = df["rate_C_per_day"].dropna()

    ax.set_ylim(
        rates.min() - 2,
        rates.max() + 2
    )

    ax.axhline(0, linestyle="--", color="black")

    ax.set_title("Animated Effluent Cooling and Warming Rates")
    ax.set_xlabel("Sampling Date")
    ax.set_ylabel("Temperature Change Rate (°C/day)")
    ax.grid(alpha=0.3)

    points = ax.scatter([], [], s=20)

    def update(frame):
        current = df.iloc[1:frame + 1]

        point_colors = [
            colors[value]
            for value in current["change_type"]
        ]

        points.set_offsets(
            list(zip(
                current["phenomenonTime"].map(
                    lambda date: date.timestamp()
                ),
                current["rate_C_per_day"]
            ))
        )

        points.set_color(point_colors)

        return points,

    # Use numeric dates for scatter animation
    import matplotlib.dates as mdates

    ax.set_xlim(
        mdates.date2num(df["phenomenonTime"].min()),
        mdates.date2num(df["phenomenonTime"].max())
    )

    ani = animation.FuncAnimation(
        fig,
        update,
        frames=range(2, len(df) + 1, 5),
        interval=100,
        blit=False
    )

    ani.save(
        os.path.join(
            OUTPUT_DIR,
            "cooling_rate_progression.gif"
        ),
        writer="pillow",
        fps=5
    )

    plt.close(fig)


def generate_all_animations():
    df = prepare_data()

    create_temperature_animation(df)
    create_rate_animation(df)

    print("Two data animations generated successfully!")

    print("\nSaved files:")
    print(os.path.join(OUTPUT_DIR, "temperature_progression.gif"))
    print(os.path.join(OUTPUT_DIR, "cooling_rate_progression.gif"))


if __name__ == "__main__":
    generate_all_animations()
