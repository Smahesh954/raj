# Analysis of Weather Conditions & Road Accident Frequency in Indian Cities

An advanced data analytics, geospatial intelligence, and machine learning dashboard analyzing the relationship between meteorological phenomena (torrential monsoon precipitation, winter smog/fog, temperature, visibility) and road accident frequency & severity in major Indian metropolitan cities (**Bengaluru**, **Delhi NCR**, and **Mumbai**).

---

## 🌟 Key Features

1. **Executive Overview & KPIs**:
   - Total collision volumes, inclement weather accident share, and fatality rate multipliers.
   - Categorical breakdown comparing clear conditions vs. heavy downpours vs. winter smog.
   - Two-wheeler vulnerability metrics under waterlogging.

2. **Geospatial Hotspot Intelligence & Heatmap**:
   - Interactive OpenStreetMap and Leaflet engine rendering accident coordinates across city corridors.
   - Dynamic Leaflet Heatmap overlay with density gradients.
   - Filter by weather condition (Monsoon, Fog, Waterlogged, Clear) and collision severity (Fatal, Grievous, Minor).
   - High-risk corridor rankings (Silk Board, Outer Ring Road, Hebbal Flyover, Mukarba Chowk, DND Flyway, Western Express Highway).

3. **Weather Impact & Correlation Matrix**:
   - Empirically computed Pearson correlation matrix between precipitation, visibility, humidity, wind speed, accident severity, and casualties.
   - Binned precipitation curve demonstrating braking distance degradation and hydroplaning risks.
   - Sightline visibility threshold graph illustrating the exponential spike in multi-vehicle pile-ups when visibility drops below 200m.

4. **Temporal & Monsoon Dynamics**:
   - Annual bimodal monsoon comparison (Southwest Monsoon June–Sept and Northeast Monsoon Oct–Nov) vs. annual accident curves.
   - 24-hour diurnal accident breakdown contrasting morning rush (08:00–11:00) and evening rush (17:00–21:00) during storms.

5. **AI Road Accident Risk & Severity Predictor**:
   - Real-time simulation using pre-trained **Random Forest Classifier** and **Gradient Boosted Decision Trees (GBDT)**.
   - Inputs: Precipitation rate (mm/hr), Visibility distance (m), Road surface state, Primary vehicle, Time of day, Lighting condition.
   - Outputs: Composite Hazard Risk Index (0–100), Risk Tier badge, Predicted Severity Probabilities (Fatal %, Grievous %, Minor %), Top 3 Contributing Risk Factors, and targeted Traffic Police & Commuter advisories.

6. **Urban Traffic Policy & Engineering Interventions**:
   - Evidence-based recommendations tailored for Indian municipal corporations (BBMP, MCD, BMC, NHAI) and State Traffic Police.
   - Dynamic Variable Speed Limits (VSL), pre-monsoon camber correction, micro-surfacing, and fog warning pilot convoys.

7. **Data Explorer & Export**:
   - Searchable, paginated datatable of historical incident telemetry with instant CSV export.

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.10+ (Tested on Python 3.12)
- Required libraries: `flask`, `pandas`, `numpy`, `scikit-learn`, `joblib`

### Running the Application

1. Open PowerShell or Terminal and navigate to the project directory:
   ```powershell
   cd C:\Users\mahes\.gemini\antigravity\scratch\indian-city-weather-accident-analysis
   ```

2. Start the application:
   ```powershell
   python run.py
   ```
   *(Or alternatively: `python app.py`)*

3. Open your browser and navigate to:
   ```
   http://127.0.0.1:5000
   ```

---

## 📁 Project Architecture

```
indian-city-weather-accident-analysis/
│
├── app.py                     # Flask web server and analytical REST APIs
├── data_generator.py          # Empirical Indian urban meteorological & accident data engine
├── model.py                   # Scikit-Learn Random Forest & GBDT training & prediction engine
├── run.py                     # Startup launcher verifying dataset, model, and server
├── requirements.txt           # Python package requirements
├── README.md                  # Detailed documentation and research context
│
├── data/                      # CSV datasets and trained model weights
│   ├── bengaluru_accidents_weather.csv
│   ├── delhi_accidents_weather.csv
│   ├── mumbai_accidents_weather.csv
│   ├── combined_accidents_weather.csv
│   └── accident_model.joblib
│
├── static/
│   ├── css/
│   │   └── custom.css         # Dark theme styling, Leaflet popups, animations
│   └── js/
│       └── app.js             # Client controller, Chart.js managers, Leaflet map
│
└── templates/
    └── index.html             # Single-page executive dashboard with Tailwind CSS
```

---

## 📡 API Reference

- `GET /api/summary?city=bengaluru`: Summary statistics, fatality rates, and risk multipliers.
- `GET /api/weather-breakdown?city=bengaluru`: Categorical weather condition statistics.
- `GET /api/correlation?city=bengaluru`: Pearson correlation matrix and feature pairings.
- `GET /api/temporal?city=bengaluru`: Monthly and hourly accident distributions.
- `GET /api/geospatial?city=bengaluru&weather=all&severity=all`: Spatial coordinates, hotspot rankings, and telemetry for map visualization.
- `POST /api/predict`: JSON body with environmental and trip parameters for real-time ML inference.
- `GET /api/export-csv?city=bengaluru`: Direct download of filtered CSV records.
