# 🏁 RACE Minerva

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

**RACE Minerva** is a comprehensive toolkit for motorsport race analysis and strategy optimization. Built for data scientists, race engineers, and motorsport enthusiasts, it transforms raw telemetry and session data into actionable racing insights through advanced machine learning and simulation.

## ✨ Key Features

- **📊 Data Ingestion**: Native support for Formula 1 data via FastF1, plus flexible CSV import
- **🔧 Feature Engineering**: Advanced telemetry processing and lap-time modeling
- **🤖 ML Models**: Both traditional baselines and neural networks for pace prediction
- **🏁 Race Simulation**: Monte Carlo strategy optimization with pit stop analysis
- **📈 Visualization**: Rich plots and reports for strategy analysis
- **⚡ CLI Interface**: Easy-to-use command-line tools for complete workflows

## 📝 Table of Contents

- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Usage Examples](#-usage-examples)
- [Data Requirements](#-data-requirements)
- [Output Capabilities](#-output-capabilities)
- [Project Structure](#-project-structure)
- [Development](#-development)
- [Contributing](#-contributing)
- [License](#-license)

## 📦 Installation

### Basic Installation

```bash
# Clone the repository
git clone https://github.com/SFRoze/RACE_Minerva.git
cd RACE_Minerva

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows
.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate

# Install in development mode
pip install -e .
```

### With Formula 1 Support

```bash
# Install with FastF1 integration
pip install -e .[fastf1]
```

### Requirements

- Python 3.9+
- Dependencies: pandas, numpy, scikit-learn, torch, matplotlib, seaborn, plotly
- Optional: FastF1 for Formula 1 data integration

## 🚀 Quick Start

### 1. Basic Workflow

```bash
# Run on sample data
python -m race_minerva.cli simulate --data examples/sample_data
```

### 2. Formula 1 Data Analysis

```bash
# Fetch F1 session data
python -m race_minerva.cli fetch-f1 --year 2024 --gp "Monaco" --session Race

# Process and analyze
python -m race_minerva.cli export-f1 --year 2024 --gp "Monaco" --session Race --out data/f1/monaco_2024
python -m race_minerva.cli ingest data/f1/monaco_2024
python -m race_minerva.cli features data/f1/monaco_2024
python -m race_minerva.cli baseline data/f1/monaco_2024
```

## 📋 Usage Examples

### Pace Analysis

```python
from race_minerva.models.baselines import LapTimeModel
from race_minerva.data.ingest import load_session_data

# Load session data
data = load_session_data("data/f1/monaco_2024")

# Train pace model
model = LapTimeModel()
model.fit(data)

# Predict lap times
predictions = model.predict(tire_age=10, fuel_load=50, compound="MEDIUM")
```

### Strategy Simulation

```python
from race_minerva.strategy.simulator import RaceSimulator

# Initialize simulator
sim = RaceSimulator(track_data, weather_data)

# Run Monte Carlo simulation
results = sim.simulate_race(
    strategies=["one_stop", "two_stop"],
    iterations=1000
)

# Analyze results
best_strategy = sim.find_optimal_strategy(results)
```

## 📊 Data Requirements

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

## 🎯 Output Capabilities

### 📈 Pace Modeling
- Clean air lap time models vs tire age, compound, fuel load, track evolution, weather
- Stint degradation curves with uncertainty bands
- Tire compound performance comparisons

### 🏁 Pit Strategy Optimization
- Optimal pit lap(s) for each compound under fuel/tire constraints
- Expected total race time distributions via Monte Carlo simulation
- Alternative strategies and sensitivity analysis to safety car timing, pit lane loss, degradation

### ⛽ Fuel and Tire Management
- Fuel target per lap with final fuel margin probabilities
- Tire life remaining estimates and performance cliff risk assessment
- Degradation rate predictions based on track conditions

### 🚗 Traffic and Under/Overcut Analysis
- Pit rejoin window probability calculations
- Undercut/overcut time delta analysis vs competitors
- Gap management and strategic positioning insights

### 📊 Live Decision Support
- Dynamic pit call recommendations during live sessions
- Pace targets under different race phases (stint management)
- Real-time strategy adjustments based on changing conditions

### 📋 Reports and Visualizations
- Lap time vs tire age progression plots
- Stint summaries and pit loss histograms
- Race simulation timelines with probability bands
- Interactive dashboards for strategy comparison

## 📁 Project Structure

```
RACE_Minerva/
├── src/race_minerva/          # Core library
│   ├── data/                  # Data ingestion and schemas
│   │   ├── schemas.py         # Pydantic data models
│   │   ├── ingest.py          # Data loading utilities
│   │   └── fastf1_adapter.py  # Formula 1 data integration
│   ├── features/              # Feature engineering
│   │   └── engineering.py     # Telemetry processing
│   ├── models/                # Machine learning models
│   │   ├── baselines.py       # Traditional ML models
│   │   └── nn.py              # Neural network architectures
│   ├── strategy/              # Race strategy and simulation
│   │   ├── simulator.py       # Monte Carlo race simulation
│   │   └── analysis.py        # Strategy analysis tools
│   ├── cli.py                 # Command-line interface
│   └── config.py              # Configuration management
├── tests/                     # Unit tests
├── docs/                      # Documentation
├── examples/                  # Sample data and templates
├── data/                      # Processed datasets
├── outputs/                   # Analysis results and plots
└── .fastf1_cache/            # Formula 1 data cache
```

## 🛠️ Development

### Setting Up Development Environment

```bash
# Clone and setup
git clone https://github.com/SFRoze/RACE_Minerva.git
cd RACE_Minerva

# Install in development mode with all dependencies
pip install -e .[fastf1]

# Install development tools
pip install black isort pytest
```

### Code Style

```bash
# Format code
black src/ tests/
isort src/ tests/

# Run tests
pytest tests/
```

### Architecture

- **Modular Design**: Clean separation between data ingestion, feature engineering, modeling, and strategy
- **Extensible Models**: Easy to add new ML models and strategy algorithms
- **CLI-First**: All functionality accessible via command-line interface
- **Type Safety**: Extensive use of Pydantic for data validation
- **Caching**: Efficient data caching for expensive operations

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### Ways to Contribute

- **Bug Reports**: Found an issue? Open a GitHub issue
- **Feature Requests**: Have an idea? We'd love to hear it
- **Code Contributions**: Submit pull requests for fixes or new features
- **Documentation**: Help improve our docs and examples
- **Testing**: Add test cases or test with new datasets

### Development Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes following our code style
4. Add tests for new functionality
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## 🗺️ Roadmap

### 🏁 v0.1 (Current) - Foundation
- ✅ Data ingestion pipeline
- ✅ Baseline feature engineering
- ✅ Traditional ML models
- ✅ Simple race simulator
- ✅ FastF1 integration
- ✅ CLI interface

### 🏁 v0.2 - Advanced Analytics
- 🔄 Neural network pace/degradation models
- 🔄 Monte Carlo strategy optimization
- 🔄 Interactive visualizations
- 🔄 Weather impact modeling
- 🔄 Tire compound analysis

### 🏁 v0.3 - Real-time Capabilities
- 🔮 Live data ingestion hooks
- 🔮 Competitor modeling and analysis
- 🔮 Advanced optimization algorithms
- 🔮 Web dashboard interface
- 🔮 Multi-series support (IndyCar, NASCAR, etc.)

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **FastF1**: Excellent Python library for Formula 1 data access
- **Open Source Community**: For the amazing tools and libraries that make this possible
- **Motorsport Data Science Community**: For inspiration and domain knowledge

---

**Made with ❤️ for the motorsport data science community**

