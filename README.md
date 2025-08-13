# RACE Minerva

RACE Minerva is a toolkit for motorsport race analysis and strategy. It ingests telemetry and session data, engineers features, trains predictive models (including neural networks), and runs a race strategy simulator to propose optimal pit strategies.

## What inputs are useful?

- Car telemetry (per sample)
  - timestamp, lap_number, stint_number
  - speed, throttle, brake, gear, RPM
  - longitudinal/lateral acceleration
  - GPS: lat, lon, track_distance, sector
  - tire data: compound, age_laps, pressures, temps (i/s/c/o), wear estimates
  - fuel: fuel_mass, fuel_flow, fuel_rate, consumption/lap
  - ERS/Hybrid: state_of_charge, deployment_mode, harvested_energy
  - flags: DRS enabled, push-to-pass, engine mode
- Lap-level aggregates
  - lap_time, sector_times, pit_in/out, inlap/outlap, delta to reference, traffic indicators
- Event data
  - pit stops: time_in_box, total_time_lost, tire compound, fuel_added
  - yellow/SC/VSC/FCY/Code60 periods with timestamps
  - track status: green/yellow/red, incidents
  - penalties: type, seconds, served lap
- Weather
  - track temp, ambient temp, humidity, wind speed/dir, precipitation, wetness index
- Car/track metadata
  - car_mass, aero config, engine modes, downforce/drag targets
  - track: length, pit lane loss, sector lengths, tire degradation coefficients (historical), grip evolution
- Competitor info (if available)
  - stints, pace estimates, pit windows, tire usage, gaps

## What outputs should we provide?

- Pace modeling
  - clean air lap time model vs tire age, compound, fuel load, track evolution, weather
  - stint degradation curve with uncertainty bands
- Pit strategy
  - optimal pit lap(s) for each compound under fuel/tyre constraints
  - expected total race time and distribution via Monte Carlo (with SC/VSC probabilities)
  - alternative strategies and sensitivity to SC timing, pit lane loss, degradation
- Fuel and tire management
  - fuel target per lap, final fuel margin probability
  - tire life remaining estimate and performance cliff risk
- Traffic and under/overcut analysis
  - pit rejoin window probabilities
  - overcut/undercut time deltas vs competitors
- Live decision support (if used online)
  - dynamic pit call recommendations
  - pace targets under different race phases
- Reports/visualizations
  - lap time vs tire age, stint summaries, pit loss histograms
  - race simulation timelines and probability bands

## Project layout

- src/race_minerva: core library
  - data: schemas and ingesters
  - features: feature engineering
  - models: baselines and neural nets
  - strategy: race simulator and optimizers
  - cli.py: command-line entry points
- examples: sample CSV templates
- docs: deeper architecture notes
- tests: unit tests

## Quick start

1) Create and activate a virtual environment

   - PowerShell (Windows):
     python -m venv .venv
     .venv\\Scripts\\Activate.ps1

2) Install the project in editable mode

     pip install -e .

3) Try the CLI on example data

     python -m race_minerva.cli simulate --data examples/sample_data

### Optional: Use FastF1 real F1 data

- Install extras:

     pip install -e .[fastf1]

- Fetch/cache a session (uses FastF1 cache by default):

     python -m race_minerva.cli fetch-f1 --year 2024 --gp "Bahrain" --session Race --cache .fastf1_cache

- Export to our CSV schema and run pipeline:

     python -m race_minerva.cli export-f1 --year 2024 --gp "Bahrain" --session Race --out data\\f1\\2024_bahrain_race
     python -m race_minerva.cli ingest data\\f1\\2024_bahrain_race
     python -m race_minerva.cli features data\\f1\\2024_bahrain_race
     python -m race_minerva.cli baseline data\\f1\\2024_bahrain_race

## Roadmap

- v0.1: Data ingestion, baseline feature engineering, baseline models, simple simulator
- v0.2: Neural net pace/degradation model, Monte Carlo strategy, basic visualizations
- v0.3: Live ingestion hooks, competitor modeling, richer optimization

