from flask import Flask, render_template, request, redirect, url_for, flash
import database_manager
import ims_api_handler
import data_processor
import prediction_service
# import sendgrid_mailer  # לא בשימוש יותר - עבר את המגבלה החינמית לשליחת מיילים אז שמתי בהערה
import mailjet_service  # שירות המייל החדש
import threading
import time
import os
from datetime import datetime
import traceback
import schedule

app = Flask(__name__)
app.secret_key = os.urandom(24)


def start_scheduled_service():
    """Schedules and runs the daily prediction cycle."""
    schedule.every().day.at("09:50:00").do(run_daily_prediction_cycle)
    print("המשימה היומית תוכננה לרוץ כל יום בשעה 09:50.")

    while True:
        schedule.run_pending()
        time.sleep(60)


def process_user_prediction_and_send_email(user):
    """Processes prediction for a single user and sends an email alert."""
    try:
        user_id, email, first_name, last_name, station_id, station_name, phone = user
        user_full_name = f"{first_name or ''} {last_name or ''}".strip() or email

        print(f"  - מייל: {email}")
        print(f"  - טלפון: {phone or 'לא הוזן'}")
        print(f"  - שם מלא: {user_full_name}")
        print(f"  - מספר תחנה: {station_id}")
        print(f"  - שם תחנה: {station_name}")
        print("--------------------------------------------------")

        # debug print

        print("  שלב 3: פנייה לקובץ ims_api_handler.py לקבלת נתונים משירות המטאורולוגי...")

        # get the latest data for the user's station
        raw_station_data = ims_api_handler.get_latest_data_for_station(station_id)

        if raw_station_data is None or raw_station_data.empty:
            print(f"      ERROR: cant get station data {station_id}")
            return

        #debug print
        print("\n  שלב 4: העברת הנתונים לעיבוד בקובץ data_processor.py...")
        processed_data = data_processor.process_raw_data_for_model(raw_station_data, station_id)

        if processed_data is None or processed_data.empty:
            return

        #debug print
        print("\n  שלב 5: העברת הנתונים המעובדים לקבלת חיזוי בקובץ prediction_service.py...")
        prediction_result = prediction_service.predict_dew(processed_data)
        print("--------------------------------------------------")

        is_dew_expected = prediction_result['probability'] > 50.0

        # שימוש ב-mailjet_service במקום sendgrid_mailer
        _, email_content = mailjet_service.create_dew_alert_email(
            user_name=user_full_name,
            station_name=station_name,
            station_id=station_id,
            prediction=is_dew_expected,
            data_summary=f"חיזוי: {prediction_result['prediction']} עם סבירות של {prediction_result['probability']}%",
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

        email_subject = f"עדכון מזג אויר - {station_name}"

        # שליחת המייל דרך Mailjet
        mailjet_service.send_email(email, email_subject, email_content)

        # ===== קוד ישן של SendGrid - בהערה =====
        # _, email_content = sendgrid_mailer.create_dew_alert_email(
        #     user_name=user_full_name, station_name=station_name, station_id=station_id,
        #     prediction=is_dew_expected,
        #     data_summary=f"Prediction: {prediction_result['prediction']} with {prediction_result['probability']}% probability.",
        #     timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        # )
        # email_subject = f"תחזית טל עבור תחנה {station_name}: {prediction_result['prediction']}"
        # sendgrid_mailer.send_email(email, email_subject, email_content)
        # ==========================================

    except Exception as e:
        print(f"      ERROR processing user {user[1] if user else 'N/A'}: {e}")
        traceback.print_exc()


def run_daily_prediction_cycle():
    """The main function that runs the daily prediction cycle for all users."""
    print(f"\n--- התחלת סבב חיזוי יומי [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ---")

    try:
        print("שלב 1: קוראת את רשימת המשתמשים המעודכנת מהקובץ users.db...")
        users = database_manager.get_all_users()
        print("--------------------------------------------------")

        if not users:
            print("--- לא נמצאו משתמשים רשומים במסד הנתונים ---")
            return

        print(f"נמצאו {len(users)} משתמשים רשומים.")
        print("--------------------------------------------------")

        print("שלב 2: עיבוד נתונים עבור כל משתמש...")
        for user in users:
            process_user_prediction_and_send_email(user)
            time.sleep(1)

        print(f"--- סבב החיזוי היומי הסתיים בהצלחה [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ---")

    except Exception as e:
        print(f"FATAL ERROR in daily prediction cycle: {e}")
        traceback.print_exc()


# ------------------ Web Interface Routes ------------------
@app.route('/')
def index():
    stations = ims_api_handler.get_all_stations()
    if not stations:
        flash("Could not fetch station list from IMS. Please check API token.", "error")
    else:
        # Debug: print a short summary i can see station data in server logs
        try:
            print(f"Loaded {len(stations)} stations. Sample: {stations[:3]}")
        except Exception:
            print("Loaded stations (unable to show sample in logs).")
    # Render the new page that includes the interactive map
    return render_template('index_with_map.html', stations=stations)


@app.route('/register', methods=['POST'])
def register():
    email = request.form.get('email')
    phone = request.form.get('phone')
    first_name = request.form.get('first_name')
    last_name = request.form.get('last_name')
    station_full = request.form.get('station_id')

    try:
        station_id, station_name = station_full.split('|', 1)
        station_id = int(station_id)
    except (ValueError, TypeError):
        flash("Invalid station selected. Please try again.", "error")
        return redirect(url_for('index'))

    user_id = database_manager.add_user(email, phone, first_name, last_name, station_id, station_name)

    if user_id:
        return redirect(url_for('registration_success'))
    else:
        flash(f"The email {email} is already registered.", "error")
        return redirect(url_for('index'))


@app.route('/success')
def registration_success():
    return render_template('registration_success.html')


@app.route('/run-cycle')
def manual_run_cycle():
    run_daily_prediction_cycle()
    return "Prediction cycle completed. Check console for details."


# ------------------ Main Execution Block ------------------
if __name__ == '__main__':
    print("--- Dew Alert Service (Powered by Mailjet) ---")
    database_manager.init_db()

    # Start the background scheduler for future daily runs
    scheduler_thread = threading.Thread(target=start_scheduled_service, daemon=True)
    scheduler_thread.start()
    print("Background scheduler started.")

    # =================== הרצה מיידית כאן ===================
    # הרצת סבב החיזוי פעם אחת באופן מיידי עם הפעלת התוכנית
    threading.Thread(target=run_daily_prediction_cycle).start()
    # ======================================================

    import socket

    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
    except socket.gaierror:
        local_ip = "N/A"

    print(f"Flask server starting...")
    print(f"Local access: http://localhost:5000")
    print(f"Network access: http://{local_ip}:5000")
    print("-------------------------")

    app.run(host='0.0.0.0', port=5000, debug=False)