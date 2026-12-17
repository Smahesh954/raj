import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

def generate_city_dataset(city_name="Bengaluru", num_records=3500, random_seed=42):
    """
    Generates realistic, empirically grounded accident and meteorological data
    for a selected Indian metropolitan city (Bengaluru, Delhi, or Mumbai)
    reflecting real-world MoRTH (Ministry of Road Transport and Highways) patterns
    and IMD (India Meteorological Department) weather profiles.
    """
    np.random.seed(random_seed)
    random.seed(random_seed)

    # City-specific spatial and meteorological profiles
    city_profiles = {
        "Bengaluru": {
            "center": (12.9716, 77.5946),
            "hotspots": [
                {"name": "Silk Board Junction", "lat": 12.9176, "lng": 77.6238, "weight": 1.4, "type": "Major Arterial / Flyover"},
                {"name": "Outer Ring Road (Bellandur-Marathahalli)", "lat": 12.9372, "lng": 77.6946, "weight": 1.5, "type": "IT Corridor Express Highway"},
                {"name": "Hebbal Flyover Junction", "lat": 13.0358, "lng": 77.5970, "weight": 1.3, "type": "Airport Elevated Corridor"},
                {"name": "Tin Factory (K.R. Puram)", "lat": 13.0039, "lng": 77.6698, "weight": 1.35, "type": "Bottleneck Junction"},
                {"name": "Electronic City Elevated Tollway", "lat": 12.8452, "lng": 77.6602, "weight": 1.2, "type": "Elevated Expressway"},
                {"name": "Hosur Road - Bommanahalli Stretch", "lat": 12.9080, "lng": 77.6253, "weight": 1.25, "type": "National Highway 44"},
                {"name": "Mysore Road (Satellite Bus Stand)", "lat": 12.9538, "lng": 77.5457, "weight": 1.15, "type": "Interstate Arterial"},
                {"name": "Goraguntepalya Junction (Tumkur Road)", "lat": 13.0289, "lng": 77.5414, "weight": 1.3, "type": "Industrial Freight Corridor"},
                {"name": "Bannerghatta Road (Dairy Circle)", "lat": 12.9352, "lng": 77.5985, "weight": 1.1, "type": "Radial Arterial"},
                {"name": "Old Madras Road (Indiranagar 100ft)", "lat": 12.9784, "lng": 77.6408, "weight": 1.05, "type": "Commercial Corridor"}
            ],
            # Weather pattern: Strong Southwest Monsoon (Jun-Sep), Northeast Monsoon (Oct-Nov), Mild Winter (Dec-Jan)
            "climate": {
                "monsoon_months": [6, 7, 8, 9, 10, 11],
                "heavy_rain_prob_monsoon": 0.28,
                "fog_months": [12, 1],
                "fog_prob_winter": 0.12,
                "summer_months": [3, 4, 5]
            }
        },
        "Delhi": {
            "center": (28.6139, 77.2090),
            "hotspots": [
                {"name": "Mukarba Chowk (GT Karnal Road)", "lat": 28.7360, "lng": 77.1590, "weight": 1.5, "type": "NH-1 Junction"},
                {"name": "Kashmere Gate ISBT", "lat": 28.6675, "lng": 77.2285, "weight": 1.35, "type": "Interstate Bus Terminal"},
                {"name": "DND Flyway (Yamuna Stretch)", "lat": 28.5830, "lng": 77.2740, "weight": 1.45, "type": "High Speed Expressway"},
                {"name": "Ring Road - AIIMS & Safdarjung Stretch", "lat": 28.5700, "lng": 77.2100, "weight": 1.25, "type": "Inner Ring Road"},
                {"name": "Peeragarhi Chowk (Rohtak Road)", "lat": 28.6795, "lng": 77.0935, "weight": 1.3, "type": "Outer Ring Road Intersection"},
                {"name": "Signature Bridge Approach", "lat": 28.7180, "lng": 77.2320, "weight": 1.2, "type": "River Crossing Expressway"},
                {"name": "Anand Vihar Border", "lat": 28.6470, "lng": 77.3160, "weight": 1.25, "type": "Transit Hub"},
                {"name": "Badarpur Flyover (Mathura Road)", "lat": 28.5030, "lng": 77.3010, "weight": 1.15, "type": "Industrial Highway"}
            ],
            # Climate: Severe winter fog/smog (Dec-Jan) with <50m visibility, extreme summer (Apr-Jun), moderate monsoon (Jul-Aug)
            "climate": {
                "monsoon_months": [7, 8, 9],
                "heavy_rain_prob_monsoon": 0.22,
                "fog_months": [11, 12, 1, 2],
                "fog_prob_winter": 0.38,
                "summer_months": [4, 5, 6]
            }
        },
        "Mumbai": {
            "center": (19.0760, 72.8777),
            "hotspots": [
                {"name": "Western Express Highway (Goregaon Hub)", "lat": 19.1646, "lng": 72.8523, "weight": 1.5, "type": "Metropolitan Expressway"},
                {"name": "Eastern Freeway (Wadala Ramp)", "lat": 19.0215, "lng": 72.8687, "weight": 1.35, "type": "Elevated Expressway"},
                {"name": "Sion Circle Junction", "lat": 19.0390, "lng": 72.8619, "weight": 1.4, "type": "Low-lying Flood Zone"},
                {"name": "Amar Mahal Junction (Chembur)", "lat": 19.0667, "lng": 72.9015, "weight": 1.3, "type": "Major Intersection"},
                {"name": "Bandra-Worli Sea Link Approach", "lat": 19.0350, "lng": 72.8180, "weight": 1.25, "type": "Coastal High-Speed Causeway"},
                {"name": "Kalanagar Junction (Bandra East)", "lat": 19.0600, "lng": 72.8480, "weight": 1.2, "type": "BKC Connector"}
            ],
            "climate": {
                "monsoon_months": [6, 7, 8, 9],
                "heavy_rain_prob_monsoon": 0.45,
                "fog_months": [],
                "fog_prob_winter": 0.02,
                "summer_months": [3, 4, 5]
            }
        }
    }

    profile = city_profiles.get(city_name, city_profiles["Bengaluru"])
    hotspots = profile["hotspots"]
    climate = profile["climate"]

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2025, 12, 31)
    date_range_days = (end_date - start_date).days

    records = []
    
    vehicle_types = ["Two-Wheeler (Motorcycle/Scooter)", "Four-Wheeler (Car/Cab/SUV)", "Auto-Rickshaw", "Heavy Vehicle (Bus/Truck)", "Pedestrian / Cyclist"]
    vehicle_weights = [0.54, 0.26, 0.10, 0.06, 0.04]  # Empirical Indian urban breakdown (2-wheelers dominate)

    for i in range(1, num_records + 1):
        # Pick date and time
        random_day = random.randint(0, date_range_days)
        incident_date = start_date + timedelta(days=random_day)
        month = incident_date.month
        
        # Indian peak traffic hours (8am-11am morning rush, 5pm-10pm evening rush)
        hour_weights = [
            0.02, 0.015, 0.015, 0.02, 0.025, 0.03,  # 00:00 - 05:00 (Late night/early morn)
            0.04, 0.06, 0.08, 0.09, 0.06, 0.05,     # 06:00 - 11:00 (Morning peak)
            0.04, 0.04, 0.04, 0.05, 0.06, 0.08,     # 12:00 - 17:00 (Afternoon)
            0.09, 0.08, 0.07, 0.05, 0.035, 0.03     # 18:00 - 23:00 (Evening peak)
        ]
        hour = np.random.choice(range(24), p=hour_weights / np.sum(hour_weights))
        minute = random.randint(0, 59)
        incident_time = incident_date.replace(hour=hour, minute=minute)
        
        # Weather condition modeling based on city and month
        weather_condition = "Clear / Sunny"
        precipitation = 0.0  # mm/hr
        visibility = 4500.0  # meters
        temp_c = 26.0
        humidity = 55.0
        wind_speed = 12.0  # km/h

        # Base temperature by month & city
        if city_name == "Bengaluru":
            temp_c = round(random.uniform(19.0, 34.0) if month in climate["summer_months"] else random.uniform(16.0, 29.0), 1)
        elif city_name == "Delhi":
            temp_c = round(random.uniform(33.0, 44.0) if month in climate["summer_months"] else (random.uniform(8.0, 21.0) if month in climate["fog_months"] else random.uniform(22.0, 32.0)), 1)
        else: # Mumbai
            temp_c = round(random.uniform(27.0, 35.0), 1)

        # Weather occurrence logic
        is_monsoon = month in climate["monsoon_months"]
        is_fog_season = month in climate["fog_months"]

        dice = random.random()
        if is_monsoon:
            if dice < climate["heavy_rain_prob_monsoon"]:
                weather_condition = random.choice(["Heavy Monsoon Rain", "Thunderstorm"])
                precipitation = round(random.uniform(25.0, 85.0), 1)
                visibility = round(random.uniform(350.0, 1100.0), 0)
                humidity = round(random.uniform(85.0, 99.0), 1)
                wind_speed = round(random.uniform(25.0, 55.0), 1)
            elif dice < 0.65:
                weather_condition = random.choice(["Moderate Rain", "Light Drizzle / Rain"])
                precipitation = round(random.uniform(2.5, 22.0), 1)
                visibility = round(random.uniform(1200.0, 2800.0), 0)
                humidity = round(random.uniform(75.0, 92.0), 1)
                wind_speed = round(random.uniform(15.0, 32.0), 1)
            else:
                weather_condition = "Overcast / Cloudy"
                precipitation = round(random.uniform(0.0, 1.2), 1)
                visibility = round(random.uniform(2500.0, 4000.0), 0)
                humidity = round(random.uniform(65.0, 80.0), 1)
                wind_speed = round(random.uniform(10.0, 22.0), 1)
        elif is_fog_season:
            if dice < climate["fog_prob_winter"] and (hour <= 9 or hour >= 21):
                weather_condition = random.choice(["Dense Fog / Winter Smog", "Moderate Fog"])
                visibility = round(random.uniform(35.0, 250.0), 0) if "Dense" in weather_condition else round(random.uniform(250.0, 650.0), 0)
                humidity = round(random.uniform(85.0, 98.0), 1)
                wind_speed = round(random.uniform(3.0, 10.0), 1)
            else:
                weather_condition = random.choice(["Clear / Sunny", "Haze / Smog", "Partly Cloudy"])
                visibility = round(random.uniform(1500.0, 4500.0), 0)
                humidity = round(random.uniform(40.0, 70.0), 1)
        else:
            # Fair weather seasons
            if dice < 0.10:
                weather_condition = "Light Drizzle / Rain"
                precipitation = round(random.uniform(0.5, 6.0), 1)
                visibility = round(random.uniform(2000.0, 3500.0), 0)
                humidity = round(random.uniform(65.0, 80.0), 1)
            else:
                weather_condition = "Clear / Sunny" if (hour >= 6 and hour <= 18) else "Clear / Night"
                visibility = round(random.uniform(4000.0, 6000.0), 0)
                humidity = round(random.uniform(35.0, 65.0), 1)

        # Select Hotspot location with weighted spatial jitter
        hotspot_weights = [h["weight"] for h in hotspots]
        chosen_spot = random.choices(hotspots, weights=hotspot_weights, k=1)[0]
        
        # Add realistic micro-spatial jitter (within 300 - 800m of the corridor)
        lat_jitter = np.random.normal(0, 0.004)
        lng_jitter = np.random.normal(0, 0.004)
        incident_lat = round(chosen_spot["lat"] + lat_jitter, 5)
        incident_lng = round(chosen_spot["lng"] + lng_jitter, 5)
        location_name = chosen_spot["name"]
        road_type = chosen_spot["type"]

        # Road surface condition driven by precipitation & urban drainage
        if precipitation >= 25.0:
            road_surface = np.random.choice(["Waterlogged / Flooded", "Wet & Pothole-ridden", "Slippery Mud / Slush"], p=[0.55, 0.35, 0.10])
        elif precipitation > 1.0:
            road_surface = np.random.choice(["Wet & Pothole-ridden", "Wet Surface", "Slippery Mud / Slush"], p=[0.40, 0.45, 0.15])
        elif weather_condition in ["Dense Fog / Winter Smog", "Moderate Fog"]:
            road_surface = np.random.choice(["Damp / Dew Surface", "Dry"], p=[0.60, 0.40])
        else:
            road_surface = "Dry"

        # Vehicle involvement
        primary_vehicle = np.random.choice(vehicle_types, p=vehicle_weights)
        secondary_vehicle = random.choice(vehicle_types + ["Fixed Object / Divider / Tree", "None (Self-skid)"])

        # Lighting conditions
        if 6 <= hour <= 17:
            lighting = "Daylight" if "Fog" not in weather_condition and "Thunderstorm" not in weather_condition else "Dim / Reduced Daylight"
        elif (18 <= hour <= 23) or (0 <= hour <= 5):
            lighting = np.random.choice(["Streetlights Operational", "Defective / Poor Streetlights", "Dark / Unlit"], p=[0.65, 0.25, 0.10])

        # Collision Mechanism
        if "Waterlogged" in road_surface or "Slippery" in road_surface or "Pothole" in road_surface:
            collision_mechanism = np.random.choice(
                ["Loss of Control / Skidding", "Pothole Impact / Throw-off", "Rear-end Collision", "Head-on Collision"],
                p=[0.45, 0.30, 0.15, 0.10]
            )
        elif "Fog" in weather_condition and visibility < 150:
            collision_mechanism = np.random.choice(
                ["Multi-vehicle Rear-end Pile-up", "Fixed Object / Divider Crash", "Head-on Collision", "Pedestrian Collision"],
                p=[0.50, 0.25, 0.15, 0.10]
            )
        else:
            collision_mechanism = np.random.choice(
                ["Rear-end Collision", "Side-swipe / Lane Cut", "Intersection T-bone", "Loss of Control / Skidding", "Pedestrian Hit"],
                p=[0.32, 0.28, 0.18, 0.12, 0.10]
            )

        # Severity calculation (Empirical Risk Synthesis)
        # Weather hazard multiplier:
        hazard_score = 1.0
        if precipitation > 20.0:
            hazard_score *= 1.8
        elif precipitation > 2.0:
            hazard_score *= 1.35
            
        if visibility < 100:
            hazard_score *= 2.3
        elif visibility < 500:
            hazard_score *= 1.5

        if "Waterlogged" in road_surface or "Pothole" in road_surface:
            hazard_score *= 1.4

        if primary_vehicle == "Two-Wheeler (Motorcycle/Scooter)":
            hazard_score *= 1.5  # High vulnerability in rain/potholes in Indian roads

        if lighting in ["Dark / Unlit", "Defective / Poor Streetlights"]:
            hazard_score *= 1.3

        if hour >= 22 or hour <= 4:
            hazard_score *= 1.25  # Night speed differential

        # Determine severity
        fatal_prob = min(0.35, 0.07 * hazard_score)
        grievous_prob = min(0.48, 0.25 * hazard_score)
        minor_prob = max(0.17, 1.0 - (fatal_prob + grievous_prob))
        
        # Normalize
        total_p = fatal_prob + grievous_prob + minor_prob
        severity = np.random.choice(
            ["Fatal", "Grievous Injury", "Minor Injury / Property Damage"],
            p=[fatal_prob / total_p, grievous_prob / total_p, minor_prob / total_p]
        )

        casualties = 1
        if severity == "Fatal":
            casualties = np.random.choice([1, 2, 3], p=[0.82, 0.14, 0.04])
        elif severity == "Grievous Injury":
            casualties = np.random.choice([1, 2, 3], p=[0.70, 0.24, 0.06])
        else:
            casualties = np.random.choice([0, 1], p=[0.40, 0.60])

        record = {
            "accident_id": f"ACC-{city_name[:3].upper()}-{2024 + (random_day // 365)}-{i:05d}",
            "city": city_name,
            "timestamp": incident_time.strftime("%Y-%m-%d %H:%M:%S"),
            "date": incident_date.strftime("%Y-%m-%d"),
            "year": incident_date.year,
            "month": month,
            "month_name": incident_date.strftime("%b"),
            "day_of_week": incident_date.strftime("%A"),
            "is_weekend": 1 if incident_date.weekday() >= 5 else 0,
            "hour": hour,
            "time_period": "Morning Peak (8-11)" if 8 <= hour <= 11 else ("Evening Peak (17-21)" if 17 <= hour <= 21 else ("Night (22-05)" if (hour >= 22 or hour <= 5) else "Off-Peak Daytime")),
            "location_name": location_name,
            "road_type": road_type,
            "latitude": incident_lat,
            "longitude": incident_lng,
            "weather_condition": weather_condition,
            "precipitation_mm_hr": precipitation,
            "visibility_m": visibility,
            "temperature_c": temp_c,
            "humidity_pct": humidity,
            "wind_speed_kmh": wind_speed,
            "road_surface": road_surface,
            "lighting": lighting,
            "primary_vehicle": primary_vehicle,
            "secondary_vehicle": secondary_vehicle,
            "collision_mechanism": collision_mechanism,
            "severity": severity,
            "casualties": casualties,
            "is_weather_related": 1 if (precipitation > 0.5 or visibility < 1000 or "Waterlogged" in road_surface or "Slippery" in road_surface or "Fog" in weather_condition) else 0
        }
        records.append(record)

    df = pd.DataFrame(records)
    return df

def generate_and_save_all_datasets(data_dir):
    os.makedirs(data_dir, exist_ok=True)
    cities = ["Bengaluru", "Delhi", "Mumbai"]
    all_dfs = []
    
    for city in cities:
        print(f"Generating realistic dataset for {city}...")
        df_city = generate_city_dataset(city_name=city, num_records=3500)
        city_file = os.path.join(data_dir, f"{city.lower()}_accidents_weather.csv")
        df_city.to_csv(city_file, index=False)
        all_dfs.append(df_city)
        print(f"Saved {len(df_city)} records to {city_file}")

    combined_df = pd.concat(all_dfs, ignore_index=True)
    combined_file = os.path.join(data_dir, "combined_accidents_weather.csv")
    combined_df.to_csv(combined_file, index=False)
    print(f"Combined dataset saved to {combined_file} with {len(combined_df)} records.")
    return combined_df

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_folder = os.path.join(current_dir, "data")
    generate_and_save_all_datasets(data_folder)
