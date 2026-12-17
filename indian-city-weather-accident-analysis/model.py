import os
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, accuracy_score

class AccidentRiskModel:
    def __init__(self, model_path=None):
        self.model_path = model_path
        self.severity_pipeline = None
        self.risk_score_pipeline = None
        self.feature_columns = [
            "precipitation_mm_hr",
            "visibility_m",
            "temperature_c",
            "humidity_pct",
            "wind_speed_kmh",
            "weather_condition",
            "road_surface",
            "lighting",
            "primary_vehicle",
            "hour",
            "is_weekend"
        ]

    def build_preprocessor(self):
        numeric_features = [
            "precipitation_mm_hr",
            "visibility_m",
            "temperature_c",
            "humidity_pct",
            "wind_speed_kmh",
            "hour",
            "is_weekend"
        ]
        categorical_features = [
            "weather_condition",
            "road_surface",
            "lighting",
            "primary_vehicle"
        ]
        preprocessor = ColumnTransformer(
            transformers=[
                ("num", "passthrough", numeric_features),
                ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features)
            ]
        )
        return preprocessor

    def train(self, df):
        print("Training Accident Severity & Risk Models...")
        preprocessor = self.build_preprocessor()

        # Severity Classifier
        # Target: Severity (Minor Injury / Property Damage, Grievous Injury, Fatal)
        X = df[self.feature_columns]
        y_sev = df["severity"]

        # Calculate an empirical risk score target (0 to 100) based on severity, casualties & hazardous conditions
        # Minor = 25, Grievous = 60, Fatal = 95 + casualties boost + weather factor
        risk_scores = []
        for _, row in df.iterrows():
            base = 25 if "Minor" in row["severity"] else (65 if "Grievous" in row["severity"] else 92)
            cas_boost = (row["casualties"] - 1) * 4
            weather_boost = 6 if row["is_weather_related"] == 1 else 0
            rain_boost = min(10, row["precipitation_mm_hr"] * 0.2)
            fog_boost = 8 if row["visibility_m"] < 300 else 0
            score = min(100.0, max(5.0, base + cas_boost + weather_boost + rain_boost + fog_boost + np.random.normal(0, 2)))
            risk_scores.append(round(score, 1))

        y_risk = np.array(risk_scores)

        # Split
        X_train, X_test, y_train_sev, y_test_sev, y_train_risk, y_test_risk = train_test_split(
            X, y_sev, y_risk, test_size=0.2, random_state=42
        )

        # 1. Pipeline for Severity
        self.severity_pipeline = Pipeline([
            ("preprocessor", preprocessor),
            ("classifier", RandomForestClassifier(n_estimators=120, max_depth=12, random_state=42, class_weight="balanced"))
        ])
        self.severity_pipeline.fit(X_train, y_train_sev)

        # 2. Pipeline for Risk Score (0-100)
        self.risk_score_pipeline = Pipeline([
            ("preprocessor", self.build_preprocessor()),
            ("regressor", GradientBoostingRegressor(n_estimators=100, max_depth=5, random_state=42))
        ])
        self.risk_score_pipeline.fit(X_train, y_train_risk)

        # Evaluate
        preds_sev = self.severity_pipeline.predict(X_test)
        acc = accuracy_score(y_test_sev, preds_sev)
        print(f"Severity Model Test Accuracy: {acc:.3f}")
        print("Classification Report:")
        print(classification_report(y_test_sev, preds_sev))

        if self.model_path:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            joblib.dump({
                "severity_pipeline": self.severity_pipeline,
                "risk_score_pipeline": self.risk_score_pipeline,
                "feature_columns": self.feature_columns
            }, self.model_path)
            print(f"Model saved to {self.model_path}")

    def load(self):
        if not self.model_path or not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Model file not found at {self.model_path}")
        data = joblib.load(self.model_path)
        self.severity_pipeline = data["severity_pipeline"]
        self.risk_score_pipeline = data["risk_score_pipeline"]
        self.feature_columns = data["feature_columns"]
        print("Model loaded successfully.")

    def predict(self, input_dict):
        """
        Input dictionary with keys:
        - precipitation_mm_hr (float)
        - visibility_m (float)
        - temperature_c (float)
        - humidity_pct (float)
        - wind_speed_kmh (float)
        - weather_condition (str)
        - road_surface (str)
        - lighting (str)
        - primary_vehicle (str)
        - hour (int)
        - is_weekend (int)
        """
        df_input = pd.DataFrame([input_dict])
        
        # Predict severity and class probabilities
        pred_severity = self.severity_pipeline.predict(df_input)[0]
        severity_classes = list(self.severity_pipeline.classes_)
        severity_probs = self.severity_pipeline.predict_proba(df_input)[0]
        prob_dict = {cls: round(float(prob) * 100, 1) for cls, prob in zip(severity_classes, severity_probs)}
        
        # Predict risk score
        pred_risk_score = float(self.risk_score_pipeline.predict(df_input)[0])
        pred_risk_score = round(max(5.0, min(99.0, pred_risk_score)), 1)

        # Risk tier
        if pred_risk_score >= 75.0:
            risk_tier = "Critical Hazard (Severe Warning)"
            tier_badge = "critical"
        elif pred_risk_score >= 55.0:
            risk_tier = "High Alert"
            tier_badge = "high"
        elif pred_risk_score >= 35.0:
            risk_tier = "Moderate Caution"
            tier_badge = "moderate"
        else:
            risk_tier = "Low / Standard Risk"
            tier_badge = "low"

        # Determine top contributing hazard factors
        contributing_factors = []
        if input_dict.get("precipitation_mm_hr", 0) > 25.0:
            contributing_factors.append("Torrential rainfall inducing hydroplaning and high braking distance")
        elif input_dict.get("precipitation_mm_hr", 0) > 5.0:
            contributing_factors.append("Active precipitation reducing road friction")

        if input_dict.get("visibility_m", 5000) < 150.0:
            contributing_factors.append(f"Severely impaired optical visibility ({input_dict.get('visibility_m')}m) triggering high pile-up probability")
        elif input_dict.get("visibility_m", 5000) < 600.0:
            contributing_factors.append("Reduced forward sightline distance in fog/heavy cloud")

        if "Waterlogged" in input_dict.get("road_surface", ""):
            contributing_factors.append("Waterlogged surface concealing potholes and inducing vehicle pull")
        elif "Pothole" in input_dict.get("road_surface", "") or "Slippery" in input_dict.get("road_surface", ""):
            contributing_factors.append("Sub-optimal friction & pothole hazards on roadway")

        if "Two-Wheeler" in input_dict.get("primary_vehicle", ""):
            contributing_factors.append("High vulnerability of two-wheelers to skidding and destabilization on wet asphalt")

        if input_dict.get("lighting") in ["Dark / Unlit", "Defective / Poor Streetlights"]:
            contributing_factors.append("Inadequate municipal illumination compounding visibility degradation")

        if not contributing_factors:
            contributing_factors.append("Normal baseline driving parameters under fair conditions")

        # Advisory generation based on Indian conditions
        advisory = []
        if "Waterlogged" in input_dict.get("road_surface", "") or input_dict.get("precipitation_mm_hr", 0) > 20:
            advisory.append("Traffic Police Advisory: Activate low-gear crawl protocols, avoid subway underpasses prone to submergence.")
            advisory.append("Commuter Guideline: 2-wheelers should avoid center-lane manhole covers and sudden acceleration.")
        if input_dict.get("visibility_m", 5000) < 300:
            advisory.append("Highway Patrol: Deploy yellow fog flashers, mandate 30 km/h ceiling on express corridors.")
            advisory.append("Driver Guideline: Use low-beam fog lights; do NOT use high-beam hazard flashers while in moving lanes.")
        if "Two-Wheeler" in input_dict.get("primary_vehicle", "") and input_dict.get("precipitation_mm_hr", 0) > 0:
            advisory.append("Rider Alert: Wet road painted markings (zebra crossings/lane stripes) lose 80% friction when wet. Maintain 4-second following distance.")

        return {
            "risk_score": pred_risk_score,
            "risk_tier": risk_tier,
            "tier_badge": tier_badge,
            "predicted_severity": pred_severity,
            "severity_probabilities": prob_dict,
            "contributing_factors": contributing_factors[:3],
            "actionable_advisories": advisory if advisory else ["Maintain designated urban speed limits and helmet/seatbelt protocols."]
        }

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    combined_file = os.path.join(current_dir, "data", "combined_accidents_weather.csv")
    model_file = os.path.join(current_dir, "data", "accident_model.joblib")
    
    if os.path.exists(combined_file):
        df = pd.read_csv(combined_file)
        model = AccidentRiskModel(model_path=model_file)
        model.train(df)
    else:
        print(f"Data file not found at {combined_file}. Run data_generator.py first.")
