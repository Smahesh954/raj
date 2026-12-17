import os
import json
import io
import pandas as pd
import numpy as np
from flask import Flask, render_template, request, jsonify, Response, send_file
from model import AccidentRiskModel

app = Flask(__name__)

# Base Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODEL_PATH = os.path.join(DATA_DIR, "accident_model.joblib")

# Load datasets in memory
CITY_DATASETS = {}
for city in ["bengaluru", "delhi", "mumbai", "combined"]:
    file_path = os.path.join(DATA_DIR, f"{city}_accidents_weather.csv")
    if os.path.exists(file_path):
        CITY_DATASETS[city] = pd.read_csv(file_path)

# Initialize ML model
ml_model = None
if os.path.exists(MODEL_PATH):
    try:
        ml_model = AccidentRiskModel(model_path=MODEL_PATH)
        ml_model.load()
        print("ML model loaded into Flask app.")
    except Exception as e:
        print(f"Warning: Could not load ML model: {e}")

def get_df_for_city(city_query):
    city_key = city_query.lower() if city_query else "bengaluru"
    if city_key not in CITY_DATASETS:
        city_key = "bengaluru"
    return CITY_DATASETS.get(city_key, list(CITY_DATASETS.values())[0])

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/summary", methods=["GET"])
def api_summary():
    city = request.args.get("city", "bengaluru")
    df = get_df_for_city(city)

    total_accidents = len(df)
    fatal_accidents = int((df["severity"] == "Fatal").sum())
    grievous_accidents = int((df["severity"] == "Grievous Injury").sum())
    minor_accidents = int((df["severity"] == "Minor Injury / Property Damage").sum())
    total_casualties = int(df["casualties"].sum())

    weather_related_df = df[df["is_weather_related"] == 1]
    clear_df = df[df["is_weather_related"] == 0]

    weather_count = len(weather_related_df)
    weather_pct = round((weather_count / total_accidents) * 100, 1) if total_accidents > 0 else 0

    # Fatality rates
    weather_fatality_rate = round((((weather_related_df["severity"] == "Fatal").sum()) / max(1, len(weather_related_df))) * 100, 2)
    clear_fatality_rate = round((((clear_df["severity"] == "Fatal").sum()) / max(1, len(clear_df))) * 100, 2)
    
    relative_risk = round(weather_fatality_rate / max(0.1, clear_fatality_rate), 2)

    # Highest hazard condition
    condition_stats = df.groupby("weather_condition").agg(
        total=("accident_id", "count"),
        fatal=("severity", lambda x: (x == "Fatal").sum())
    )
    condition_stats["fatality_pct"] = (condition_stats["fatal"] / condition_stats["total"]) * 100
    highest_hazard_condition = condition_stats.sort_values(by="fatality_pct", ascending=False).index[0] if len(condition_stats) > 0 else "N/A"

    # Most vulnerable vehicle in weather
    two_wheeler_rain_pct = 0.0
    if len(weather_related_df) > 0:
        two_wheelers = weather_related_df[weather_related_df["primary_vehicle"].str.contains("Two-Wheeler", na=False)]
        two_wheeler_rain_pct = round((len(two_wheelers) / len(weather_related_df)) * 100, 1)

    return jsonify({
        "city": city.capitalize(),
        "total_accidents": total_accidents,
        "fatal_accidents": fatal_accidents,
        "grievous_accidents": grievous_accidents,
        "minor_accidents": minor_accidents,
        "total_casualties": total_casualties,
        "weather_related_count": weather_count,
        "weather_related_percentage": weather_pct,
        "weather_fatality_rate": weather_fatality_rate,
        "clear_fatality_rate": clear_fatality_rate,
        "relative_risk_multiplier": relative_risk,
        "highest_hazard_weather": highest_hazard_condition,
        "two_wheeler_vulnerability_pct": two_wheeler_rain_pct
    })

