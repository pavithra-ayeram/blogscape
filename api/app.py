from flask import Flask, render_template, request, jsonify
import sqlite3
import os

app = Flask(__name__)

# Function to determine the correct path for the database based on the environment
def get_db_path():
    # Vercel's temporary storage path
    if os.environ.get('VERCEL_ENV') == 'production':
        return '/tmp/database.db'  # Temporary storage for Vercel serverless functions
    return 'data/database.db'  # For local development

# Function to initialize the database if it doesn't exist
def init_db():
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

# Ensure database is initialized when the app starts
@app.before_first_request
def setup():
    init_db()

# Function to get blogs from the database (with optional category filtering)
def get_blogs(category=None):
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    if category:
        cursor.execute("SELECT id, title, content, category, author, created_at FROM blogs WHERE category = ?", (category,))
    else:
        cursor.execute("SELECT id, title, content, category, author, created_at FROM blogs")

    blogs = cursor.fetchall()
    conn.close()

    return blogs

# Home route - shows all blogs
@app.route('/')
def home():
    blogs = get_blogs()  # Fetch all blogs
    return render_template('index.html', blogs=blogs)

# Category-specific routes
@app.route('/personal')
def personal():
    blogs = get_blogs('personal')  # Fetch blogs in "personal" category
    return render_template('personal.html', blogs=blogs)

@app.route('/travel')
def travel():
    blogs = get_blogs('travel')  # Fetch blogs in "travel" category
    return render_template('travel.html', blogs=blogs)

@app.route('/movies')
def movies():
    blogs = get_blogs('movies')  # Fetch blogs in "movies" category
    return render_template('movies.html', blogs=blogs)

@app.route('/books')
def books():
    blogs = get_blogs('books')  # Fetch blogs in "books" category
    return render_template('books.html', blogs=blogs)

@app.route('/food')
def food():
    blogs = get_blogs('food')  # Fetch blogs in "food" category
    return render_template('food.html', blogs=blogs)

# Page to create a new blog
@app.route('/create-blog')
def create_blog():
    return render_template('create-blog.html')  # Render the page to create a new blog

# Handle the form submission for adding a new blog
@app.route('/add_blog', methods=['POST'])
def add_blog():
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

    return "Blog added successfully! <a href='/'>Go to Home</a>"

if __name__ == "__main__":
    app.run(debug=True)
