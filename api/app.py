from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import os
import shutil 

app = Flask(__name__, template_folder="blog-website/templates")

def get_db_path():
    if os.environ.get('VERCEL_ENV') == 'production':
        tmp_db_path = "/tmp/database.db"
        initial_db_path = "data/database.db"
        
        # Ensure database exists in /tmp/ by copying from project directory
        if not os.path.exists(tmp_db_path) and os.path.exists(initial_db_path):
            shutil.copy(initial_db_path, tmp_db_path)

        return tmp_db_path

    return "data/database.db"

def init_db():
    db_path = get_db_path()
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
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


with app.app_context():  # Initialize DB when the app starts
    init_db()

def get_blogs(category=None):
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        if category:
            cursor.execute("SELECT * FROM blogs WHERE category = ?", (category,))
        else:
            cursor.execute("SELECT * FROM blogs")
        
        blogs = cursor.fetchall()
    except sqlite3.Error as e:
        return f"Database error: {e}"
    finally:
        conn.close()
    
    return blogs

@app.route('/')
def home():
    blogs = get_blogs()
    return render_template('index.html', blogs=blogs)

@app.route('/<category>')
def category_page(category):
    valid_categories = ['personal', 'travel', 'movies', 'books', 'food']
    if category in valid_categories:
        blogs = get_blogs(category)
        return render_template(f'{category}.html', blogs=blogs)
    return "Category not found", 404

@app.route('/create-blog')
def create_blog():
    return render_template('create-blog.html')

@app.route('/add_blog', methods=['POST'])
def add_blog():
    try:
        title = request.form['title']
        content = request.form['content']
        category = request.form['category']
        author = request.form['author']

        db_path = get_db_path()
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("INSERT INTO blogs (title, content, category, author) VALUES (?, ?, ?, ?)",
                       (title, content, category, author))
        
        conn.commit()
        conn.close()

        return redirect(url_for('home'))
    except Exception as e:
        return f"Error: {e}"

if __name__ == "__main__":
    app.run(debug=True)
