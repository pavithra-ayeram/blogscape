from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
import pandas as pd
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blogs.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Define the Blog model
class Blog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    author = db.Column(db.String(50), nullable=False)

# Allowed blog categories
valid_categories = ['personal', 'travel', 'movies', 'books', 'food']

# Home page showing all blogs
@app.route('/')
def home():
    blogs = Blog.query.all()
    for blog in blogs:
        blog.short_content = blog.content[:30] + "..." if len(blog.content) > 30 else blog.content
    return render_template('index.html', blogs=blogs)

# View a single blog by ID
@app.route('/blog/<int:blog_id>')
def view_blog(blog_id):
    blog = Blog.query.get_or_404(blog_id)
    return render_template('view-blog.html', blog=blog)

# Import blogs from CSV
@app.route('/import_csv')
def import_csv():
    if not os.path.exists('blogs.csv'):
        return "CSV file not found.", 404

    df = pd.read_csv('blogs.csv')
    for index, row in df.iterrows():
        new_blog = Blog(
            title=row['title'],
            content=row['content'],
            category=row['category'],
            author=row['author']
        )
        db.session.add(new_blog)

    db.session.commit()
    return "CSV data has been imported successfully!"

# View blogs by category
@app.route('/<category>')
def category_page(category):
    if category not in valid_categories:
        return "Category not found", 404
    blogs = Blog.query.filter_by(category=category).all()
    for blog in blogs:
        blog.short_content = blog.content[:30] + "..." if len(blog.content) > 30 else blog.content
    return render_template('category-page.html', blogs=blogs, category=category)

# Create a new blog
@app.route('/create-blog', methods=['GET', 'POST'])
def create_blog():
    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()
        category = request.form['category'].strip()
        author = request.form['author'].strip()

        if category not in valid_categories:
            return "Invalid category selected!", 400

        new_blog = Blog(title=title, content=content, category=category, author=author)
        db.session.add(new_blog)
        db.session.commit()

        blog_data = {
            'title': title,
            'content': content,
            'category': category,
            'author': author
        }

        # Append to CSV file
        csv_file = 'blogs.csv'
        if os.path.exists(csv_file):
            df = pd.read_csv(csv_file)
        else:
            df = pd.DataFrame(columns=['title', 'content', 'category', 'author'])

        df = pd.concat([df, pd.DataFrame([blog_data])], ignore_index=True)
        df.to_csv(csv_file, index=False)

        return redirect(url_for('home'))

    return render_template('create-blog.html')

# Get all blogs as JSON
@app.route('/get_blogs', methods=['GET'])
def get_blogs():
    blogs = Blog.query.all()
    blogs_data = [{
        'id': blog.id,
        'title': blog.title,
        'content': blog.content,
        'category': blog.category,
        'author': blog.author
    } for blog in blogs]

    return jsonify(blogs_data)



# Define seeding function
def seed_blogs():
    blogs = [
        Blog(
            title="Getting Started with Flask",
            content="Flask is a micro web framework written in Python...",
            category="Web Development",
            author="Alice"
        ),
        Blog(
            title="Understanding SQLAlchemy ORM",
            content="SQLAlchemy is the Python SQL toolkit and ORM that gives application developers the full power and flexibility of SQL...",
            category="Databases",
            author="Bob"
        ),
        Blog(
            title="Why Python is Great for Beginners",
            content="Python is known for its simple syntax and readability, making it ideal for beginners...",
            category="Programming",
            author="Charlie"
        ),
        Blog(
            title="Deploying Flask Apps on Heroku",
            content="Deploying your Flask application to Heroku can be done in a few steps...",
            category="Deployment",
            author="Diana"
        ),
    ]

    # Clear existing data (optional)
    db.session.query(Blog).delete()

    # Insert new data
    db.session.bulk_save_objects(blogs)
    db.session.commit()
    print("Seeded blogs successfully.")

with app.app_context():
    all_blogs = Blog.query.all()
    print(all_blogs)


# Run the application
if __name__ == "__main__":
    with app.app_context():
        db.drop_all()
        db.create_all()
        seed_blogs()
    app.run(debug=True)
