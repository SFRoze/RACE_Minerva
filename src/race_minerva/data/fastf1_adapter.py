from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, Any

import pandas as pd


def _optional_import_fastf1():
    try:
        import fastf1  # type: ignore
        from fastf1.core import Laps  # type: ignore
        return fastf1, Laps
    except Exception as e:
        raise ImportError(
            "FastF1 is not installed. Install extras with: pip install -e .[fastf1]"
        ) from e


def fetch_f1_session(year: int, gp: str, session_name: str, cache_dir: Optional[str] = None) -> Dict[str, Any]:
    fastf1, _ = _optional_import_fastf1()
    if cache_dir:
        fastf1.Cache.enable_cache(Path(cache_dir))
    else:
        fastf1.Cache.enable_cache()

    ses = fastf1.get_session(year, gp, session_name)
    ses.load(laps=True, telemetry=True, weather=True)

    # Simple summary
    laps = ses.laps
    drivers = sorted(set(laps["Driver"].unique())) if len(laps) else []
    event = f"{ses.event['EventName']} {ses.event['EventDate'].year}"
    return {
        "event": event,
        "session_name": ses.name,
        "laps": int(len(laps)),
        "drivers": len(drivers),
    }


def export_f1_session_to_csv(
    year: int,
    gp: str,
    session_name: str,
    out_dir: Path,
    cache_dir: Optional[str] = None,
    downsample_hz: Optional[float] = 10.0,
    driver: Optional[str] = None,
) -> None:
    fastf1, Laps = _optional_import_fastf1()
    if cache_dir:
        fastf1.Cache.enable_cache(Path(cache_dir))
    else:
        fastf1.Cache.enable_cache()

    ses = fastf1.get_session(year, gp, session_name)
    ses.load(laps=True, telemetry=True, weather=True)

    laps: Laps = ses.laps

    # Choose a driver: winner by position or provided code
    if driver is None:
        try:
            winner_code = laps.sort_values("Position").iloc[0]["Driver"]
            driver = str(winner_code)
        except Exception:
            # fallback to first available
            driver = str(laps["Driver"].iloc[0])

    # Build laps.csv
    lap_rows = []
    stint_number = 1
    prev_compound = None
    age_in_stint = 0
    driver = (driver or "").upper()
    for _, lr in laps.pick_driver(driver).iterlaps():
        ln = int(lr["LapNumber"])
        comp = str(lr.get("Compound", "UNKNOWN"))
        if prev_compound is None:
            prev_compound = comp
        elif comp != prev_compound or bool(lr.get("IsOutLap", False)):
            stint_number += 1
            prev_compound = comp
            age_in_stint = 0
        lap_rows.append(
            {
                "lap_number": ln,
                "stint_number": stint_number,
                "lap_time_s": float(lr["LapTime"].total_seconds()) if pd.notna(lr["LapTime"]) else None,
                "s1_s": float(lr["Sector1Time"].total_seconds()) if pd.notna(lr["Sector1Time"]) else None,
                "s2_s": float(lr["Sector2Time"].total_seconds()) if pd.notna(lr["Sector2Time"]) else None,
                "s3_s": float(lr["Sector3Time"].total_seconds()) if pd.notna(lr["Sector3Time"]) else None,
                "pit_in": bool(lr.get("PitInTime") is not pd.NaT),
                "pit_out": bool(lr.get("PitOutTime") is not pd.NaT),
                "inlap": bool(lr.get("IsPitInLap", False)),
                "outlap": bool(lr.get("IsOutLap", False)),
                "delta_ref_s": None,
                "tire_compound": comp,
                "tire_age_laps": age_in_stint,
            }
        )
        age_in_stint += 1

    pd.DataFrame(lap_rows).to_csv(out_dir / "laps.csv", index=False)

    # Build pitstops.csv (aggregate from laps where pit_in is True)
    pit_rows = []
    pit_laps = laps.pick_driver(driver)
    pit_laps = pit_laps[pit_laps["PitInTime"].notna() | pit_laps["PitOutTime"].notna()]
    for _, lr in pit_laps.iterlaps():
        pit_rows.append(
            {
                "lap_number": int(lr["LapNumber"]),
                "time_in_box_s": None,  # FastF1 does not always expose stationary time
                "total_time_loss_s": float(lr.get("PitOutTimeDelta", pd.NA)) if pd.notna(lr.get("PitOutTimeDelta", pd.NA)) else None,
                "tire_compound": str(lr.get("Compound", "UNKNOWN")),
                "fuel_added_kg": None,
            }
        )
    pd.DataFrame(pit_rows).to_csv(out_dir / "pitstops.csv", index=False)

    # Build telemetry.csv for the chosen driver
    tel_rows = []
    # Downsampling helper
    def maybe_downsample(df: pd.DataFrame) -> pd.DataFrame:
        if downsample_hz is None or downsample_hz <= 0:
            return df
        # Use time index to resample
        df = df.copy()
        df = df.set_index(pd.to_datetime(df["Date"], utc=True))
        # Use ms (milliseconds) frequency; 'L' is deprecated
        rule = f"{int(round(1000 / downsample_hz))}ms"
        # Average numeric columns; take first for non-numeric to avoid TypeError
        agg: dict[str, str] = {}
        for col in df.columns:
            if col in ["Date", "SessionTime"]:
                continue
            if pd.api.types.is_numeric_dtype(df[col]):
                agg[col] = "mean"
            else:
                agg[col] = "first"
        out = df.resample(rule).agg(agg)
        out = out.dropna(how="all").reset_index().rename(columns={"index": "Date"})
        return out

    session_start = None
    for _, lr in laps.pick_driver(driver).iterlaps():
        ln = int(lr["LapNumber"])
        try:
            tel = lr.get_telemetry()
        except Exception:
            continue
        if tel is None or len(tel) == 0:
            continue
        tel = maybe_downsample(tel)
        # Compute seconds since session start using available columns
        if "SessionTime" in tel.columns:
            time_delta = pd.to_timedelta(tel["SessionTime"]).dt.total_seconds()
            t_secs = time_delta - float(time_delta.iloc[0])
        elif "Time" in tel.columns:
            time_delta = pd.to_timedelta(tel["Time"]).dt.total_seconds()
            t_secs = time_delta - float(time_delta.iloc[0])
        elif "Date" in tel.columns:
            date_s = pd.to_datetime(tel["Date"], utc=True).astype("int64") / 1e9
            t_secs = date_s - float(date_s.iloc[0])
        else:
            # Fallback: monotonic index
            t_secs = pd.Series(range(len(tel)), dtype=float)
        for i in range(len(tel)):
            row = tel.iloc[i]
            tel_rows.append(
                {
                    "timestamp": float(t_secs.iloc[i]),
                    "lap_number": ln,
                    "stint_number": None,  # can be inferred by join with laps.csv if needed
                    "speed_kph": float(row.get("Speed", pd.NA)) if pd.notna(row.get("Speed", pd.NA)) else None,
                    "throttle": float(row.get("Throttle", pd.NA))/100.0 if pd.notna(row.get("Throttle", pd.NA)) else None,
                    "brake": float(row.get("Brake", pd.NA)) if pd.notna(row.get("Brake", pd.NA)) else None,
                    "gear": int(row.get("nGear", pd.NA)) if pd.notna(row.get("nGear", pd.NA)) else None,
                    "rpm": float(row.get("RPM", pd.NA)) if pd.notna(row.get("RPM", pd.NA)) else None,
                    "ax_g": None,
                    "ay_g": None,
                    "drs": bool(row.get("DRS", 0) == 1) if pd.notna(row.get("DRS", pd.NA)) else None,
                    "push_to_pass": None,
                    "ers_soc": None,
                    "fuel_mass": None,
                    "tire_compound": None,
                    "tire_age_laps": None,
                    "track_distance_m": float(row.get("Distance", pd.NA)) if pd.notna(row.get("Distance", pd.NA)) else None,
                    "sector": int(row.get("CurrentSector", pd.NA)) if pd.notna(row.get("CurrentSector", pd.NA)) else None,
                    "driver_ahead_code": str(row.get("DriverAhead", "")).upper() if row.get("DriverAhead", "") else None,
                    "dist_to_ahead_m": float(row.get("DistanceToDriverAhead", pd.NA)) if pd.notna(row.get("DistanceToDriverAhead", pd.NA)) else None,
                }
            )

    pd.DataFrame(tel_rows).to_csv(out_dir / "telemetry.csv", index=False)

    # Write session meta
    meta = {
        "year": year,
        "gp": gp,
        "session": session_name,
        "driver": driver,
        "event": f"{ses.event['EventName']} {ses.event['EventDate'].year}",
    }
    import json as _json
    (out_dir / "session_meta.json").write_text(_json.dumps(meta, indent=2))

    # Weather (limited availability)
    try:
        wx = ses.weather_data.copy()
        wrows = []
        if isinstance(wx, pd.DataFrame) and len(wx):
            # Weather data timestamps are session-relative seconds in some FastF1 builds
            for _, r in wx.iterrows():
                wrows.append(
                    {
                        "timestamp": float(getattr(r, "Time", pd.NA).total_seconds()) if pd.notna(getattr(r, "Time", pd.NA)) else None,
                        "ambient_c": float(getattr(r, "AirTemp", pd.NA)) if pd.notna(getattr(r, "AirTemp", pd.NA)) else None,
                        "track_c": float(getattr(r, "TrackTemp", pd.NA)) if pd.notna(getattr(r, "TrackTemp", pd.NA)) else None,
                        "wind_kph": float(getattr(r, "WindSpeed", pd.NA)) if pd.notna(getattr(r, "WindSpeed", pd.NA)) else None,
                        "wind_dir_deg": float(getattr(r, "WindDirection", pd.NA)) if pd.notna(getattr(r, "WindDirection", pd.NA)) else None,
                        "humidity_pct": float(getattr(r, "RelativeHumidity", pd.NA)) if pd.notna(getattr(r, "RelativeHumidity", pd.NA)) else None,
                        "rain_mmph": None,
                    }
                )
        pd.DataFrame(wrows).to_csv(out_dir / "weather.csv", index=False)
    except Exception:
        pd.DataFrame([], columns=[
            "timestamp","ambient_c","track_c","wind_kph","wind_dir_deg","humidity_pct","rain_mmph"
        ]).to_csv(out_dir / "weather.csv", index=False)