@app.route("/api/weather-breakdown", methods=["GET"])
def api_weather_breakdown():
    city = request.args.get("city", "bengaluru")
    df = get_df_for_city(city)

    grouped = df.groupby("weather_condition")
    breakdown = []
    
    for cond, group in grouped:
        total = len(group)
        fatal = int((group["severity"] == "Fatal").sum())
        grievous = int((group["severity"] == "Grievous Injury").sum())
        minor = int((group["severity"] == "Minor Injury / Property Damage").sum())
        fatal_rate = round((fatal / total) * 100, 2)
        avg_rain = round(float(group["precipitation_mm_hr"].mean()), 1)
        avg_vis = round(float(group["visibility_m"].mean()), 0)
        two_wheelers = int(group["primary_vehicle"].str.contains("Two-Wheeler", na=False).sum())
        two_wheeler_pct = round((two_wheelers / total) * 100, 1)
        
        # Most common collision mechanism
        top_mechanism = group["collision_mechanism"].mode()[0] if not group["collision_mechanism"].empty else "N/A"

        breakdown.append({
            "condition": cond,
            "total_accidents": total,
            "fatal": fatal,
            "grievous": grievous,
            "minor": minor,
            "fatality_rate": fatal_rate,
            "avg_precipitation": avg_rain,
            "avg_visibility": avg_vis,
            "two_wheeler_pct": two_wheeler_pct,
            "primary_collision_mechanism": top_mechanism
        })

    # Sort by total accidents descending
    breakdown = sorted(breakdown, key=lambda x: x["total_accidents"], reverse=True)
    return jsonify(breakdown)

@app.route("/api/correlation", methods=["GET"])
def api_correlation():
    city = request.args.get("city", "bengaluru")
    df = get_df_for_city(city).copy()

    # Numeric encoding for severity: Minor = 1, Grievous = 2, Fatal = 3
    sev_map = {"Minor Injury / Property Damage": 1, "Grievous Injury": 2, "Fatal": 3}
    df["severity_num"] = df["severity"].map(sev_map)

    features = [
        "precipitation_mm_hr",
        "visibility_m",
        "temperature_c",
        "humidity_pct",
        "wind_speed_kmh",
        "is_weather_related",
        "severity_num",
        "casualties"
    ]
    
    friendly_names = {
        "precipitation_mm_hr": "Rainfall (mm/hr)",
        "visibility_m": "Visibility (m)",
        "temperature_c": "Temperature (°C)",
        "humidity_pct": "Humidity (%)",
        "wind_speed_kmh": "Wind Speed (km/h)",
        "is_weather_related": "Inclement Weather Flag",
        "severity_num": "Accident Severity Level",
        "casualties": "Casualties Count"
    }

    corr_matrix = df[features].corr().round(3)
    
    matrix_data = []
    for row_feat in features:
        row_vals = []
        for col_feat in features:
            val = float(corr_matrix.loc[row_feat, col_feat])
            row_vals.append(val)
        matrix_data.append({
            "feature": friendly_names[row_feat],
            "values": row_vals
        })

    return jsonify({
        "labels": [friendly_names[f] for f in features],
        "matrix": matrix_data
    })

@app.route("/api/temporal", methods=["GET"])
def api_temporal():
    city = request.args.get("city", "bengaluru")
    df = get_df_for_city(city)

    # Monthly trends (Ordered Jan - Dec)
    months_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    monthly_data = []
    for m in months_order:
        m_df = df[df["month_name"] == m]
        if not m_df.empty:
            monthly_data.append({
                "month": m,
                "total": len(m_df),
                "weather_related": int((m_df["is_weather_related"] == 1).sum()),
                "avg_rainfall": round(float(m_df["precipitation_mm_hr"].mean()), 2),
                "fatalities": int((m_df["severity"] == "Fatal").sum())
            })
        else:
            monthly_data.append({"month": m, "total": 0, "weather_related": 0, "avg_rainfall": 0, "fatalities": 0})

    # Hourly distribution (0-23)
    hourly_data = []
    for h in range(24):
        h_df = df[df["hour"] == h]
        hourly_data.append({
            "hour": h,
            "label": f"{h:02d}:00",
            "total": len(h_df),
            "rain": int(h_df["weather_condition"].str.contains("Rain|Thunderstorm", na=False).sum()),
            "fog": int(h_df["weather_condition"].str.contains("Fog", na=False).sum()),
            "clear": int(h_df["weather_condition"].str.contains("Clear", na=False).sum())
        })

    # Road surface breakdown
    surface_stats = df["road_surface"].value_counts().to_dict()

    return jsonify({
        "monthly": monthly_data,
        "hourly": hourly_data,
        "road_surface_distribution": surface_stats
    })

