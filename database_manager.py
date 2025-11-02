import sqlite3

DATABASE_NAME = 'users.db'

def init_db():
    """Initializes the database and creates the users table if it doesn't exist."""
    with sqlite3.connect(DATABASE_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                phone TEXT,
                first_name TEXT,
                last_name TEXT,
                station_id INTEGER NOT NULL,
                station_name TEXT
            )
        ''')
        conn.commit()
    print("Database initialized successfully.")

def add_user(email, phone, first_name, last_name, station_id, station_name):
    """Adds a new user to the database."""
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users (email, phone, first_name, last_name, station_id, station_name)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (email, phone, first_name, last_name, station_id, station_name))
            conn.commit()
            print(f"User {email} added successfully.")
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        print(f"Error: User with email {email} already exists.")
        return None
    except Exception as e:
        print(f"An error occurred: {e}")
        return None

def get_all_users():
    """
    Retrieves all registered users from the database.
    Each user is returned as a tuple with 7 fields.
    """
    try:
        with sqlite3.connect(DATABASE_NAME) as conn:
            cursor = conn.cursor()

            cursor.execute('SELECT id, email, first_name, last_name, station_id, station_name, phone FROM users')
            users = cursor.fetchall()
            return users
    except Exception as e:
        print(f"An error occurred while fetching users: {e}")
        return []