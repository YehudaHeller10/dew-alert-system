import requests
import json
import pandas as pd
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv('ims_key.env')

# Get API token from environment variable
API_TOKEN = os.getenv('IMS_API_TOKEN')
BASE_URL = "https://api.ims.gov.il/v1/envista/stations"

if API_TOKEN:
    print(f"IMS API Token loaded successfully.")
else:
    print(f"WARNING: IMS_API_TOKEN not found in environment.")


def get_all_stations():
    """Fetches a list of all available meteorological stations.
    Returns a list of dicts with at least: id, name and when available lat, lon (float) or location info.
    """
    if not API_TOKEN:
        print("ERROR: No API Token found. Cannot fetch stations.")
        return []

    url = f"{BASE_URL}"
    headers = {'Authorization': f'ApiToken {API_TOKEN}'}

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        stations_data = response.json()

        raw_list = []
        if isinstance(stations_data, list):
            raw_list = stations_data
        elif isinstance(stations_data, dict) and 'data' in stations_data:
            raw_list = stations_data['data']
        else:
            return []

        stations = []
        for s in raw_list:
            sid = s.get('stationId') or s.get('id')
            name = s.get('name')

            lat = None
            lon = None
            # common possible fields
            if s.get('lat') is not None and s.get('lon') is not None:
                lat = s.get('lat')
                lon = s.get('lon')
            elif s.get('latitude') is not None and s.get('longitude') is not None:
                lat = s.get('latitude')
                lon = s.get('longitude')
            elif s.get('location'):
                loc = s.get('location')
                # location.coordinates could be [lon, lat]
                if isinstance(loc, dict) and isinstance(loc.get('coordinates'), list) and len(loc.get('coordinates')) >= 2:
                    coords = loc.get('coordinates')
                    lon = coords[0]
                    lat = coords[1]
                elif isinstance(loc, dict) and loc.get('latitude') is not None and loc.get('longitude') is not None:
                    lat = loc.get('latitude')
                    lon = loc.get('longitude')

            station_entry = {'id': sid, 'name': name}
            if lat is not None and lon is not None:
                try:
                    station_entry['lat'] = float(lat)
                    station_entry['lon'] = float(lon)
                except Exception:
                    # keep raw values if conversion fails
                    station_entry['lat'] = lat
                    station_entry['lon'] = lon

            stations.append(station_entry)

        # filter out entries without id/name
        stations = [st for st in stations if st.get('id') and st.get('name')]
        return stations

    except requests.exceptions.HTTPError as http_err:
        if http_err.response.status_code == 401:
            print("ERROR 401: IMS Authentication failed. The API Token is invalid.")
        else:
            print(f"ERROR: HTTP Error fetching stations: {http_err}")
        return []
    except Exception as e:
        print(f"ERROR: An exception occurred while fetching station list: {e}")
        return []


def get_latest_data_for_station(station_id):
    """
    Fetches the latest meteorological data for a specific station using the /data/latest endpoint.
    Only fetches the most recent entry (no daily or yesterday fallback).
    """
    if not API_TOKEN:
        print("ERROR: No API Token found. Cannot fetch data.")
        return None

    url = f"{BASE_URL}/{station_id}/data/latest"
    headers = {'Authorization': f'ApiToken {API_TOKEN}'}

    try:
        print(f"  מבצע בקשה ל-API (latest): {url}")
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()

        print("\n  הדפסה מתוך הקובץ ims_api_handler.py (latest):")
        print("  הנתונים הגולמיים (JSON) כפי שהתקבלו מהשירות המטאורולוגי:")
        print("  ------------------------------------------------")
        print(f"  {json.dumps(data, indent=4, ensure_ascii=False)}")
        print("  ------------------------------------------------")

        if not data or 'data' not in data or not data['data']:
            print(f"      Warning: No data received for station {station_id}.")
            return None

        latest_entry = data['data'][0] if isinstance(data['data'], list) else data['data']
        channels = latest_entry.get('channels', [])

        EXPECTED_PARAMS = [
            'BP', 'DiffR', 'Grad', 'NIP', 'Rain', 'RH', 'STDwd', 'TD',
            'TDmax', 'TDmin', 'TG', 'Time', 'WD', 'WDmax', 'WS',
            'Ws10mm', 'WS1mm', 'WSmax', 'Rain_1_min'
        ]

        record = {'datetime': latest_entry.get('datetime', datetime.now().isoformat())}
        received_params = set()

        for channel in channels:
            if channel.get('status') == 1 and channel.get('valid'):
                param_name = channel.get('name')
                record[param_name] = channel.get('value')
                received_params.add(param_name)

        for param in EXPECTED_PARAMS:
            if param not in received_params:
                record[param] = '- חסר התחנה לא מספקת'

        if not received_params:
            print(f"      Warning: No valid parameters found for station {station_id}")
            return None

        print(f"  נתוני latest עובדו. תאריך: {record['datetime']}")
        print(f"  נמצאו {len(received_params)} פרמטרים תקינים")

        return pd.DataFrame([record])

    except requests.exceptions.HTTPError as http_err:
        print(f"      ERROR: HTTP Error fetching latest data for station {station_id}: {http_err}")
        return None
    except (json.JSONDecodeError, Exception) as err:
        print(f"      ERROR: Unexpected error fetching latest data for station {station_id}: {err}")
        return None


