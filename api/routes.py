from flask import Flask, render_template, request, redirect, url_for
from models import get_blogs, add_blog, init_db

app = Flask(__name__)

# Initialize database
with app.app_context():
    init_db()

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
def handle_add_blog():
    title = request.form['title']
    content = request.form['content']
    category = request.form['category']
    author = request.form['author']

    add_blog(title, content, category, author)
    return redirect(url_for('home'))

if __name__ == "__main__":
    app.run(debug=True)
