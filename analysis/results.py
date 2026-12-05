"""Build a complete set of Corby results before making it visible to readers."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import uuid4

import pandas as pd

from analysis import pipeline
from analysis.findings import build_findings
from analysis.interactive_animations import export_animations
from analysis.visualizations import create_monthly_temperature, create_rate_distribution, create_temperature_trend

OUTPUTS = Path(pipeline.BASE_DIR) / "outputs"
# Matplotlib's pyplot state is shared by threads within a worker.
_refresh_lock = Lock()

TABLE_FILES = {
    "original.csv": "Original source CSV",
    "cleaned.csv": "Cleaned readings and rates",
    "cleaning_summary.csv": "Cleaning summary",
    "statistics.csv": "Descriptive statistics",
    "rate_summary.csv": "Cooling and warming summary",
    "comparison.csv": "Group comparison",
    "outliers.csv": "Outlier assessment",
    "correlation.csv": "Pearson correlations",
    "correlation_counts.csv": "Paired observations per correlation",
    "monthly.csv": "Monthly temperatures",
    "yearly.csv": "Yearly temperatures",
}
GRAPH_FILES = {
    "static": {"temperature_trend.png", "rate_distribution.png", "monthly_temperature.png"},
    "animations": {"temperature_interactive.html", "rate_interactive.html"},
}


def current_results(outputs=OUTPUTS):
    manifest = Path(outputs) / "current.json"
    try:
        return json.loads(manifest.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None


def findings_for_result(result, outputs=OUTPUTS):
    if "findings" in result:
        return result["findings"]
    # Older saved analyses have the same cleaned CSV. Interpret that exact version.
    saved = Path(outputs) / "tables" / result["version"] / "cleaned.csv"
    df = pd.read_csv(saved, parse_dates=["phenomenonTime"])
    return build_findings(df, result)


def refresh_results(source=pipeline.DATASET_PATH, outputs=OUTPUTS):
    outputs = Path(outputs)
    outputs.mkdir(parents=True, exist_ok=True)
    with _refresh_lock, TemporaryDirectory(dir=outputs, prefix=".refresh-") as temp:
        stage = Path(temp)
        tables = stage / "tables"
        for folder in ("tables", "static", "animations"):
            (stage / folder).mkdir()
        try:
            source_bytes = Path(source).read_bytes()
        except FileNotFoundError as error:
            raise ValueError(
                f"The source file {Path(source).name} is missing. Restore the archived CSV "
                "in data/original or run verify_dataset.py to download it again."
            ) from error
        cleaned, cleaning = pipeline.prepare_records(pipeline.load_dataset(BytesIO(source_bytes)))
        df = pipeline.calculate_cooling_rates(cleaned)
        stats = pipeline.calculate_statistics(df)
        summary = pipeline.get_rate_summary(df)
        outliers = pipeline.detect_outliers(df)
        comparison = pipeline.compare_temperature_changes(df)
        correlation = pipeline.calculate_correlation(df)
        paired_counts = pipeline.correlation_sample_sizes(df)
        monthly = pipeline.analyze_monthly_temperature(df)
        yearly = pipeline.analyze_yearly_temperature(df)

        (tables / "original.csv").write_bytes(source_bytes)
        df.to_csv(tables / "cleaned.csv", index=False)
        pd.Series(cleaning, name="count").to_csv(tables / "cleaning_summary.csv", index_label="measure")
        pd.Series(summary, name="value").to_csv(tables / "rate_summary.csv", index_label="measure")
        stats_table = pd.DataFrame.from_dict(stats, orient="index")
        stats_table["unit"] = [pipeline.MEASURES[key][1] for key in stats_table.index]
        stats_table["variance_unit"] = [pipeline.MEASURES[key][2] for key in stats_table.index]
        stats_table["ddof"] = pipeline.SAMPLE_DDOF
        stats_table["variance_denominator"] = stats_table["count"] - pipeline.SAMPLE_DDOF
        stats_table["skewness_method"] = "Adjusted Fisher-Pearson (pandas.Series.skew), unitless"
        for name, table, index in [
            ("statistics", stats_table, "variable"),
            ("outliers", pd.DataFrame(outliers).T, "variable"),
            ("comparison", comparison, "change_type"), ("correlation", correlation, "variable"),
            ("correlation_counts", paired_counts, "variable"),
            ("monthly", monthly, "month"), ("yearly", yearly, "year"),
        ]:
            table.to_csv(tables / f"{name}.csv", index_label=index)

        create_temperature_trend(df, stage / "static")
        create_rate_distribution(df, stage / "static")
        create_monthly_temperature(df, stage / "static")
        export_animations(df, stage / "animations")

        # Pin links to output content. Identical refreshes reuse the same files.
        digest = sha256()
        for path in sorted(stage.glob("*/*")):
            digest.update(path.name.encode() + b"\0" + sha256(path.read_bytes()).digest())
        version = digest.hexdigest()
        for category in ("tables", "static", "animations"):
            parent = outputs / category
            parent.mkdir(exist_ok=True)
            destination = parent / version
            if not destination.exists():
                try:
                    (stage / category).rename(destination)
                except OSError:
                    # Another worker may have published these identical files first.
                    if not destination.is_dir():
                        raise

        preview = df.head(8)[["phenomenonTime", "result", "interval_days", "rate_C_per_day", "change_type"]].copy()
        preview["phenomenonTime"] = preview["phenomenonTime"].dt.strftime("%Y-%m-%d %H:%M")
        result = dict(
            version=version, refreshed=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            source_file=Path(source).name, filter_fields=pipeline.FILTER_FIELDS,
            start=pipeline.START_DATE, end=pipeline.END_DATE,
            first=df["phenomenonTime"].iloc[0].date().isoformat(),
            last=df["phenomenonTime"].iloc[-1].date().isoformat(),
            preview=preview.to_dict("records"), cleaning=cleaning,
            statistics=stats, rate_summary=summary, outliers=outliers,
            comparison=comparison.to_dict("index"), correlation=correlation.to_dict("index"),
            correlation_counts=paired_counts.to_dict("index"),
            monthly=monthly.to_dict("index"), yearly=yearly.to_dict("index"),
        )
        result["findings"] = build_findings(df, result)
        # Pandas serializes undefined statistics as JSON null.
        manifest = stage / "current.json"
        manifest.write_text(pd.Series(result).to_json(double_precision=15, force_ascii=False), encoding="utf-8")
        manifest.replace(outputs / "current.json")
