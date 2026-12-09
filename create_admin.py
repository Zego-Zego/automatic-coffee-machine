import os
import getpass
import mysql.connector
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

def main():
    username = input("New admin username: ").strip()
    if not username or len(username) > 80:
        print("Username must be between 1 and 80 characters.")
        return
    password = getpass.getpass("New admin password (at least 8 characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if len(password) < 8:
        print("Password must be at least 8 characters.")
        return
    if password != confirm:
        print("Passwords do not match.")
        return
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "coffee_vending_db"),
    )
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
            (username, generate_password_hash(password))
        )
        conn.commit()
        print("Admin account created. Keep your password private.")
    except mysql.connector.IntegrityError:
        conn.rollback()
        print("That username already exists.")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    main()
