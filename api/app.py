from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
import pandas as pd
import os

app = Flask(__name__)
app.config['TEMPLATES_AUTO_RELOAD'] = True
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

import csv
from pathlib import Path

def seed_blogs_from_csv():
    if Blog.query.first():  # Avoid reseeding if already populated
        print("Blogs already seeded.")
        return
    
    file_path = os.path.join(os.path.dirname(__file__), 'blogs.csv')
    if not os.path.exists(file_path):
        print("blogs.csv file not found!")
        return

    with open(file_path, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        blogs = []
        for row in reader:
            blog = Blog(
                title=row['title'],
                content=row['content'],
                category=row['category'],
                author=row['author']
            )
            blogs.append(blog)

        db.session.bulk_save_objects(blogs)
        db.session.commit()
        print(f"{len(blogs)} blogs seeded from CSV.")


with app.app_context():
    all_blogs = Blog.query.all()
    print(all_blogs)


# Run the application
if __name__ == "__main__":
    with app.app_context():
        db.drop_all()
        db.create_all()
        seed_blogs_from_csv()
    app.run(debug=True)
