from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
import pandas as pd 
from flask import flash

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blogs.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)
app = app

class Blog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    author = db.Column(db.String(50), nullable=False)

valid_categories = ['personal', 'travel', 'movies', 'books', 'food']

@app.route('/')
def home():
    blogs = Blog.query.all()
    for blog in blogs:
        blog.short_content = blog.content[:30] + "..." if len(blog.content) > 30 else blog.content
    return render_template('index.html', blogs=blogs)


@app.route('/blog/<int:blog_id>')
def view_blog(blog_id):
    blog = Blog.query.get_or_404(blog_id)  
    return render_template('view-blog.html', blog=blog)

@app.route('/import_csv')
def import_csv():
    df = pd.read_csv('blogs.csv')

    for index, row in df.iterrows():
        title = row['title']
        content = row['content']
        category = row['category']
        author = row['author']
        
        new_blog = Blog(title=title, content=content, category=category, author=author)

        db.session.add(new_blog)
    
    db.session.commit() 
    
    return "CSV data has been imported successfully!"

@app.route('/<category>')
def category_page(category):
    if category not in valid_categories:
        return "Category not found", 404
    blogs = Blog.query.filter_by(category=category).all()
    for blog in blogs:
        blog.short_content = blog.content[:30] + "..." if len(blog.content) > 30 else blog.content

    return render_template('category-page.html', blogs=blogs, category=category)


@app.route('/create-blog', methods=['GET', 'POST'])
def create_blog():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        category = request.form['category']
        author = request.form['author']

        if category not in valid_categories:
            return "Invalid category selected!", 400

        new_blog = Blog(title=title, content=content, category=category, author=author)
        db.session.add(new_blog)
        db.session.commit()

        # Convert the new blog data to a dictionary
        blog_data = {
            'title': title,
            'content': content,
            'category': category,
            'author': author
        }

        # Load the existing CSV file if it exists, otherwise create a new DataFrame
        try:
            df = pd.read_csv('blogs.csv')
        except FileNotFoundError:
            df = pd.DataFrame(columns=['title', 'content', 'category', 'author'])

        # Append the new blog data to the DataFrame
        df = df.append(blog_data, ignore_index=True)

        # Save the updated DataFrame back to the CSV file
        df.to_csv('blogs.csv', index=False)

        return redirect(url_for('home'))

    return render_template('create-blog.html')


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
