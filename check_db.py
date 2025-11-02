import sqlite3

def check_database():
    try:
        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()

        # Check if table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
        table_exists = cursor.fetchone()

        if table_exists:
            print("✓ Table 'users' exists")

            # Get table structure
            cursor.execute("PRAGMA table_info(users)")
            columns = cursor.fetchall()
            print("\nTable structure:")
            for col in columns:
                print(f"  {col[1]} ({col[2]})")

            # Get all users
            cursor.execute("SELECT * FROM users")
            users = cursor.fetchall()

            print(f"\nNumber of users in database: {len(users)}")
            if users:
                print("\nUsers:")
                for i, user in enumerate(users, 1):
                    print(f"  {i}. {user}")
            else:
                print("Database is empty - no users found!")
        else:
            print("✗ Table 'users' does not exist")

        conn.close()

    except Exception as e:
        print(f"Error checking database: {e}")

if __name__ == "__main__":
    check_database()
