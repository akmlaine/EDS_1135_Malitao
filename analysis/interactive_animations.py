from pathlib import Path

import plotly.graph_objects as go

from analysis.pipeline import BASE_DIR, START_DATE, END_DATE, calculate_cooling_rates, clean_dataset, load_dataset


def build_animation(df, column, title, unit):
    values = df.dropna(subset=[column])
    rate_chart = column == "rate_C_per_day"
    groups = [
        ("Cooling", "Cooling", "#197b7b", "triangle-down"),
        ("Warming", "Warming", "#76619c", "triangle-up"),
        ("No Change", "Unchanged", "#62768a", "diamond"),
    ]

    def frame_traces(rows):
        if not rate_chart:
            return [go.Scatter(x=rows["phenomenonTime"], y=rows[column], mode="lines+markers",
                               marker=dict(size=4), line=dict(color="#197b7b"))]
        traces = []
        for key, label, color, symbol in groups:
            group = rows.loc[rows["change_type"] == key]
            # A null point keeps the legend entry visible before the first observation.
            traces.append(go.Scatter(
                x=group["phenomenonTime"].tolist() or [None], y=group[column].tolist() or [None],
                name=label, mode="markers", showlegend=True,
                marker=dict(color=color, symbol=symbol, size=7),
                hovertemplate="%{x}<br>%{y:.3f} °C/day<extra>%{fullData.name}</extra>",
            ))
        return traces

    frames = []
    for start in range(0, len(values), 20):
        rows = values.iloc[:start + 20]
        label = rows["phenomenonTime"].iloc[-1].isoformat(sep=" ")
        frames.append(go.Frame(name=label, data=frame_traces(rows)))

    playback = dict(frame=dict(duration=500, redraw=True), transition=dict(duration=0), fromcurrent=True)
    jump = dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))
    fig = go.Figure(data=frames[0].data, frames=frames)
    fig.update_layout(
        title=dict(text=title, subtitle=dict(text="Each frame adds up to 20 consecutive " +
                   ("intervals." if rate_chart else "temperature readings."))),
        template="plotly_white", font=dict(family="Arial, sans-serif", size=13, color="#183650"),
        plot_bgcolor="#f7fafb", hoverlabel=dict(bgcolor="#183650", font_color="white"),
        legend=dict(orientation="h", y=1.01, x=0, yanchor="bottom"),
        xaxis=dict(title="Sampling date", gridcolor="#e0eaed", type="date", autorange=False,
                   range=[START_DATE, END_DATE + " 23:59:59.999"]),
        yaxis=dict(title=unit, gridcolor="#d6e2e8", zerolinecolor="#8296a7", range=[float(values[column].min()) - 1, float(values[column].max()) + 1]),
        updatemenus=[dict(type="buttons", direction="left", y=-0.25, buttons=[
            dict(label="Play", method="animate", args=[None, playback]),
            dict(label="Pause", method="animate", args=[[None], jump]),
        ])],
        sliders=[dict(currentvalue=dict(prefix="Through "), steps=[
            dict(label=f.name, method="animate", args=[[f.name], jump]) for f in frames
        ])], margin=dict(t=125, b=130, l=60, r=25),
    )
    return fig


def export_animations(df, directory):
    for column, title, unit, filename in [
        ("result", "Effluent Temperature Progression", "Temperature (°C)", "temperature_interactive.html"),
        ("rate_C_per_day", "Temperature Change Rate Progression", "Temperature change (°C/day)", "rate_interactive.html"),
    ]:
        fig = build_animation(df, column, title, unit)
        fig.write_html(Path(directory) / filename, include_plotlyjs=True, auto_play=False, div_id=Path(filename).stem)


if __name__ == "__main__":
    data = calculate_cooling_rates(clean_dataset(load_dataset()))
    export_animations(data, Path(BASE_DIR) / "outputs" / "animations")
