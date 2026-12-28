import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    # connect to the Postgres server running on your computer
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=5432,
        dbname="postgres",
        user="postgres",
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def init_db():
    # create the tracker table if it doesn't exist yet
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS checks (
            id SERIAL PRIMARY KEY,
            created_at TIMESTAMP DEFAULT NOW(),
            posting TEXT,
            fit_score INTEGER,
            recommended_resume TEXT,
            red_flags TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)

    conn.commit()
    cur.close()
    conn.close()


def save_check(posting, fit_score, recommended_resume, red_flags):
    # add one new row for a posting we just analyzed
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO checks (posting, fit_score, recommended_resume, red_flags) VALUES (%s, %s, %s, %s)",
        (posting, fit_score, recommended_resume, ", ".join(red_flags)),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_history():
    # read back all saved checks, newest first
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, created_at, fit_score, recommended_resume, red_flags FROM checks ORDER BY id DESC"
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    history = []
    for row in rows:
        history.append({
            "id": row[0],
            "created_at": str(row[1]),
            "fit_score": row[2],
            "recommended_resume": row[3],
            "red_flags": row[4],
        })
    return history

def create_user(username, password_hash):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
        (username, password_hash),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_user(username):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT username, password_hash FROM users WHERE username = %s", (username,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row is None:
        return None
    return {"username": row[0], "password_hash": row[1]}