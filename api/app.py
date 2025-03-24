from flask import Flask, render_template, request, jsonify
import sqlite3

app = Flask(__name__)

def get_blogs(category=None):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    if category:
        cursor.execute("SELECT id, title, content, category, author, created_at FROM blogs WHERE category = ?", (category,))
    else:
        cursor.execute("SELECT id, title, content, category, author, created_at FROM blogs")
    
    blogs = cursor.fetchall()
    conn.close()

    return blogs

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

@app.route('/create-blog')
def create_blog():
    return render_template('create-blog.html')  # Render the page to create a new blog

@app.route('/add_blog', methods=['POST'])
def add_blog():
    title = request.form['title']
    content = request.form['content']
    category = request.form['category']
    author = request.form['author']

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO blogs (title, content, category, author) VALUES (?, ?, ?, ?)",
                   (title, content, category, author))
    conn.commit()
    conn.close()

    return "Blog added successfully! <a href='/'>Go to Home</a>"

if __name__ == "__main__":
    app.run(debug=True)