@app.route("/api/geospatial", methods=["GET"])
def api_geospatial():
    city = request.args.get("city", "bengaluru")
    weather_filter = request.args.get("weather", "all")
    severity_filter = request.args.get("severity", "all")
    
    df = get_df_for_city(city)

    if weather_filter != "all":
        if weather_filter == "rain":
            df = df[df["weather_condition"].str.contains("Rain|Thunderstorm", na=False)]
        elif weather_filter == "fog":
            df = df[df["weather_condition"].str.contains("Fog", na=False)]
        elif weather_filter == "clear":
            df = df[df["weather_condition"].str.contains("Clear", na=False)]
        elif weather_filter == "waterlogged":
            df = df[df["road_surface"].str.contains("Waterlogged", na=False)]

    if severity_filter != "all":
        df = df[df["severity"] == severity_filter]

    # City centers
    centers = {
        "bengaluru": [12.9716, 77.5946],
        "delhi": [28.6139, 77.2090],
        "mumbai": [19.0760, 72.8777]
    }
    city_center = centers.get(city.lower(), [12.9716, 77.5946])

    # Sample up to 600 points for smooth map rendering
    sample_df = df.sample(min(600, len(df)), random_state=42) if len(df) > 600 else df
    
    points = []
    for _, row in sample_df.iterrows():
        points.append({
            "id": row["accident_id"],
            "lat": float(row["latitude"]),
            "lng": float(row["longitude"]),
            "location": row["location_name"],
            "road_type": row["road_type"],
            "severity": row["severity"],
            "weather": row["weather_condition"],
            "surface": row["road_surface"],
            "vehicle": row["primary_vehicle"],
            "mechanism": row["collision_mechanism"],
            "rain_mm": float(row["precipitation_mm_hr"]),
            "visibility_m": float(row["visibility_m"]),
            "casualties": int(row["casualties"]),
            "timestamp": row["timestamp"]
        })

    # Hotspot aggregation rankings
    hotspot_ranks = df.groupby("location_name").agg(
        total_accidents=("accident_id", "count"),
        fatal_accidents=("severity", lambda x: (x == "Fatal").sum()),
        weather_accidents=("is_weather_related", "sum"),
        lat=("latitude", "mean"),
        lng=("longitude", "mean"),
        road_type=("road_type", "first")
    ).reset_index()

    hotspot_ranks["risk_index"] = (hotspot_ranks["total_accidents"] * 0.4 + hotspot_ranks["fatal_accidents"] * 1.5 + hotspot_ranks["weather_accidents"] * 0.6).round(1)
    hotspots_list = hotspot_ranks.sort_values(by="risk_index", ascending=False).to_dict(orient="records")

    return jsonify({
        "center": city_center,
        "total_matched": len(df),
        "points": points,
        "hotspots": hotspots_list
    })

@app.route("/api/predict", methods=["POST"])
def api_predict():
    global ml_model
    if ml_model is None:
        if os.path.exists(MODEL_PATH):
            ml_model = AccidentRiskModel(model_path=MODEL_PATH)
            ml_model.load()
        else:
            return jsonify({"error": "ML model is still training or file not found. Please refresh shortly."}), 503

    try:
        data = request.json
        input_data = {
            "precipitation_mm_hr": float(data.get("precipitation_mm_hr", 0.0)),
            "visibility_m": float(data.get("visibility_m", 4500.0)),
            "temperature_c": float(data.get("temperature_c", 26.0)),
            "humidity_pct": float(data.get("humidity_pct", 60.0)),
            "wind_speed_kmh": float(data.get("wind_speed_kmh", 15.0)),
            "weather_condition": str(data.get("weather_condition", "Clear / Sunny")),
            "road_surface": str(data.get("road_surface", "Dry")),
            "lighting": str(data.get("lighting", "Daylight")),
            "primary_vehicle": str(data.get("primary_vehicle", "Two-Wheeler (Motorcycle/Scooter)")),
            "hour": int(data.get("hour", 18)),
            "is_weekend": int(data.get("is_weekend", 0))
        }

        result = ml_model.predict(input_data)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/export-csv", methods=["GET"])
def api_export_csv():
    city = request.args.get("city", "bengaluru")
    df = get_df_for_city(city)
    
    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename={city}_accident_weather_data.csv"}
    )

if __name__ == "__main__":
    print("Starting Indian City Weather-Accident Analysis App on http://127.0.0.1:5000 ...")
    app.run(host="0.0.0.0", port=5000, debug=True)
