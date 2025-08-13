from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class PitAnalysisConfig:
    pit_lane_loss_s: float = 22.0


def compute_pit_analysis(laps_df: pd.DataFrame, cfg: PitAnalysisConfig) -> pd.DataFrame:
    """Compute simple pit rejoin windows and under/overcut deltas vs leader.

    Assumes laps_df has columns: lap_number, lap_time_s, pit_in, pit_out, stint_number.
    """
    df = laps_df.copy().sort_values("lap_number")
    # Leader timeline proxy: rolling min as reference pace
    df["ref_pace_s"] = df["lap_time_roll5_min_s"].fillna(df["lap_time_s"]).rolling(5, min_periods=1).min()

    out = []
    pit_laps = df.loc[df["pit_in"] == True, "lap_number"].astype(int).tolist()
    for lap in pit_laps:
        # Time to complete pit (loss) + outlap
        pit_loss = cfg.pit_lane_loss_s
        # Rejoin gap vs reference if you pitted on this lap
        # Approx: current cumulative time + pit loss vs ref cumulative
        cum_time = df.loc[df["lap_number"] < lap, "lap_time_s"].sum()
        ref_cum = df.loc[df["lap_number"] < lap, "ref_pace_s"].sum()
        rejoin_delta_s = (cum_time + pit_loss) - ref_cum
        # Undercut/overcut delta: compare lap_time_s of this lap vs next lap of a no-stop scenario
        this_lt = df.loc[df["lap_number"] == lap, "lap_time_s"].values[0]
        next_ref = df.loc[df["lap_number"] == lap + 1, "ref_pace_s"].values[0] if (lap + 1) in df["lap_number"].values else np.nan
        undercut_delta = (next_ref + pit_loss) - this_lt if not np.isnan(next_ref) else np.nan
        out.append({
            "pit_lap": lap,
            "rejoin_delta_s": rejoin_delta_s,
            "undercut_delta_s": undercut_delta,
        })
    return pd.DataFrame(out)
