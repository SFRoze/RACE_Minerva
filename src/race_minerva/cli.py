from __future__ import annotations
from pathlib import Path
from typing import Optional

import typer

from .data.ingest import load_session_from_folder
from .features.engineering import build_feature_table
from .models.baselines import fit_linear_pace
from .strategy.simulator import SimulationConfig, StintPlan, simulate_strategy

app = typer.Typer(help="RACE Minerva CLI")

DEFAULT_OUTPUTS_DIR = Path("outputs")

try:
    # Optional FastF1 adapter
    from .data.fastf1_adapter import (
        fetch_f1_session,
        export_f1_session_to_csv,
    )
    _FASTF1_AVAILABLE = True
except Exception:
    _FASTF1_AVAILABLE = False


@app.command()
def ingest(data: str = typer.Argument(..., help="Folder with CSVs")):
    """Load session CSVs and print a quick summary."""
    s = load_session_from_folder(data)
    typer.echo(f"Telemetry points: {len(s.telemetry)}")
    typer.echo(f"Laps: {len(s.laps)} | Pitstops: {len(s.pitstops)} | Weather points: {len(s.weather)}")


@app.command()
def features(data: str = typer.Argument(..., help="Folder with CSVs")):
    s = load_session_from_folder(data)
    df = build_feature_table(s)
    typer.echo(df.head().to_string(index=False))


