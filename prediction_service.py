import time
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import database_manager
import ims_api_handler
import data_processor
import random


def predict_dew(data_from_processor):
    """
    מקבלת נתונים מעובדים ומבצעת חיזוי להיווצרות טל.
    כרגע משתמשת באלגוריתם רנדומלי פשוט בתור Placeholder.

    Args:
        data_from_processor (DataFrame): DataFrame שהתקבל מהקובץ data_processor.py.

    Returns:
        dict: מילון המכיל את תוצאת החיזוי ('prediction') והסבירות ('probability').
    """
    print("\n  הדפסה מתוך הקובץ prediction_service.py:")
    print("  הנתונים התקבלו מהקובץ data_processor.py.")
    print("  כאן יופעל אלגוריתם החיזוי על הנתונים.")
    print("  ------------------------------------------------")

    try:
        # --- לוגיקת חיזוי רנדומלית (Placeholder) ---
        is_dew_expected = random.choice([True, False])

        if is_dew_expected:
            prediction = "High chance of dew"
            probability = round(random.uniform(70.0, 95.0), 1)
        else:
            prediction = "No dew expected"
            probability = round(random.uniform(5.0, 30.0), 1)

        result = {
            'prediction': prediction,
            'probability': probability,
        }

        print(f"  תוצאת החיזוי: {result['prediction']} (סבירות של {result['probability']}%)")
        print("  ------------------------------------------------")

        return result

    except Exception as e:
        print(f"      ERROR in dew prediction: {e}")
        return {
            'prediction': 'Prediction Failed',
            'probability': 0.0,
        }


def run_prediction_cycle():
    """Executes one cycle of predictions for all users."""
    print(f"\n--- Running Prediction Cycle: {datetime.now()} ---")
    users = database_manager.get_all_users()
    if not users:
        print("No users to process.")
        return

    for user_id, email, station_id in users:
        print(f"\nProcessing for {email}, Station ID: {station_id}")
        date_to_fetch = (datetime.now() - timedelta(days=1)).strftime("%Y/%m/%d")
        raw_data = ims_api_handler.get_daily_data_for_station(station_id, date_to_fetch)
        if raw_data is None:
            print(f"Failed to get raw data for station {station_id}. Skipping.")
            continue

        processed_data = data_processor.process_raw_data_for_model(raw_data, station_id)

        if processed_data is None:
            print(f"Failed to process data for station {station_id}. Skipping.")
            continue

        dew_prediction_result = predict_dew(processed_data)
        print(f"  Prediction Result: {dew_prediction_result['prediction']} ({dew_prediction_result['probability']}%)")


def start_prediction_loop():
    """Runs the prediction cycle in an infinite loop with a delay."""
    while True:
        run_prediction_cycle()
        sleep_duration = 24 * 60 * 60
        print(
            f"\n--- Cycle Finished. Sleeping for 24 hours. Next run at {datetime.now() + timedelta(seconds=sleep_duration)} ---")
        time.sleep(sleep_duration)