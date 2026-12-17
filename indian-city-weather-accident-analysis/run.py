import os
import sys

def main():
    print("=" * 70)
    print("Indian City Weather & Road Accident Frequency Analysis Platform")
    print("=" * 70)

    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(current_dir, "data")
    bengaluru_data = os.path.join(data_dir, "bengaluru_accidents_weather.csv")
    model_file = os.path.join(data_dir, "accident_model.joblib")

    # Step 1: Ensure dataset exists
    if not os.path.exists(bengaluru_data):
        print("\n[1/3] Generating realistic urban accident & weather datasets...")
        from data_generator import generate_and_save_all_datasets
        generate_and_save_all_datasets(data_dir)
    else:
        print("\n[1/3] Datasets verified in data/ directory.")

    # Step 2: Ensure trained model exists
    if not os.path.exists(model_file):
        print("\n[2/3] Training Accident Severity & Hazard Risk ML Models...")
        import pandas as pd
        from model import AccidentRiskModel
        combined_file = os.path.join(data_dir, "combined_accidents_weather.csv")
        df = pd.read_csv(combined_file)
        model = AccidentRiskModel(model_path=model_file)
        model.train(df)
    else:
        print("\n[2/3] Pre-trained Scikit-Learn Model verified.")

    # Step 3: Launch Flask application
    print("\n[3/3] Launching Web Application...")
    print("\n -> Application running at: http://127.0.0.1:5000")
    print(" -> Press Ctrl+C to terminate the server.\n")
    
    from app import app
    app.run(host="0.0.0.0", port=5000, debug=False)

if __name__ == "__main__":
    main()