@app.command()
def report(
    data: str = typer.Argument(..., help="Folder with CSVs"),
    outdir: str = typer.Option(None, help="Output directory (defaults to outputs/<name>)"),
    name: str = typer.Option(None, help="Optional run name for output folder"),
    charts: bool = typer.Option(False, help="Generate basic PNG charts"),
):
    """Generate analysis-ready outputs for manual review.

    Saves engineered per-lap features and a simple summary to the outputs folder.
    """
    s = load_session_from_folder(data)
    df = build_feature_table(s)

    # Resolve output directory
    base = Path(outdir) if outdir else DEFAULT_OUTPUTS_DIR
    # Try to read session meta to include driver code
    driver_code = None
    meta_path = Path(data) / "session_meta.json"
    if meta_path.exists():
        import json as _json
        try:
            md = _json.loads(meta_path.read_text())
            driver_code = (md.get("driver") or "").upper() or None
        except Exception:
            driver_code = None
    out_name = name or (Path(data).name + (f"_{driver_code}" if driver_code else ""))
    out_path = base / out_name
    out_path.mkdir(parents=True, exist_ok=True)

    # Save features CSV (full and a compact view)
    features_csv = out_path / "features_per_lap.csv"
    df.to_csv(features_csv, index=False)
    view_cols = [c for c in [
        "lap_number","stint_number","tire_compound","tire_age_laps","lap_time_s",
        "drs_frac","avg_speed_kph","avg_throttle","brake_frac","is_clean_air"
    ] if c in df.columns]
    if view_cols:
        df[view_cols].to_csv(out_path / "features_view.csv", index=False)

    # Save a minimalist summary
    summary = {
        "laps": len(s.laps),
        "pitstops": len(s.pitstops),
        "telemetry_points": len(s.telemetry),
        "avg_lap_time_s": float(df["lap_time_s"].mean()) if "lap_time_s" in df else None,
        "best_lap_time_s": float(df["lap_time_s"].min()) if "lap_time_s" in df else None,
        "driver": driver_code,
    }
    import json

    (out_path / "summary.json").write_text(json.dumps(summary, indent=2))

    # Optional charts
    if charts:
        try:
            import matplotlib.pyplot as plt
            import numpy as _np
            import pandas as _pd
            # Filter clean data for plotting
            df_plot = df.copy()
            # Ensure numeric
            for col in ["tire_age_laps","lap_time_s","lap_number"]:
                if col in df_plot.columns:
                    df_plot[col] = _pd.to_numeric(df_plot[col], errors="coerce")
            # Pace vs tire age (clean air only, valid values)
            pace_df = df_plot[df_plot.get("is_clean_air", True) == True]
            pace_df = pace_df.dropna(subset=["tire_age_laps","lap_time_s"])  # keep valid points
            # Fallback: if filtering leaves no points, use all valid laps
            if pace_df.empty:
                pace_df = df_plot.dropna(subset=["tire_age_laps","lap_time_s"]).copy()
            fig, ax = plt.subplots(figsize=(10,4))
            if not pace_df.empty:
                # Color by compound if available, else DRS fraction
                if "tire_compound" in pace_df.columns and pace_df["tire_compound"].notna().any():
                    compounds = pace_df["tire_compound"].fillna("UNK")
                    for comp, grp in pace_df.groupby(compounds):
                        ax.scatter(grp["tire_age_laps"], grp["lap_time_s"], s=16, label=str(comp))
                    ax.legend(title="Compound", fontsize=8)
                else:
                    cvals = pace_df.get("drs_frac", _pd.Series(_np.zeros(len(pace_df))))
                    sc = ax.scatter(pace_df["tire_age_laps"], pace_df["lap_time_s"], s=16, c=cvals, cmap="viridis")
                    fig.colorbar(sc, ax=ax, label="DRS frac")
                # Trend line (LOWESS-like via rolling median per age bin)
                try:
                    bins = _np.linspace(pace_df["tire_age_laps"].min(), pace_df["tire_age_laps"].max(), 12)
                    pace_df["age_bin"] = _pd.cut(pace_df["tire_age_laps"], bins, include_lowest=True)
                    med = pace_df.groupby("age_bin")["lap_time_s"].median().reset_index()
                    # Bin centers
                    centers = med["age_bin"].apply(lambda iv: iv.mid)
                    ax.plot(centers, med["lap_time_s"], color="black", linewidth=1.5, alpha=0.7)
                except Exception:
                    pass
            ax.set_xlabel("Tire age (laps)")
            ax.set_ylabel("Lap time (s)")
            ax.set_title("Pace vs Tire Age")
            ax.grid(True, alpha=0.2)
            fig.tight_layout()
            fig.savefig(out_path / "pace_vs_tire_age.png", dpi=150)
            plt.close(fig)
            # Stint timeline (exclude pit in/out laps to show true pace), add pit markers
            time_df = df_plot.dropna(subset=["lap_number","lap_time_s"]).copy()
            fig, ax = plt.subplots(figsize=(12,3.5))
            # Plot by stint to avoid connecting across pit windows
            if "stint_number" in time_df.columns:
                for stint, grp in time_df.groupby("stint_number"):
                    grp2 = grp.sort_values("lap_number")
                    ax.plot(grp2["lap_number"], grp2["lap_time_s"], label=f"Stint {int(stint)}")
                ax.legend(ncol=3, fontsize=8)
            else:
                ax.plot(time_df["lap_number"], time_df["lap_time_s"], label="Lap time")
            # Pit markers
            if "pit_in" in time_df.columns:
                pit_laps = time_df.loc[time_df["pit_in"] == True, "lap_number"].astype(int).tolist()
                for pl in pit_laps:
                    ax.axvline(pl, color="red", linestyle="--", alpha=0.4)
            ax.set_xlabel("Lap")
            ax.set_ylabel("Lap time (s)")
            ax.set_title("Stint timeline")
            ax.grid(True, alpha=0.2)
            fig.tight_layout()
            fig.savefig(out_path / "stint_timeline.png", dpi=150)
            plt.close(fig)
        except Exception as _e:
            typer.echo(f"Charts generation skipped: {_e}")

    # Pit analysis
    try:
        from .strategy.analysis import compute_pit_analysis, PitAnalysisConfig
    except Exception:
        from .strategy.analysis import compute_pit_analysis, PitAnalysisConfig  # type: ignore
    pit_loss = float(df.get("total_time_loss_s", pd.Series()).median()) if "total_time_loss_s" in df else 22.0
    padf = compute_pit_analysis(df, PitAnalysisConfig(pit_lane_loss_s=pit_loss))
    if not padf.empty:
        padf.to_csv(out_path / "pit_analysis.csv", index=False)

    # Excel workbook for easier consumption
    try:
        import pandas as _pd
        with _pd.ExcelWriter(out_path / "report.xlsx", engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="features_per_lap")
            _pd.DataFrame([summary]).to_excel(writer, index=False, sheet_name="summary")
            if not padf.empty:
                padf.to_excel(writer, index=False, sheet_name="pit_analysis")
    except Exception as _e:
        typer.echo(f"Excel export skipped: {_e}")

    typer.echo(f"Report written to {out_path}\n- {features_csv}\n- {out_path / 'summary.json'}")


