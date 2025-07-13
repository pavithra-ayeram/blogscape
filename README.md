# BlogScape

## Overview
BlogScape is a simple and elegant blog publishing platform built with Flask. Users can compose and read blog posts in a clean interface with dynamic routing.

## Tech Stack
- Backend: Python, Flask
- Frontend: HTML, CSS, Jinja2
- Database: SQLite

## Features
- Compose and publish blog posts using a simple form
- Dynamic blog post URLs via `/post/<id>`
- SQLite for persistent blog storage
- Clean layout with Jinja2 templating

## Dataset Structure
- SQLite database with one `posts` table:
  - `id`, `title`, `content`, `timestamp`

## Installation
1. Clone the repository:
```bash
git clone https://github.com/pavithra-ayeram/blog-website.git
cd blog-website
```
2. Set up a virtual environment and activate it.
3. Install dependencies:
```bash
pip install -r requirements.txt
```

## How to Use
1. Run the Flask app:
```bash
python app.py
```

2. Open your browser and go to:
```bash
http://127.0.0.1:5000
```

3. Use `/compose` to add new blogs and view them on the homepage.

## Conclusion
BlogScape is a compact and creative space for expression, built for developers and bloggers seeking simplicity and speed.

Live Demo: [https://blog-website-xdds.onrender.com/](https://blog-website-xdds.onrender.com/)