def get_daily_data_for_station(station_id, date_str=None):
    """
    Fetches daily meteorological data for a specific station.
    If date_str is None, gets today's data.
    """
    if not API_TOKEN:
        print("ERROR: No API Token found. Cannot fetch data.")
        return None

    if date_str is None:
        # אם לא סופק תאריך, נשתמש בתאריך של היום הנוכחי
        today = datetime.now()
        formatted_date = f"{today.year}/{today.month:02d}/{today.day:02d}"
        url = f"{BASE_URL}/{station_id}/data/daily/{formatted_date}"
        print(f"  מבקש נתונים מהיום הנוכחי: {formatted_date}")
    else:
        # אם סופק תאריך, נשתמש בו (פורמט YYYY-MM-DD)
        try:
            # המרת פורמט התאריך לפורמט הנדרש
            if '-' in date_str:
                date_parts = date_str.split('-')
            elif '/' in date_str:
                date_parts = date_str.split('/')
            else:
                print(f"ERROR: Invalid date format: {date_str}")
                return None

            year, month, day = date_parts
            formatted_date = f"{year}/{month.zfill(2)}/{day.zfill(2)}"
            url = f"{BASE_URL}/{station_id}/data/daily/{formatted_date}"
        except Exception as e:
            print(f"ERROR: Date formatting error: {e}")
            return None

    headers = {'Authorization': f'ApiToken {API_TOKEN}'}

    try:
        print(f"  מבצע בקשה ל-API: {url}")
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()

        print("\n  הדפסה מתוך הקובץ ims_api_handler.py (daily data):")
        print("  הנתונים הגולמיים (JSON) כפי שהתקבלו מהשירות המטאורולוגי:")
        print("  ------------------------------------------------")
        print(f"  {json.dumps(data, indent=4, ensure_ascii=False)}")
        print("  ------------------------------------------------")

        if not data or 'data' not in data or not data['data']:
            print(f"      Warning: No daily data received for station {station_id}.")
            return None

        # אם יש מספר רשומות, ניקח את האחרונה
        if isinstance(data['data'], list) and len(data['data']) > 0:
            latest_entry = data['data'][-1]  # האחרונה ברשימה
        else:
            latest_entry = data['data']

        channels = latest_entry.get('channels', [])

        EXPECTED_PARAMS = [
            'BP', 'DiffR', 'Grad', 'NIP', 'Rain', 'RH', 'STDwd', 'TD',
            'TDmax', 'TDmin', 'TG', 'Time', 'WD', 'WDmax', 'WS',
            'Ws10mm', 'WS1mm', 'WSmax', 'Rain_1_min'
        ]

        record = {'datetime': latest_entry.get('datetime', datetime.now().isoformat())}
        received_params = set()

        for channel in channels:
            if channel.get('status') == 1 and channel.get('valid'):
                param_name = channel.get('name')
                record[param_name] = channel.get('value')
                received_params.add(param_name)

        for param in EXPECTED_PARAMS:
            if param not in received_params:
                record[param] = '- חסר הנתחנה לא מספקת'

        if not received_params:
            print(f"      Warning: No valid parameters found for station {station_id}")
            return None

        print(f"  נתונים יומיים עובדו בהצלחה. תאריך: {record['datetime']}")
        print(f"  נמצאו {len(received_params)} פרמטרים תקינים")

        return pd.DataFrame([record])

    except requests.exceptions.HTTPError as http_err:
        print(f"      ERROR: HTTP Error fetching daily data for station {station_id}: {http_err}")
        return None
    except (json.JSONDecodeError, Exception) as err:
        print(f"      ERROR: Unexpected error fetching daily data for station {station_id}: {err}")
        return None


def get_data_range_for_station(station_id, from_date, to_date):
    """
    Fetches meteorological data for a specific station within a date range.
    Dates should be in YYYY-MM-DD format.
    """
    if not API_TOKEN:
        print("ERROR: No API Token found. Cannot fetch data.")
        return None

    # המרת התאריכים לפורמט הנדרש
    try:
        from_formatted = from_date.replace('-', '/')
        to_formatted = to_date.replace('-', '/')

        url = f"{BASE_URL}/{station_id}/data"
        params = {
            'from': from_formatted,
            'to': to_formatted
        }
    except Exception as e:
        print(f"ERROR: Date formatting error: {e}")
        return None

    headers = {'Authorization': f'ApiToken {API_TOKEN}'}

    try:
        print(f"  מבצע בקשה ל-API: {url} עם טווח: {from_formatted} עד {to_formatted}")
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()

        print("\n  הדפסה מתוך הקובץ ims_api_handler.py (range data):")
        print("  ------------------------------------------------")
        print(f"  {json.dumps(data, indent=4, ensure_ascii=False)}")
        print("  ------------------------------------------------")

        if not data or 'data' not in data or not data['data']:
            print(f"      Warning: No range data received for station {station_id}.")
            return None

        # עיבוד כל הרשומות בטווח
        records = []
        for entry in data['data']:
            channels = entry.get('channels', [])
            record = {'datetime': entry.get('datetime', datetime.now().isoformat())}

            for channel in channels:
                if channel.get('status') == 1 and channel.get('valid'):
                    param_name = channel.get('name')
                    record[param_name] = channel.get('value')

            if len(record) > 1:  # יותר מסתם datetime
                records.append(record)

        if not records:
            print(f"      Warning: No valid records found for station {station_id}")
            return None

        print(f"  נתוני טווח עובדו בהצלחה. נמצאו {len(records)} רשומות")
        return pd.DataFrame(records)

    except requests.exceptions.HTTPError as http_err:
        print(f"      ERROR: HTTP Error fetching range data for station {station_id}: {http_err}")
        return None
    except (json.JSONDecodeError, Exception) as err:
        print(f"      ERROR: Unexpected error fetching range data for station {station_id}: {err}")
        return None