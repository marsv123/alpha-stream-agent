import sqlite3
import os
import sys
import time
import numpy as np
import torch
from sentence_transformers import util

# --- NEW: Cloud-Aware Path Logic ---
# Render provides a persistent disk at '/var/data'
# We will use an environment variable 'RENDER' to detect if we're in the cloud
if os.getenv('RENDER'):
    # We are in the cloud, use the persistent disk path
    application_path = '/var/data'
elif getattr(sys, 'frozen', False):
    # We are running as a local .exe file
    application_path = os.path.dirname(sys.executable)
else:
    # We are running as a local .py script
    application_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Define the absolute paths
DB_FOLDER_PATH = os.path.join(application_path, "data")
DB_PATH = os.path.join(DB_FOLDER_PATH, "alpha_stream.db")

# --- Duplicate Event Memory Settings ---
DUPLICATE_EVENT_LIFESPAN = 43200 
DUPLICATE_SIMILARITY_THRESHOLD = 0.90

# ... (the rest of the file is identical to the last version) ...

def get_db_connection():
    """Creates a database connection."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    """Creates the database and its tables if they don't exist."""
    os.makedirs(DB_FOLDER_PATH, exist_ok=True)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            content TEXT,
            published_date TEXT,
            is_processed BOOLEAN DEFAULT 0,
            is_relevant BOOLEAN DEFAULT 0,
            sent_to_telegram BOOLEAN DEFAULT 0
        );
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sent_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            summary_text TEXT NOT NULL,
            summary_embedding BLOB NOT NULL,
            timestamp INTEGER NOT NULL
        );
    ''')
    conn.commit()
    conn.close()

def add_sent_event(summary_text, summary_embedding):
    """Adds a new event summary to the memory."""
    conn = get_db_connection()
    cursor = conn.cursor()
    embedding_bytes = summary_embedding.cpu().numpy().tobytes()
    cursor.execute(
        "INSERT INTO sent_events (summary_text, summary_embedding, timestamp) VALUES (?, ?, ?)",
        (summary_text, embedding_bytes, int(time.time()))
    )
    conn.commit()
    conn.close()

def is_duplicate_event(new_summary_embedding, similarity_model):
    """Checks if a new event is a duplicate of a recently sent one."""
    conn = get_db_connection()
    cursor = conn.cursor()

    time_limit = int(time.time()) - DUPLICATE_EVENT_LIFESPAN
    cursor.execute("DELETE FROM sent_events WHERE timestamp < ?", (time_limit,))
    conn.commit()

    cursor.execute("SELECT summary_embedding FROM sent_events")
    rows = cursor.fetchall()
    if not rows:
        return False

    for row in rows:
        old_embedding = torch.from_numpy(np.frombuffer(row['summary_embedding'], dtype=np.float32))
        similarity = util.cos_sim(new_summary_embedding, old_embedding).item()
        if similarity > DUPLICATE_SIMILARITY_THRESHOLD:
            print(f"  -> DUPLICATE EVENT DETECTED (Similarity: {similarity:.2f}). Suppressing alert.")
            return True

    return False

def article_exists(url):
    if not os.path.exists(DB_PATH): return False
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM articles WHERE url = ?", (url,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def add_article(source, url, title, content, published_date):
    if article_exists(url): return
    conn = get_db_connection()
    try:
        conn.execute('''
            INSERT INTO articles (source, url, title, content, published_date)
            VALUES (?, ?, ?, ?, ?)
        ''', (source, url, title, content, published_date))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    finally:
        conn.close()

def get_unprocessed_articles():
    if not os.path.exists(DB_PATH): return []
    conn = get_db_connection()
    articles = conn.execute("SELECT * FROM articles WHERE is_processed = 0").fetchall()
    conn.close()
    return articles

def mark_article_as_processed(article_id, is_relevant):
    conn = get_db_connection()
    conn.execute("UPDATE articles SET is_processed = 1, is_relevant = ? WHERE id = ?", (int(is_relevant), article_id))
    conn.commit()
    conn.close()

def get_relevant_articles_for_sending():
    if not os.path.exists(DB_PATH): return []
    conn = get_db_connection()
    articles = conn.execute("SELECT * FROM articles WHERE is_relevant = 1 AND sent_to_telegram = 0").fetchall()
    conn.close()
    return articles

def mark_article_as_sent(article_id):
    conn = get_db_connection()
    conn.execute("UPDATE articles SET sent_to_telegram = 1 WHERE id = ?", (article_id,))
    conn.commit()
    conn.close()