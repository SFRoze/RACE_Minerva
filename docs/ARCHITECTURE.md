# Architecture

- Data layer: Pydantic schemas and CSV ingesters
- Features: converts SessionData into tabular frames for modeling
- Models: baseline linear regression and a simple MLP neural net for pace/degradation
- Strategy: fast simulator that can be extended to Monte Carlo and optimization (e.g., dynamic programming or tree search)
- CLI: quick entry points

## Extensions
- Safety car model: hazard rate per lap; SC/VSC durations distribution
- Tire model: compound-dependent degradation, cliff probability
- Fuel model: consumption vs pace and engine modes
- Competitor modeling: predict pit windows/gaps
- Optimizer: simulate strategies grid and pick min expectation under constraints

