from flask import Flask, render_template, request, redirect, url_for
app = Flask(__name__)

# Sample hardcoded blogs list
blogs = [
    {"id": 1, "title": "My First Blog", "content": "This is the content of my first blog.", "category": "personal", "author": "John Doe"},
    {"id": 2, "title": "My Travel Adventures", "content": "Traveling is fun! Here's what I experienced.", "category": "travel", "author": "Jane Smith"},
    {"id": 3, "title": "Book Review: The Great Gatsby", "content": "A wonderful book by F. Scott Fitzgerald.", "category": "books", "author": "Emily Johnson"},
]

valid_categories = ['personal', 'travel', 'movies', 'books', 'food']

# Home route
@app.route('/')
def home():
    return render_template('index.html', blogs=blogs)

# Category page route
@app.route('/<category>')
def category_page(category):
    if category in valid_categories:
        filtered_blogs = [blog for blog in blogs if blog['category'] == category]
        return render_template(f'{category}.html', blogs=filtered_blogs)
    return "Category not found", 404

# Create blog page
@app.route('/create-blog', methods=['GET', 'POST'])
def create_blog():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        category = request.form['category']
        author = request.form['author']

        # Validate category
        if category not in valid_categories:
            return "Invalid category selected!", 400

        # Add the new blog
        new_blog = {
            "id": len(blogs) + 1,
            "title": title,
            "content": content,
            "category": category,
            "author": author
        }
        blogs.append(new_blog)

        return redirect(url_for('home'))

    return render_template('create-blog.html')

# Test route (if you still want a test route)
@app.route('/test')
def test():
    return render_template('index.html')

if __name__ == "__main__":
    app.run(debug=True)