@app.command()
def baseline(data: str = typer.Argument(..., help="Folder with CSVs")):
    s = load_session_from_folder(data)
    df = build_feature_table(s)
    try:
        res = fit_linear_pace(df)
        typer.echo(f"Fitted features: {res.features}")
    except Exception as e:
        typer.echo(f"Baseline model could not be fitted: {e}")


@app.command(name="fetch-f1")
def fetch_f1(
    year: int = typer.Option(..., help="Championship year"),
    gp: str = typer.Option(..., help="Grand Prix name (e.g., 'Bahrain')"),
    session: str = typer.Option("Race", help="Session (Practice 1/2/3, Qualifying, Race)"),
    cache: Optional[str] = typer.Option(None, help="Cache directory for FastF1"),
):
    """Fetch and cache an F1 session via FastF1 and print a quick summary."""
    if not _FASTF1_AVAILABLE:
        raise typer.BadParameter(
            "FastF1 not installed. Install extras with: pip install -e .[fastf1]"
        )
    summ = fetch_f1_session(year=year, gp=gp, session_name=session, cache_dir=cache)
    typer.echo(
        f"Loaded {summ['event']} {summ['session_name']} - laps: {summ['laps']}, drivers: {summ['drivers']}"
    )


@app.command(name="export-f1")
def export_f1(
    year: int = typer.Option(..., help="Championship year"),
    gp: str = typer.Option(..., help="Grand Prix name (e.g., 'Bahrain')"),
    session: str = typer.Option("Race", help="Session (Practice 1/2/3, Qualifying, Race)"),
    out: str = typer.Option(..., help="Output directory for CSVs"),
    cache: Optional[str] = typer.Option(None, help="Cache directory for FastF1"),
    downsample_hz: Optional[float] = typer.Option(10.0, help="Downsample telemetry to Hz (None for raw)"),
    driver: Optional[str] = typer.Option(None, help="Driver code to export (e.g., LEC). If None, leader/winner."),
):
    """Export an F1 session into telemetry/laps/pitstops/weather CSVs compatible with RACE Minerva."""
    if not _FASTF1_AVAILABLE:
        raise typer.BadParameter(
            "FastF1 not installed. Install extras with: pip install -e .[fastf1]"
        )
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    export_f1_session_to_csv(
        year=year,
        gp=gp,
        session_name=session,
        out_dir=out_dir,
        cache_dir=cache,
        downsample_hz=downsample_hz,
        driver=driver,
    )
    typer.echo(f"Exported session to {out_dir}")


@app.command()
def simulate(
    race_laps: int = typer.Option(60, help="Number of race laps"),
    pit_loss: float = typer.Option(23.0, help="Pit lane loss (s)"),
    pit_laps: str = typer.Option("20,40", help="Comma-separated pit laps"),
):
    pits = [int(x.strip()) for x in pit_laps.split(",") if x.strip()]
    plan = StintPlan(pit_laps=pits, compounds=["AUTO"] * len(pits))
    cfg = SimulationConfig(race_laps=race_laps, pit_lane_loss_s=pit_loss)
    res = simulate_strategy(cfg, plan)
    typer.echo(f"Total race time: {res.total_time_s:.2f}s")


if __name__ == "__main__":
    app()

