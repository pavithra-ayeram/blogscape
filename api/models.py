import sqlite3
from config import get_db_path

def init_db():
    """Initialize the database."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute('''CREATE TABLE IF NOT EXISTS blogs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        category TEXT NOT NULL,
        author TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    conn.commit()
    conn.close()

def get_blogs(category=None):
    """Fetch blogs from the database."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    if category:
        cursor.execute("SELECT * FROM blogs WHERE category = ?", (category,))
    else:
        cursor.execute("SELECT * FROM blogs")

    blogs = cursor.fetchall()
    conn.close()
    return blogs

def add_blog(title, content, category, author):
    """Add a new blog to the database."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("INSERT INTO blogs (title, content, category, author) VALUES (?, ?, ?, ?)",
                   (title, content, category, author))

    conn.commit()
    conn.close()
