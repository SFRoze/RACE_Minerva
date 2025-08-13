from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional, Tuple

import math
import numpy as np


@dataclass
class StintPlan:
    pit_laps: List[int]  # laps at which to pit
    compounds: List[str]  # compound after each stop (len = len(pit_laps))


@dataclass
class SimulationConfig:
    race_laps: int
    pit_lane_loss_s: float
    sc_probability_per_hour: float = 0.15
    laptime_base_s: float = 90.0
    degradation_s_per_lap: float = 0.07


@dataclass
class SimulationResult:
    total_time_s: float
    timeline_laptime_s: List[float]


def simulate_strategy(cfg: SimulationConfig, plan: StintPlan) -> SimulationResult:
    # Simple deterministic sim with optional random SC events in future work
    lt = []
    pit_set = set(plan.pit_laps)
    age = 0
    t = 0.0
    for lap in range(1, cfg.race_laps + 1):
        if lap in pit_set:
            t += cfg.pit_lane_loss_s
            age = 0
        lap_time = cfg.laptime_base_s + age * cfg.degradation_s_per_lap
        lt.append(lap_time)
        t += lap_time
        age += 1
    return SimulationResult(total_time_s=t, timeline_laptime_s=lt)

