from __future__ import annotations
from typing import List, Optional
from pydantic import BaseModel, Field


class TelemetryPoint(BaseModel):
    timestamp: float = Field(..., description="Seconds since session start")
    lap_number: int
    stint_number: Optional[int] = None
    speed_kph: Optional[float] = None
    throttle: Optional[float] = Field(None, description="0..1")
    brake: Optional[float] = Field(None, description="0..1")
    gear: Optional[int] = None
    rpm: Optional[float] = None
    ax_g: Optional[float] = None
    ay_g: Optional[float] = None
    drs: Optional[bool] = None
    push_to_pass: Optional[bool] = None
    ers_soc: Optional[float] = Field(None, description="State of charge 0..1")
    fuel_mass: Optional[float] = None
    tire_compound: Optional[str] = None
    tire_age_laps: Optional[int] = None
    track_distance_m: Optional[float] = None
    sector: Optional[int] = None


class LapSummary(BaseModel):
    lap_number: int
    stint_number: int
    lap_time_s: Optional[float] = None
    s1_s: Optional[float] = None
    s2_s: Optional[float] = None
    s3_s: Optional[float] = None
    pit_in: bool = False
    pit_out: bool = False
    inlap: bool = False
    outlap: bool = False
    delta_ref_s: Optional[float] = None


class PitStop(BaseModel):
    lap_number: int
    time_in_box_s: Optional[float] = None
    total_time_loss_s: Optional[float] = None
    tire_compound: Optional[str] = None
    fuel_added_kg: Optional[float] = None


class WeatherPoint(BaseModel):
    timestamp: float
    ambient_c: Optional[float] = None
    track_c: Optional[float] = None
    wind_kph: Optional[float] = None
    wind_dir_deg: Optional[float] = None
    humidity_pct: Optional[float] = None
    rain_mmph: Optional[float] = None


class SessionData(BaseModel):
    telemetry: List[TelemetryPoint] = Field(default_factory=list)
    laps: List[LapSummary] = Field(default_factory=list)
    pitstops: List[PitStop] = Field(default_factory=list)
    weather: List[WeatherPoint] = Field(default_factory=list)

