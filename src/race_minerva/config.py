from pydantic import BaseModel, Field
from typing import Optional


class MinervaConfig(BaseModel):
    random_seed: int = Field(42, description="Global random seed")
    track_name: Optional[str] = Field(None, description="Track identifier")
    pit_lane_loss_s: Optional[float] = Field(
        None, description="Typical pit lane time loss in seconds (no traffic)"
    )
    sc_probability_per_hour: float = Field(
        0.15, description="Safety Car probability per hour (rough prior)"
    )
    vsc_probability_per_hour: float = Field(0.10, description="VSC/FCY probability per hour")


