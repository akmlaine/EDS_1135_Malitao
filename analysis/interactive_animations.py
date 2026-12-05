from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
import plotly.graph_objects as go

from analysis.pipeline import BASE_DIR, START_DATE, END_DATE, calculate_cooling_rates, clean_dataset, load_dataset


FRAME_SIZE = 20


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
            return [go.Scatter(x=rows["phenomenonTime"].tolist(), y=rows[column].tolist(), mode="lines+markers",
                               name="Water temperature", marker=dict(size=5), line=dict(color="#197b7b", width=1.7),
                               hovertemplate="%{x|%d %b %Y}<br>%{y:.2f} °C<extra></extra>")]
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
    for start in range(0, len(values), FRAME_SIZE):
        rows = values.iloc[:start + FRAME_SIZE]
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
    environment = Environment(loader=FileSystemLoader(Path(__file__).parent), autoescape=select_autoescape(["html"]))
    player = environment.get_template("playback.html")
    for column, title, unit, filename in [
        ("result", "Effluent Temperature Progression", "Temperature (°C)", "temperature_interactive.html"),
        ("rate_C_per_day", "Temperature Change Rate Progression", "Temperature change (°C/day)", "rate_interactive.html"),
    ]:
        fig = build_animation(df, column, title, unit)
        # The exported document supplies native, keyboard-operable playback controls.
        fig.layout.updatemenus = ()
        fig.layout.sliders = ()
        fig.layout.title = None
        fig.update_layout(margin=dict(t=48 if column == "rate_C_per_day" else 16, b=52, l=64, r=18),
                          legend=dict(xanchor="left", font=dict(size=11), itemclick=False, itemdoubleclick=False))
        fig.update_xaxes(nticks=6, automargin=True)
        fig.update_yaxes(automargin=True)
        div_id = Path(filename).stem
        plot = fig.to_html(full_html=False, include_plotlyjs=True, auto_play=False, div_id=div_id,
                           config=dict(responsive=True, displayModeBar=False, scrollZoom=False),
                           post_script="window.startPlayback();")
        html = player.render(title=title, plot=plot, dates=[f.name for f in fig.frames],
                             total=int(df[column].count()), frame_size=FRAME_SIZE, div_id=div_id,
                             noun="intervals" if column == "rate_C_per_day" else "readings")
        (Path(directory) / filename).write_text(html, encoding="utf-8")


if __name__ == "__main__":
    data = calculate_cooling_rates(clean_dataset(load_dataset()))
    export_animations(data, Path(BASE_DIR) / "outputs" / "animations")
